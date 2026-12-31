"""A15. Source agreement and diversity on A14's frozen mixed pools."""
import csv
import json
from hashlib import sha256
from time import perf_counter
from experiments.ranking import GranularityEval as a14
from experiments.ranking.GranularityEval import gi,a5,a6,a10,a11,a12,ce

DEST = a14.DEST.parent / "source-aware"
CACHE = a14.CACHE.parent / "source_aware"
SOURCES = ("pair","turn","session")
ARMS = ("mixed","agreement","source_only","clue_only","diverse","combined")
BONUS = 0.5


def provenance(pools):
    """Primary source is the earliest interleaving occurrence, with A14 tie order."""
    mixed = pools["mixed"]
    assert gi.interleave([pools[m] for m in SOURCES])[:len(mixed)]==mixed
    ranks = {s:{j:r for r,j in enumerate(pools[s])} for s in SOURCES}
    return {j:tuple(sorted((s for s in SOURCES if j in ranks[s]),key=lambda s:ranks[s][j]))
            for j in mixed}


def constraints(added,origin,rank,features,query):
    if len(added)<2:
        return True,True
    first,second = sorted(added,key=rank.get)
    terms,dates,names = features[first]
    more,other_dates,other_names = features[second]
    distinct = origin[first][0]!=origin[second][0]
    clue = bool((more-terms)&query or other_dates-dates or other_names-names)
    return distinct,clue


def policies(options,origin,rank,features,query):
    arms = {m:[] for m in ARMS}
    for score,added in options:
        different,clue = constraints(added,origin,rank,features,query)
        bonus = BONUS*sum(len(origin[j])-1 for j in added)
        for m in ARMS:
            if m in ("source_only","diverse","combined") and not different:
                continue
            if m in ("clue_only","diverse","combined") and not clue:
                continue
            value = score+bonus if m in ("agreement","combined") else score
            arms[m].append((value,added))
    return {m:sorted(v,key=lambda x:-x[0]) for m,v in arms.items()}


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    index = a5.read(gi.CACHE/(key+".json"))
    pools = index["pools"]
    pool = pools["mixed"]
    old = a5.read(a11.CACHE/(key+".json"))
    assert index["identity"]==gi.identity(job,old["pool"])
    saved = a5.read(ce.CACHE/(key+".json"))
    _,q,digest = ce.payload(job)
    assert saved["digest"]==digest
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    data = a5.read(a14.CACHE/(key+".json"))
    identity = sha256(json.dumps([index["identity"],digest,pools]).encode()).hexdigest()
    assert data["identity"]==identity
    raw = {**saved["scores"],**data["extra"]}
    logits = {j:raw[str(j)] for j in pool}
    rank = {j:r for r,j in enumerate(sorted(pool,key=lambda j:-logits[j]),1)}
    start = perf_counter()
    pack = a10.Pack(pairs,original,q,tok,"session" if i is None else "session_index")
    options = a12.rescore(pack,a11.candidates(pack,pool,old["lead"]),logits)["rank"]
    origin = provenance(pools)
    features = {j:a6.features(pairs[j]) for j in pool}
    variants = policies(options,origin,rank,features,pack.query)
    rows = {m:a11.optimize(pack,v,old["lead"],"joint") for m,v in variants.items()}
    elapsed = round(1000*(perf_counter()-start),3)
    assert all(rows["mixed"][k]==data["rows"]["mixed"][k] for k in ("ids","score","tokens"))
    a5.lr.save(CACHE/(key+".json"),dict(identity=identity,rows=rows,origin=origin,rank=rank))
    # Only the retrospective audit has access to marked evidence.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    needed = [j for j in pool if any(e.metadata["dialogue_id"] in missing for e in pairs[j])]
    for mode,r in rows.items():
        ids = set(r["ids"])
        added = r["added"]
        assert len(ids)==len(r["ids"]) and 0<r["tokens"]<=3200 and r["incoming"]<=800
        def describe(indices):
            return " ".join(f"{rank[j]}/{origin[j][0]}/{len(origin[j])}" for j in sorted(indices,key=rank.get))
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
            required=len(gold),missing=len(missing),found=len(ids & gold),
            complete=int(gold<=ids) if gold else "",gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),
            tokens=r["tokens"],incoming=r["incoming"],added=len(added),chosen=describe(added),
            needed_in_pool=describe(needed),changed=int(ids!=set(rows["mixed"]["ids"])),
            replay_ms=elapsed,**a14.coverage(pairs,pool,missing,added,pack))
    if missing:
        for j in pool:
            yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,rank=rank[j],
                       primary=origin[j][0],votes=len(origin[j]),useful=int(j in needed),
                       **{m:int(j in r["added"]) for m,r in rows.items()})


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows,votes = [],[]
    for n,job in enumerate(a5.jobs(tok),1):
        for r in run(job,counts):
            (rows if "mode" in r else votes).append(r)
        if n%50==0:
            print(n,flush=True)
    assert n==250 and len(rows)==1500
    export("cases.csv",rows)
    export("candidates.csv",votes)


if __name__=="__main__":
    main()
