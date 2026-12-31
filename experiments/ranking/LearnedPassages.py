"""Post-hoc passage ranks for seven A11 regression cases, without transcript text."""
import csv
from experiments.ranking.LearnedRelevance import a11,DEST,CACHE,OUT,a5,gains,export


def main():
    rows = []
    with (a11.DEST/"trace.csv").open(encoding="utf8") as f:
        cases = list(csv.DictReader(f))
    for case in cases:
        key = case["key"]
        frozen = a5.read(a11.CACHE/(key+".json"))
        pool = frozen["pool"]
        raw = a5.read(CACHE/(key+".json"))["scores"]
        scores = {j:raw[str(j)] for j in pool}
        ranking = sorted(pool,key=lambda j:-scores[j])
        relevance,_ = gains(scores)
        decisions = a5.read(OUT/(key+".json"))["rows"]
        for old in map(int,case["needed"].split()):
            j = pool[old-1]
            rows.append(dict(dataset=case["dataset"],key=key,pool_size=len(pool),
                             fusion_rank=old,model_rank=ranking.index(j)+1,
                             logit=round(scores[j],4),gain=round(relevance[j],4),
                             **{m:int(j in d["added"]) for m,d in decisions.items()}))
    assert len(rows)==10
    export("passages.csv",rows)


if __name__=="__main__":
    main()
