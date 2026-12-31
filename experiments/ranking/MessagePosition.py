"""A16 post-hoc position and word overlap controls, plus independent context audit."""
from experiments.packing.MessagePacking import a5,a6,a10,a11,a14,a15,ident,OUT,DEST,export
from experiments.ranking.EncodeTurns import gi
from experiments.packing.MessageAudit import read


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    old = a5.read(OUT/(key+".json"))["rows"]
    prior = set(base["ids"])
    original = [j for j in ranking if ident(pairs[j][0]) in prior]
    pool = a5.read(gi.CACHE/(key+".json"))["pools"]["mixed"]
    ranks = a5.read(a15.CACHE/(key+".json"))["rank"]
    logits = {j:-ranks[str(j)] for j in pool}
    lead = a5.read(a11.CACHE/(key+".json"))["lead"]
    field = "session" if i is None else "session_index"
    q = qa["question"]
    terms = set(a5.terms(q))
    def overlap(e):
        return len(terms & set(a5.terms(a10.a9.spoken([e]))))
    controls = {}
    for name,choose in [("first",lambda p:p[0]),("last",lambda p:p[-1]),
                        ("overlap",lambda p:max(p,key=overlap))]:
        view = list(pairs)
        for j in pool:
            view[j] = [choose(pairs[j])]
        pack = a10.Pack(view,original,q,tok,field)
        controls[name] = a14.rerank(pack,pool,logits,lead)
    for r in [*old.values(),*controls.values()]:
        ids = set(r["ids"])
        entries = [e for p in pairs for e in p if ident(e) in ids]
        assert [ident(e) for e in entries]==r["ids"]
        assert tok.count("\n\n".join(e.text for e in entries))==r["tokens"]<=3200
        extra = ids-prior
        incoming = [j for j,p in enumerate(pairs) if any(ident(e) in extra for e in p)]
        assert set(incoming)==set(r["added"]) and len(incoming)<=2
        assert sum(tok.count("\n\n".join(e.text for e in pairs[j] if ident(e) in ids))+1
                   for j in incoming)==r["incoming"]<=800
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    if gold:
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,required=len(gold),
                   first_marks=sum(ident(p[0]) in gold for p in pairs),
                   whole=len(gold&set(old["whole"]["ids"])),single=len(gold&set(old["single"]["ids"])),
                   **{m:len(gold&set(r["ids"])) for m,r in controls.items()})


def main():
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows = [r for job in a5.jobs(tok) for r in run(job,counts)]
    assert len(rows)==198
    export("position.csv",rows)
    reference = {r["key"]:r for r in read(a11.DEST/"cases.csv") if r["mode"]=="pairs6000"}
    stats = []
    for ds in ("LoCoMo","LongMemEval"):
        batch = [r for r in rows if r["dataset"]==ds]
        def score(arm):
            return [int(r[arm]==r["required"]) for r in batch]
        for mode in ("whole","first","last","overlap","pairs6000","single"):
            other = (score(mode) if mode!="pairs6000" else
                     [int(reference[r["key"]]["complete"]) for r in batch])
            stats.append(dict(dataset=ds,reference=mode,n=len(batch),complete=sum(other),
                              first_marks=sum(r["first_marks"] for r in batch),
                              required=sum(r["required"] for r in batch),**a5.paired(score("single"),other)))
    export("position-summary.csv",stats)


if __name__=="__main__":
    main()
