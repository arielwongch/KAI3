"""Post-hoc selection trace for LoCoMo cases requiring two feasible additions."""
import csv
from experiments.evidence_selection.MultiEvidence import DEST,CACHE,a5,export


def main():
    with (DEST/"cases.csv").open(encoding="utf8") as f:
        targets = [r["key"] for r in csv.DictReader(f) if r["dataset"]=="LoCoMo"
                   and r["mode"]=="single" and r["diagnosis"]=="fits_2"]
    samples = {s["sample_id"]:s for s in a5.read(a5.BASE/"dataset.json")}
    rows = []
    for key in targets:
        sid,index = key.rsplit("-",1)
        sample = samples[sid]
        gold = set(" ".join(sample["qa"][int(index)]["evidence"]).split())
        pairs = a5.group(a5.conversation_entries(sample["conversation"]),"session")
        result = a5.read(CACHE/(key+".json"))
        pool = result["pool"]
        required = [j for j in pool if any(e.metadata["dialogue_id"] in gold for e in pairs[j])]
        assert len(required)==2
        def ranks(indices):
            return " ".join(str(pool.index(i)+1) for i in indices)
        rows.append(dict(key=key,pool=len(pool),needed=ranks(required),
                         **{mode:ranks(row["added"]) for mode,row in result["rows"].items()}))
    if rows:
        export("two-pair-trace.csv",rows)


if __name__=="__main__":
    main()
