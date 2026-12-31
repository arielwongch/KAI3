"""A12. Reuse A11's exact feasible sets and eviction rules."""
import argparse
import csv
import math
from time import perf_counter,sleep
from experiments.ranking.EncodeCandidates import CACHE,DEST,payload,a11,a5,a6,a10

ARMS = ("lexical","encoder","hybrid","rank")
OUT = CACHE.parent / "learned_relevance"


def gains(logits):
    # Fixed before inspecting results. Score calibration is checked against
    # rank-only weighting, which does not depend on the logit's absolute scale.
    relevance = {i:4/(1+math.exp(-max(-80,min(80,v))/2)) for i,v in logits.items()}
    ordered = sorted(logits,key=lambda j:-logits[j])
    return relevance,{j:4/(1+r/3) for r,j in enumerate(ordered)}


def rescore(pack,options,logits):
    relevance,ranks = gains(logits)
    arms = {name:[] for name in ARMS}
    for old,added in options:
        cost = len(added)+sum(pack.cost(j) for j in added)/800
        learned = sum(relevance[j] for j in added)-cost
        rank = sum(ranks[j] for j in added)-cost
        for name,score in zip(ARMS,(old,learned,(old+learned)/2,rank)):
            arms[name].append((score,added))
    return {k:sorted(v,key=lambda x:-x[0]) for k,v in arms.items()}


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    frozen = a5.read(a11.CACHE/(key+".json"))
    pool,lead = frozen["pool"],frozen["lead"]
    encoded = a5.read(CACHE/(key+".json"))
    docs,_,digest = payload(job)
    assert digest==encoded["digest"]
    logits = {int(j):v for j,v in encoded["scores"].items()}
    assert logits.keys()==docs.keys()
    logits = {j:logits[j] for j in pool}
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    start = perf_counter()
    pack = a10.Pack(pairs,original,qa["question"],tok,
                    "session" if i is None else "session_index")
    options = rescore(pack,a11.candidates(pack,pool,lead),logits)
    rows = {name:a11.optimize(pack,opts,lead,"joint") for name,opts in options.items()}
    elapsed = perf_counter()-start
    for k in ("ids","tokens","incoming","score"):
        assert rows["lexical"][k]==frozen["rows"]["joint"][k],(key,k)
    a5.lr.save(OUT/(key+".json"),dict(digest=digest,rows=rows))
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    required = tuple(j for j in pool if any(e.metadata["dialogue_id"] in missing for e in pairs[j]))
    complete_pool = missing <= {e.metadata["dialogue_id"] for j in required for e in pairs[j]}
    def ranks(indices):
        return " ".join(str(pool.index(j)+1) for j in indices)
    rows.update(pairs3200=base,pairs6000=wide,complement=a5.read(a10.CACHE/(key+".json"))["rows"]["complement"])
    for name,row in rows.items():
        ids = set(row["ids"])
        assert len(ids)==len(row["ids"]) and 0<row["tokens"]<=(6000 if name=="pairs6000" else 3200)
        assert row.get("incoming",0)<=800
        opts = options.get(name,[])
        target = next((r for r,(_,s) in enumerate(opts,1) if s==required),None) if complete_pool else None
        first_hit = next((r for r,(_,s) in enumerate(opts,1) if set(s)&set(required)),None)
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=name,
                   required=len(gold),found=len(gold & ids),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),tokens=row["tokens"],
                   added=len(row["added"]) if "added" in row else "",incoming=row.get("incoming",""),
                   evicted=row.get("evicted",""),chosen=ranks(row.get("added",[])),
                   needed_in_pool=ranks(required),target_rank=target,first_hit=first_hit,
                   eligible=len(opts),pool=len(pool),chunks=encoded["chunks"],
                   encode_ms=round(encoded["seconds"]*1000,2),selection_ms=round(elapsed*1000,2))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--wait',action='store_true',help='Wait for concurrent local scoring')
    args = parser.parse_args()
    DEST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        if args.wait:
            deadline = perf_counter()+300
            while not (CACHE/(job[0]+".json")).exists() and perf_counter()<deadline:
                sleep(1)
        rows.extend(run(job,counts))
        if n%25==0:
            print(n,flush=True)
    assert len(rows)==1750 and len({r["key"] for r in rows})==250
    export("cases.csv",rows)


if __name__=="__main__":
    main()
