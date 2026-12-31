"""Post-hoc scoring breakdown for A10's three two-pair opportunities."""
import csv
from experiments.evidence_selection.JointSelection import a5,a10,DEST,CACHE,candidates,export


def main():
    with (DEST/"trace.csv").open(encoding="utf8") as f:
        targets = {r["key"]:r for r in csv.DictReader(f) if r["dataset"]=="LoCoMo"}
    rows = []
    tok = a5.get_provider_tokenizer()
    for job in a5.jobs(tok):
        key,pairs,ranking,base,qa,_,_ = job
        if key not in targets:
            continue
        old = a5.read(CACHE/(key+".json"))
        pool = old["pool"]
        prior = set(base["ids"])
        original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
        pack = a10.Pack(pairs,original,qa["question"],tok,"session")
        options = candidates(pack,pool,old["lead"])
        neutral = candidates(pack,pool,None)
        needed = tuple(pool[int(n)-1] for n in targets[key]["needed"].split())
        for kind,added in [("required",needed),("selected",tuple(old["rows"]["joint"]["added"]))]:
            row = pack.try_pack(added)
            assert row is not None
            def locate(seq):
                return next((k,score) for k,(score,s) in enumerate(seq,1) if s==added)
            rank,score = locate(options)
            neutral_rank,neutral_score = locate(neutral)
            if kind=="required":
                assert rank==int(targets[key]["rank_before_penalty"])
            retained = set(row["ids"])
            penalty = sum(1/(1+k/5) for k,j in enumerate(original)
                          if pairs[j][0].metadata["dialogue_id"] not in retained)
            if kind=="selected":
                assert round(score-penalty,6)==old["rows"]["joint"]["score"]
            rows.append(dict(key=key,kind=kind,question_terms=len(pack.query),
                             matched=len(pack.cover(added)),new=len(pack.cover(added)-pack.known),
                             rank=rank,rank_without_lead=neutral_rank,score=round(score,3),
                             no_lead_score=round(neutral_score,3),penalty=round(penalty,3),
                             final=round(score-penalty,3)))
        if len(rows)==2*len(targets):
            break
    assert len(rows)==6
    export("breakdown.csv",rows)


if __name__=="__main__":
    main()
