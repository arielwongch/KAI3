"""Trace newly complete mixed pools and dropped LoCoMo opportunities."""
from experiments.ranking.GranularityAudit import read
from experiments.ranking.GranularityEval import a10,a5,ce,gi,CACHE,DEST,export


def main():
    samples = {s["sample_id"]:s for s in a5.read(a5.BASE/"dataset.json")}
    rows = []
    for r in read(DEST/"locomo-discovery.csv"):
        missing = int(r["missing"])
        before = int(r["original"])==missing
        after = int(r["mixed"])==missing
        if before==after:
            continue
        key = r["key"]
        sid,num = key.rsplit("-",1)
        sample = samples[sid]
        pairs = a5.group(a5.conversation_entries(sample["conversation"]),"session")
        gold = set(" ".join(sample["qa"][int(num)]["evidence"]).split())
        baseline = a5.read(a10.a8.CACHE/(key+".json"))["contexts"]["pairs3200"]
        required = gold-set(baseline["ids"])
        assert len(required)==missing
        index = a5.read(gi.CACHE/(key+".json"))
        output = a5.read(CACHE/(key+".json"))
        scores = {**a5.read(ce.CACHE/(key+".json"))["scores"],**output["extra"]}
        source = "mixed" if after else "original"
        order = sorted(index["pools"][source],key=lambda j:-scores[str(j)])
        targets = [j for j in order if any(e.metadata["dialogue_id"] in required for e in pairs[j])]
        chosen = output["rows"][source]
        selected = set(chosen["added"])
        packed = set(chosen["ids"])
        tok = a5.get_provider_tokenizer()
        cost = sum(tok.count("\n\n".join(e.text for e in pairs[j]))+1 for j in targets)
        if len(targets)>2 or cost>800:
            cause = "over allowance"
        elif not set(targets)<=selected:
            cause = "unselected"
        elif not gold<=packed:
            cause = "eviction"
        else:
            cause = "complete"
        rows.append(dict(key=key,full_pool=source,required_ranks=" ".join(str(order.index(j)+1) for j in targets),
                         incoming_cost=cost,selected_ranks=" ".join(str(order.index(j)+1) for j in chosen["added"]),
                         outcome=cause))
    export("mixed-trace.csv",rows)


if __name__=="__main__":
    main()
