"""A7. One variable-size swap per query, with matched size and selectivity controls."""
from time import perf_counter
import csv
from experiments.retrieval import AdaptiveRetrieval as a6
from experiments.retrieval.AdaptiveRetrieval import a5

DEST = a6.DEST.parent / "variable-replacement"
CACHE = a6.CACHE.parent / "variable"
POLICIES = ("single400","single800","protected800")


def propose(pairs, original, candidates, question, tok, cap=3200):
    """Inspect the first eight unseen pairs. No evidence labels or answers."""
    unseen = [i for i in dict.fromkeys(candidates) if i not in original][:8]
    feats = {i:a6.features(pairs[i]) for i in original+unseen}
    def render(indices):
        entries = [e for i in sorted(indices) for e in pairs[i]]
        return dict(ids=[e.metadata["dialogue_id"] for e in entries],
                    tokens=tok.count("\n\n".join(e.text for e in entries)))
    base = render(original)
    assert 0<base["tokens"]<=cap
    choices,trace = {},[]
    for rank,i in enumerate(unseen,1):
        size = render([i])["tokens"]+1
        info = dict(pair=i,rank=rank,size=size,removed=0,reason="oversize")
        trace.append(info)
        if size>800:
            continue
        keep = original.copy()
        # Protect the first pair. Skip an eviction if it loses a covered query term.
        def safe(indices):
            return a6.gate(question,original,indices+[i],feats)!="lost_term"
        total = base["tokens"]+size
        trial = None
        for j in reversed(original[1:]+[None]):
            if j is not None:
                reduced = [k for k in keep if k!=j]
                if not safe(reduced):
                    continue
                keep = reduced
                total -= render([j])["tokens"]+1
            if total<=cap+len(original)+2:
                trial = render(keep+[i])
                if trial["tokens"]<=cap:
                    break
        if trial is None or trial["tokens"]>cap:
            info["reason"] = "protected"
            continue
        reason = a6.gate(question,original,keep+[i],feats)
        assert reason!="lost_term"
        info.update(reason=reason,removed=len(original)-len(keep))
        for policy in POLICIES:
            if policy=="single400" and size>400:
                continue
            if policy!="protected800" and reason=="no_linked_gain":
                continue
            choices.setdefault(policy,(trial,info))
    for policy in POLICIES:
        choices.setdefault(policy,(base,dict(pair=-1,rank=0,size=0,removed=0,reason="unchanged")))
    return choices,trace


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    controls = a5.read(a6.CACHE/(key+".json"))
    def indices(row):
        ids = set(row["ids"])
        return [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in ids]
    original = indices(base)
    field = "session" if i is None else "session_index"
    contexts,traces,details = {},{},{}
    for mode in a6.MODES:
        candidates = indices(wide) if mode=="deeper" else a5.search(
            pairs,original[:5],qa["question"],mode,field)
        start = perf_counter()
        picks,traces[mode] = propose(pairs,original,candidates,qa["question"],tok)
        elapsed = round(1000*(perf_counter()-start),3)
        for policy,(context,info) in picks.items():
            arm = mode+"_"+policy
            contexts[arm] = context
            details[arm] = dict(**info,comparison_ms=elapsed)
        for suffix in ("gate","800"):
            arm = mode+"_"+suffix
            contexts[arm] = controls[arm]
    for arm,row in zip(("pairs3200","pairs6000"),(base,wide)):
        assert controls[arm]==dict(ids=row["ids"],tokens=row["tokens"])
        contexts[arm] = controls[arm]
    a5.lr.save(CACHE/(key+".json"),dict(contexts=contexts,traces=traces))
    gold = (set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()) if i is None else (
        set() if "_abs" in qa["question_id"] else a5.marked_ids(qa))
    prior = set(base["ids"])
    for arm,row in contexts.items():
        ids = set(row["ids"])
        assert len(ids)==len(row["ids"]) and 0<row["tokens"]<=(6000 if arm=="pairs6000" else 3200)
        meta = details.get(arm,dict(pair="",rank="",size="",removed="",reason="control",comparison_ms=""))
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,arm=arm,
                   required=len(gold),found=len(gold & ids),complete=int(gold<=ids) if gold else "",
                   gained=len(gold & (ids-prior)),lost=len(gold & (prior-ids)),
                   changed=int(ids!=prior),tokens=row["tokens"],**meta)
    for mode,trace in traces.items():
        for item in trace:
            ids = {e.metadata["dialogue_id"] for e in pairs[item["pair"]]}
            if ids & (gold-prior):
                yield dict(key=key,mode=mode,**item,
                           selected=int(details[mode+"_single800"]["pair"]==item["pair"]))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows,hits = [],[]
    for n,job in enumerate(a5.jobs(tok),1):
        for r in run(job,counts):
            (rows if "arm" in r else hits).append(r)
        if n%50==0:
            print(n,flush=True)
    assert len({r["key"] for r in rows})==250 and len(rows)==5500
    export("cases.csv",rows)
    export("missing-pairs.csv",hits)


if __name__=="__main__":
    main()
