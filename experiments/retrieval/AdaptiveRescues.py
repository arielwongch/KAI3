"""Inspect rescued pairs after scoring. Annotations never inform the gate."""
import csv
from experiments.retrieval.AdaptiveRetrieval import a5, CACHE, DEST, features, export


def main():
    with (DEST/"cases.csv").open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    wins = {r["key"] for r in rows if r["arm"]=="pairs3200" and r["complete"]=="0"}
    targets = {r["key"]:r["arm"] for r in rows if r["key"] in wins and r["complete"]=="1"
               and r["arm"]==("neighbors_gate" if r["dataset"]=="LoCoMo" else "lexical_800")}
    tok = a5.get_provider_tokenizer()
    audit = []
    for key,pairs,ranking,base,qa,_,i in a5.jobs(tok):
        if key not in targets:
            continue
        arm = targets[key]
        cached = a5.read(CACHE/(key+".json"))
        prior = set(base["ids"])
        new = set(cached[arm]["ids"])-prior
        gold = set(" ".join(qa["evidence"]).split()) if i is None else a5.marked_ids(qa)
        old_names = set().union(*(features(p)[2] for p in pairs if p[0].metadata["dialogue_id"] in prior))
        for j in ranking:
            pair = pairs[j]
            ids = {e.metadata["dialogue_id"] for e in pair}
            if ids & new & gold:
                cost = tok.count("\n\n".join(e.text for e in pair))+1
                audit.append(dict(key=key,arm=arm,pair_cost=cost,over_400=int(cost>400),
                                  new_name_in_rescued_pair=int(bool(features(pair)[2]-old_names)),
                                  in_6000=int(bool(ids & set(cached["pairs6000"]["ids"])))))
    assert {r["key"] for r in audit}==set(targets)
    export("rescued-pairs.csv",audit)


if __name__=="__main__":
    main()
