"""LoCoMo discovery only, before scoring. Union is an unmatched diagnostic."""
from experiments.ranking.GranularityAudit import read
from experiments.ranking.GranularityEval import gi,a5,a10,MODES,DEST,export


def main():
    samples = {s["sample_id"]:s for s in a5.read(a5.BASE/"dataset.json")}
    rows = []
    DEST.mkdir(exist_ok=True)
    for r in read(a10.DEST/"cases.csv"):
        if r["mode"]!="single" or r["dataset"]!="LoCoMo" or not int(r["missing"]):
            continue
        key = r["key"]
        sid,j = key.rsplit("-",1)
        sample = samples[sid]
        gold = set(" ".join(sample["qa"][int(j)]["evidence"]).split())
        pairs = a5.group(a5.conversation_entries(sample["conversation"]),"session")
        base = a5.read(a10.a8.CACHE/(key+".json"))["contexts"]["pairs3200"]
        missing = gold-set(base["ids"])
        assert len(missing)==int(r["missing"])
        pools = a5.read(gi.CACHE/(key+".json"))["pools"]
        union = set().union(*pools.values())
        def found(pool):
            return len(missing & {e.metadata["dialogue_id"] for i in pool for e in pairs[i]})
        counts = {m:found(pools[m]) for m in MODES}
        assert counts["original"]==int(r["discovered"])
        rows.append(dict(key=key,missing=len(missing),**counts,union=found(union),union_size=len(union)))
    assert len(rows)==53
    export("locomo-discovery.csv",rows)
    for mode in (*MODES,"union"):
        full = [r for r in rows if r[mode]==r["missing"]]
        print(mode,len(full),"new",sum(r["original"]<r["missing"] for r in full))


if __name__=="__main__":
    main()
