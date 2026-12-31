"""Post-hoc A15 diagnostic. Hold A14 admission count and cap incoming cost per case."""
from experiments.retrieval.SourceAware import a5,a6,a10,a11,a12,gi,CACHE,DEST,export,policies,BONUS


def bounded(pack,options,baseline):
    # Always keep the original A14 choice as an available fallback.
    eligible = [(score,s) for score,s in options if len(s)==len(baseline["added"]) and
                sum(pack.cost(j) for j in s)<=baseline["incoming"]]
    if not eligible:
        return baseline
    result = a11.optimize(pack,eligible,None,"joint")
    if not result["added"] or result["score"]<=baseline["score"]:
        return baseline
    return result


def run(job,tok):
    key,pairs,ranking,base,qa,_,i = job
    frozen = a5.read(CACHE/(key+".json"))
    saved = frozen["rows"]["mixed"]
    pool = a5.read(gi.CACHE/(key+".json"))["pools"]["mixed"]
    ids = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    lead = a5.read(a11.CACHE/(key+".json"))["lead"]
    pack = a10.Pack(pairs,original,qa["question"],tok,"session" if i is None else "session_index")
    ranks = {j:frozen["rank"][str(j)] for j in pool}
    origin = {j:frozen["origin"][str(j)] for j in pool}
    # Only ordering is used by the A12 rank arm.
    options = a12.rescore(pack,a11.candidates(pack,pool,lead),{j:-ranks[j] for j in pool})["rank"]
    variants = policies(options,origin,ranks,{j:a6.features(pairs[j]) for j in pool},pack.query)
    baseline = a11.optimize(pack,variants["mixed"],None,"joint")
    assert baseline["ids"]==saved["ids"] and baseline["score"]==saved["score"]
    # Compare a proposed swap to the same objective evaluated on the baseline.
    decisions = {}
    for mode in ("agreement","diverse","combined"):
        opts = variants[mode]
        # If a diversity constraint rejects the baseline, fall back to it unless
        # an eligible set obtains a higher adjusted score at the same cost cap.
        current = dict(baseline)
        if mode in ("agreement","combined"):
            current["score"] = round(current["score"]+BONUS*sum(len(origin[j])-1 for j in baseline["added"]),6)
        r = bounded(pack,opts,current)
        assert len(r["added"])==len(saved["added"]) and r["incoming"]<=saved["incoming"]
        decisions[mode] = r
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    if not gold:
        return
    for mode,r in decisions.items():
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
                   changed=int(r["ids"]!=saved["ids"]),baseline=int(gold<=set(saved["ids"])),
                   complete=int(gold<=set(r["ids"])),found=len(gold&set(r["ids"])),
                   incoming=r["incoming"],allowed=saved["incoming"])


def main():
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows = [r for job in a5.jobs(tok) for r in run(job,counts)]
    assert len(rows)==594
    export("bounded.csv",rows)
    for ds in ("LoCoMo","LongMemEval"):
        for mode in ("agreement","diverse","combined"):
            batch = [r for r in rows if r["dataset"]==ds and r["mode"]==mode]
            print(ds,mode,{k:sum(r[k] for r in batch) for k in ("changed","complete","found")},
                  [r["key"] for r in batch if r["baseline"]!=r["complete"]])


if __name__=="__main__":
    main()
