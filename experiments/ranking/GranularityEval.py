"""A14. Score unseen candidates once across the matched discovery arms."""
import argparse
import csv
from time import perf_counter,sleep
from hashlib import sha256
import json
from experiments.ranking import GranularityIndex as gi
from experiments.ranking.GranularityIndex import a5,a11,ce,DEST,MODES
from experiments.ranking.EncodeCandidates import a6,a10
from experiments.ranking import LearnedRelevance as a12

CACHE = gi.CACHE.parent / "granularity_cases"


def rerank(pack,pool,scores,lead):
    options = a11.candidates(pack,pool,lead)
    ranked = a12.rescore(pack,options,{j:scores[j] for j in pool})["rank"]
    return a11.optimize(pack,ranked,lead,"joint")


def coverage(pairs,pool,missing,selected,pack):
    needed = [j for j in pool if any(e.metadata["dialogue_id"] in missing for e in pairs[j])]
    found = missing & {e.metadata["dialogue_id"] for j in needed for e in pairs[j]}
    full = bool(missing and found==missing)
    fits = full and len(needed)<=2 and sum(pack.cost(j) for j in needed)<=800
    return dict(discovered=len(found),pool_complete=int(full),fits=int(fits),
                all_selected=int(full and set(needed)<=set(selected)))


def run(job,tok,model):
    key,pairs,ranking,base,qa,wide,i = job
    index = a5.read(gi.CACHE/(key+".json"))
    pools = index["pools"]
    old = a5.read(a11.CACHE/(key+".json"))
    assert index["identity"]==gi.identity(job,old["pool"]) and old["pool"]==pools["original"]
    docs,q,digest = ce.payload(job)
    saved = a5.read(ce.CACHE/(key+".json"))
    assert saved["digest"]==digest
    scores = {int(j):v for j,v in saved["scores"].items()}
    extra = {j:"\n".join(map(a5.clean,pairs[j])) for pool in pools.values() for j in pool if j not in scores}
    identity = sha256(json.dumps([index["identity"],digest,pools]).encode()).hexdigest()
    path = CACHE/(key+".json")
    if path.exists():
        data = a5.read(path)
        assert data["identity"]==identity
        scores.update({int(j):v for j,v in data["extra"].items()})
    else:
        start = perf_counter()
        new,count = model.score(q,extra) if extra else ({},0)
        scores.update(new)
        data = dict(identity=identity,extra=new,chunks=count,seconds=perf_counter()-start)
        a5.lr.save(path,data)
    assert scores.keys()==docs.keys()|extra.keys()
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    field = "session" if i is None else "session_index"
    pack = a10.Pack(pairs,original,q,tok,field)
    rows = {m:rerank(pack,pools[m],scores,old["lead"]) for m in MODES}
    control = a5.read(a12.OUT/(key+".json"))["rows"]["rank"]
    assert rows["original"]["ids"]==control["ids"] and rows["original"]["score"]==control["score"]
    data["rows"] = rows
    a5.lr.save(path,data)
    # Reference information is used only after the candidate and context choices.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    for mode,r in rows.items():
        pool = pools[mode]
        ids = set(r["ids"])
        assert len(pool)==len(set(pool))==len(old["pool"]) and not set(pool).intersection(original)
        assert len(ids)==len(r["ids"]) and 0<r["tokens"]<=3200 and r["incoming"]<=800
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
                   required=len(gold),missing=len(missing),found=len(ids&gold),
                   complete=int(gold<=ids) if gold else "",gained=len((ids-prior)&gold),
                   lost=len((prior-ids)&gold),tokens=r["tokens"],incoming=r["incoming"],
                   pool=len(pool),overlap=len(set(pool)&set(old["pool"])),
                   extra=len(extra),extra_seconds=round(data["seconds"],4),
                   **coverage(pairs,pool,missing,r["added"],pack))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--wait",action="store_true")
    args = parser.parse_args()
    CACHE.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    model = ce.Encoder()
    model.torch.set_num_threads(4)
    model.score("warm up",{0:"a short passage"})
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        if args.wait:
            deadline = perf_counter()+600
            while not (gi.CACHE/(job[0]+".json")).exists() and perf_counter()<deadline:
                sleep(1)
        rows.extend(run(job,counts,model))
        if n%20==0 or n>200:
            print(n,flush=True)
    assert len(rows)==1250 and len({r["key"] for r in rows})==250
    export("cases.csv",rows)


if __name__=="__main__":
    main()
