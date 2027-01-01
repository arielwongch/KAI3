"""A11. Joint zero-, one- and two-pair selection on frozen A10 pools."""
from itertools import combinations
from time import perf_counter
import csv
from experiments.evidence_selection import MultiEvidence as a10
from experiments.evidence_selection.MultiEvidence import a5,a6

DEST = a10.DEST.parent / "joint-selection"
CACHE = a10.CACHE.parent / "joint"
ARMS = ("locked","one","unpenalized","joint")


def candidates(pack,pool,lead):
    """Score every size-eligible set without reference annotations."""
    assert len(pool)==len(set(pool)) and not set(pool).intersection(pack.original)
    hits = {j:pack.terms[j] & pack.query for j in pool}
    rank = {j:1/(1+k/5) for k,j in enumerate(pool)}
    options = []
    for n in (1,2):
        for added in combinations(pool,n):
            size = sum(pack.cost(j) for j in added)
            if size>800:
                continue
            covered = set().union(*(hits[j] for j in added))
            # Reward additional query words only once. A routed lead earns
            # a preference but can be displaced by stronger combined evidence.
            score = (len(covered)+len(covered-pack.known)+1.5*(lead in added)
                     +sum(rank[j] for j in added)-n-size/800)
            if n==2:
                x,y = added
                if hits[x]-hits[y] and hits[y]-hits[x]:
                    score += 1
                if pack.sessions[x]!=pack.sessions[y] and hits[x] and hits[y]:
                    score += 0.5
            options.append((score,added))
    return sorted(options,key=lambda r:-r[0])


def optimize(pack,options,lead,arm):
    """Stable ties favor the first proposal. Penalties can only reduce score."""
    if arm not in ARMS:
        raise ValueError(arm)
    best = 0
    chosen = pack.try_pack(())
    for upper,added in options:
        if upper<=best:
            break
        if arm=="one" and len(added)>1:
            continue
        if arm=="locked" and lead is not None and lead not in added:
            continue
        row = pack.try_pack(added)
        if row is None:
            continue
        value = upper
        if arm!="unpenalized":
            kept = set(row["ids"])
            value -= sum(1/(1+k/5) for k,j in enumerate(pack.original)
                         if pack.pairs[j][0].metadata["dialogue_id"] not in kept)
        if value>best:
            best,chosen = value,row
    return dict(**chosen,score=round(best,6))


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    frozen = a5.read(a10.CACHE/(key+".json"))
    pool = frozen["pool"]
    lead = frozen["lead"]
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    field = "session" if i is None else "session_index"
    start = perf_counter()
    pack = a10.Pack(pairs,original,qa["question"],tok,field)
    assert pack.base==dict(ids=base["ids"],tokens=base["tokens"])
    options = candidates(pack,pool,lead)
    rows = {arm:optimize(pack,options,lead,arm) for arm in ARMS}
    elapsed = round(1000*(perf_counter()-start),2)
    a5.lr.save(CACHE/(key+".json"),dict(pool=pool,lead=lead,rows=rows))
    # Retrospective diagnostics only, after all choices have been frozen.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    required = [j for j in pool if any(e.metadata["dialogue_id"] in missing for e in pairs[j])]
    target_rank = next((k for k,(_,added) in enumerate(options,1) if list(added)==required),None)
    rows.update(single=frozen["rows"]["single"],complement=frozen["rows"]["complement"],
                pairs3200=base,pairs6000=wide)
    for arm,row in rows.items():
        ids = set(row["ids"])
        assert len(ids)==len(row["ids"]) and 0<row["tokens"]<=(6000 if arm=="pairs6000" else 3200)
        added = row.get("added",[])
        assert row.get("incoming",0)<=800
        def ranks(indices):
            return " ".join(str(pool.index(j)+1) for j in indices)
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=arm,
                   required=len(gold),found=len(gold & ids),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),tokens=row["tokens"],
                   added=len(added),incoming=row.get("incoming",0),evicted=row.get("evicted",0),
                   lead_kept=int(lead in added),chosen=ranks(added),needed_in_pool=ranks(required),
                   target_rank=target_rank,eligible=len(options),replay_ms=elapsed)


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
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        rows.extend(run(job,counts))
        if n%25==0:
            print(n,flush=True)
    assert len(rows)==2000 and len({r["key"] for r in rows})==250
    export("cases.csv",rows)


if __name__=="__main__":
    main()
