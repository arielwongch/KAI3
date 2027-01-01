"""A13 matched selection. Vary only how eligible double additions are scored."""
import argparse
from time import perf_counter,sleep
from experiments.ranking import EncodeSets as enc
from experiments.ranking.EncodeSets import a5,a6,a10,a11,ce,DEST
from experiments.ranking.LearnedRelevance import gains,OUT as A12
from experiments.evidence_selection.SetShortlist import export

OUT = enc.CACHE.parent / "set_selection"
ARMS = ("independent","forward","reverse","mean","absolute","direct")


def objectives(pack,options,logits,joint):
    """Match double-set gain distributions so changing order cannot rescale all swaps."""
    absolute,rank = gains(logits)
    base = {s:sum(rank[j] for j in s) for _,s in options}
    costs = {s:len(s)+sum(pack.cost(j) for j in s)/800 for s in base}
    doubles = [s for s in base if len(s)==2]
    profile = sorted((base[s] for s in doubles),reverse=True)
    fwd = {s:joint[f"{s[0]},{s[1]}"] for s in doubles}
    rev = {s:joint[f"{s[1]},{s[0]}"] for s in doubles}
    avg = {s:(fwd[s]+rev[s])/2 for s in doubles}
    values = {"independent":base}
    for mode,scores in (("forward",fwd),("reverse",rev),("mean",avg)):
        order = sorted(doubles,key=lambda s:-scores[s])
        values[mode] = {**base,**dict(zip(order,profile))}
    values["absolute"] = {s:sum(absolute[j] for j in s) for s in base}
    mapped,_ = gains(avg)
    values["direct"] = {**values["absolute"],**{s:2*mapped[s] for s in doubles}}
    return {k:sorted(((v-costs[s],s) for s,v in arm.items()),key=lambda x:-x[0])
            for k,arm in values.items()}


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    raw = a5.read(enc.CACHE/(key+".json"))
    _,_,scores,top,eligible,identity = enc.prepare(job,tok)
    assert raw["identity"]==identity and raw["top"]==top
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    field = "session" if i is None else "session_index"
    start = perf_counter()
    pack = a10.Pack(pairs,original,qa["question"],tok,field)
    options = a11.candidates(pack,top,None)
    # Stable shortlist order for exact ties, independent of A11 heuristic scores.
    options.sort(key=lambda item:(len(item[1]),tuple(top.index(j) for j in item[1])))
    assert [s for _,s in options if len(s)==2]==eligible
    arms = objectives(pack,options,scores,raw["scores"])
    selected = {m:a11.optimize(pack,opts,None,"joint") for m,opts in arms.items()}
    elapsed = perf_counter()-start
    a5.lr.save(OUT/(key+".json"),dict(identity=identity,rows=selected))
    # Labels below this point are for reporting only.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    needed = tuple(j for j in top if any(e.metadata["dialogue_id"] in missing for e in pairs[j]))
    present = missing<={e.metadata["dialogue_id"] for j in needed for e in pairs[j]}
    possible = bool(missing and present and len(needed)<=2 and sum(pack.cost(j) for j in needed)<=800)
    old = a5.read(A12/(key+".json"))
    selected.update(pairs3200=base,pairs6000=wide,full_rank=old["rows"]["rank"])
    pool = list(scores)
    def ranks(indices):
        return " ".join(str(pool.index(j)+1) for j in indices)
    for mode,r in selected.items():
        ids = set(r["ids"])
        assert len(ids)==len(r["ids"]) and 0<r["tokens"]<=(6000 if mode=="pairs6000" else 3200)
        assert r.get("incoming",0)<=800
        added = tuple(sorted(r.get("added",[])))
        target = next((k for k,(_,s) in enumerate(arms.get(mode,[]),1) if s==needed),None) if possible else None
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
            required=len(gold),found=len(ids&gold),complete=int(gold<=ids) if gold else "",
            gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),tokens=r["tokens"],
            incoming=r.get("incoming",0),added=len(added),chosen=ranks(added),needed_in_top=ranks(needed),
            eligible=int(possible),target_rank=target,doubles=len(eligible),clipped=raw["clipped"],
            encode_ms=round(1000*raw["seconds"],3),selection_ms=round(1000*elapsed,3))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--wait",action="store_true")
    args = cli.parse_args()
    DEST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        if args.wait:
            deadline = perf_counter()+300
            while not (enc.CACHE/(job[0]+".json")).exists() and perf_counter()<deadline:
                sleep(1)
        rows.extend(run(job,counts))
        if n%25==0:
            print(n,flush=True)
    assert n==250 and len(rows)==2250
    export("cases.csv",rows)


if __name__=="__main__":
    main()
