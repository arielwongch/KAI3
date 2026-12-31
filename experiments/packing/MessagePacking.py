"""A16. Change the unit sent to the reader while retaining A14 pair relevance."""
import argparse
import csv
from itertools import combinations
from time import perf_counter,sleep
from experiments.ranking.EncodeTurns import CACHE,DEST,payload,a5,a6,a10,a11,a12,a14,a15

OUT = CACHE.parent / "message_packing"
ARMS = ("whole","fixed_single","single","adaptive","a15","a15_trim")


def ident(e):
    return e.metadata["dialogue_id"]


def compact(pairs,pool,scores):
    views = list(pairs)
    for j in pool:
        if len(pairs[j])==2:
            k = max(range(2),key=lambda i:scores[f"{j}.{i}"])
            views[j] = [pairs[j][k]]
    return views


def restore(full,short,result,scores,allowance=800):
    """Try companion subsets without losing any message already selected."""
    added = result["added"]
    selected = set(result["ids"])
    keep = [j for j in full.original if ident(full.pairs[j][0]) in selected]
    extras = {j:next(i for i,e in enumerate(full.pairs[j]) if ident(e) not in selected)
              for j in added if len(full.pairs[j])==2}
    best = result
    best_key = (0,0)
    for n in range(1,len(extras)+1):
        for subset in combinations(extras,n):
            incoming = sum((full if j in subset else short).cost(j) for j in added)
            if incoming>allowance:
                continue
            entries = [e for j in sorted(keep+list(added))
                       for e in (full if j in subset else short).pairs[j]]
            tokens = full.tok.count("\n\n".join(e.text for e in entries))
            key = (n,sum(scores[f"{j}.{extras[j]}"] for j in subset))
            if tokens<=full.cap and key>best_key:
                best_key = key
                best = dict(result,ids=[ident(e) for e in entries],tokens=tokens,incoming=incoming)
    assert selected<=set(best["ids"])
    return best


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    pool,_,q,digest = payload(job)
    enc = a5.read(CACHE/(key+".json"))
    assert digest==enc["digest"]
    prior = set(base["ids"])
    original = [j for j in ranking if ident(pairs[j][0]) in prior]
    assert not set(original).intersection(pool)
    frozen = a5.read(a15.CACHE/(key+".json"))
    ranks = frozen["rank"]
    logits = {j:-ranks[str(j)] for j in pool}
    assert sorted(-v for v in logits.values())==list(range(1,len(pool)+1))
    lead = a5.read(a11.CACHE/(key+".json"))["lead"]
    field = "session" if i is None else "session_index"
    start = perf_counter()
    full = a10.Pack(pairs,original,q,tok,field)
    scores = enc["scores"]
    short = a10.Pack(compact(pairs,pool,scores),original,q,tok,field)
    whole = a14.rerank(full,pool,logits,lead)
    assert whole["ids"]==frozen["rows"]["mixed"]["ids"]
    combined = frozen["rows"]["combined"]
    assert full.try_pack(tuple(combined["added"]))["ids"]==combined["ids"]
    single = a14.rerank(short,pool,logits,lead)
    def trim(row):
        # Removing an incoming companion can change which evictions are safe.
        # Keep the prior context if the same additions no longer fit.
        return short.try_pack(tuple(row["added"])) or short.try_pack(())
    rows = dict(whole=whole,fixed_single=trim(whole),single=single,
                adaptive=restore(full,short,single,scores),a15=combined,a15_trim=trim(combined))
    elapsed = round(1000*(perf_counter()-start),2)
    a5.lr.save(OUT/(key+".json"),dict(digest=digest,rows=rows))
    # No evidence annotations or reference answers enter scoring and packing.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    position = {ident(e):k for k,e in enumerate(e for p in pairs for e in p)}
    for mode,row in rows.items():
        ids = set(row["ids"])
        assert len(ids)==len(row["ids"]) and row["ids"]==sorted(ids,key=position.get)
        assert 0<row["tokens"]<=3200 and row["incoming"]<=800
        omitted = {ident(e) for j in row["added"] for e in pairs[j]}-ids
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
                   required=len(gold),found=len(gold&ids),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),
                   incoming=row["incoming"],tokens=row["tokens"],evicted=row["evicted"],
                   added=len(row["added"]),messages=len(ids-prior),omitted=len(omitted),
                   omitted_marks=len(omitted&gold),changed=int(ids!=set(whole["ids"])),
                   new_choices=int(set(row["added"])!=set(whole["added"])),
                   scored=len(scores),chunks=enc["chunks"],score_ms=round(enc["seconds"]*1000,2),
                   replay_ms=elapsed)


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--wait",action="store_true")
    args = cli.parse_args()
    OUT.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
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
    assert n==250 and len(rows)==1500
    export("cases.csv",rows)


if __name__=="__main__":
    main()
