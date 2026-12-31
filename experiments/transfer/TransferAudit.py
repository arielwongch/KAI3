"""A17 offline audit. API calls are confined to TransferAnswers.py."""
import csv
from statistics import mean,median
from experiments.transfer.TransferContexts import ARMS,OUT,DEST,cohort,lp,lm,a5,family
from experiments.transfer.TransferAnswers import requests_for


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def audit_split(cases,manifest):
    source = lp.read(lp.DATA/"longmemeval_s_cleaned.json")
    exclude = set(map(family,manifest["excluded"]))
    previous = [s for s in source if family(s["question_id"]) in exclude]
    assert len({family(s["question_id"]) for s in cases})==50
    assert all(family(s["question_id"]) not in exclude for s in cases)
    def history(s):
        return lm.sha(s["haystack_sessions"])
    hashes = {history(s) for s in cases}
    assert len(hashes)==50 and not hashes.intersection(map(history,previous))
    old_questions = {s["question"].casefold().strip() for s in previous}
    overlap = sum(s["question"].casefold().strip() in old_questions for s in cases)
    return dict(fresh_histories=len(hashes),excluded_dataset_cases=len(previous),
                repeated_question_text=overlap)


def groups(rows):
    yield "all",rows
    yield "answerable",[r for r in rows if not r["abstain"]]
    yield "abstention",[r for r in rows if r["abstain"]]
    yield "multiple",[r for r in rows if r["required"]>=2]
    for kind in lm.TYPES:
        yield kind,[r for r in rows if r["kind"]==kind]


def compare(a,b):
    assert [r["key"] for r in a]==[r["key"] for r in b]
    result = a5.paired([r["correct"] for r in a],[r["correct"] for r in b])
    return dict(**result,same_prompt=sum(x["identity"]==y["identity"] for x,y in zip(a,b)))


def timing(r):
    return r["lookup_s"]+r["answer_s"]


def main():
    cases,manifest = cohort()
    assert manifest==lp.read(OUT/"manifest.json")==lp.read(DEST/"cohort.json")
    check = audit_split(cases,manifest)
    tok = a5.get_provider_tokenizer()
    by = {arm:[] for arm in ARMS}
    unique = {}
    for i,case in enumerate(cases):
        ctx = lp.read(OUT/f"context-{i:02d}.json")
        jobs = requests_for(case,ctx,manifest,tok)
        done = lp.read(OUT/f"done-{i:02d}.json")
        assert done=={a:k for k,j in jobs.items() for a in j["arms"]}
        abstain = "_abs" in case["question_id"]
        gold = set() if abstain else a5.marked_ids(case)
        for arm in ARMS:
            key = done[arm]
            row = ctx["rows"][arm]
            ids = set(row["ids"])
            result = lp.read(OUT/f"qa-{key}.json")
            assert key==result["identity"]
            requests = result["requests"]
            unique[key] = requests
            answers = [x for x in requests if x["phase"]=="answer" and x["status"]=="completed"]
            assert len(answers)==1 and any(x["phase"]=="judge" and x["status"]=="completed" for x in requests)
            answer = answers[0]
            assert answer["tokens"]==answer["prompt_tokens"]+answer["completion_tokens"]
            by[arm].append(dict(key=case["question_id"],mode=arm,kind=case["question_type"],
                abstain=int(abstain),required=len(gold),found=len(ids&gold),
                complete=int(gold<=ids) if gold else "",correct=result["judgment"]["correct"],
                context=row["reader_tokens"],budget_count=row["tokens"],messages=len(ids),
                input_tokens=answer["prompt_tokens"],output_tokens=answer["completion_tokens"],
                tokens=answer["tokens"],build_s=row["build"],lookup_s=row["lookup"],
                answer_s=result["answer_seconds"],identity=key,question=case["question"],
                prediction=result["prediction"],reference=case["answer"]))
    check["distinct_prompts"] = len(unique)
    check["returned_models"] = sorted({str(x["returned_model"]) for req in unique.values()
                                      for x in req if x["status"]=="completed"})
    for phase in ("answer","judge"):
        records = [x for req in unique.values() for x in req if x["phase"]==phase]
        check[phase] = dict(attempts=len(records),completed=sum(x["status"]=="completed" for x in records),
            tokens=sum(x["tokens"] or 0 for x in records),unknown_usage=sum(x["tokens"] is None for x in records))
    lp.save(DEST/"usage.json",check)
    summary,paired,resources,transitions,review = [],[],[],[],[]
    for arm,rows in by.items():
        for label,batch in groups(rows):
            marked = [r for r in batch if r["required"]]
            summary.append(dict(mode=arm,subset=label,n=len(batch),correct=sum(r["correct"] for r in batch),
                annotated=len(marked),complete=sum(r["complete"] for r in marked),
                correct_complete=sum(r["correct"] for r in marked if r["complete"]),
                correct_incomplete=sum(r["correct"] for r in marked if not r["complete"]),
                marks=sum(r["required"] for r in marked),found=sum(r["found"] for r in marked)))
        def avg(f):
            return round(mean(r[f] for r in rows),3)
        resources.append(dict(mode=arm,mean_context=avg("context"),mean_input=avg("input_tokens"),
            mean_output=avg("output_tokens"),total_answer_tokens=sum(r["tokens"] for r in rows),
            mean_build_s=avg("build_s"),mean_lookup_s=avg("lookup_s"),mean_answer_s=avg("answer_s"),
            mean_warm_s=round(mean(map(timing,rows)),3),median_warm_s=round(median(map(timing,rows)),3),
            mean_cold_s=round(mean(timing(r)+r["build_s"] for r in rows),3)))
        if arm=="single":
            continue
        for label,batch in groups(rows):
            if label in ("all","answerable","abstention","multiple"):
                single = dict(groups(by["single"]))[label]
                paired.append(dict(method="single",reference=arm,subset=label,**compare(single,batch)))
        for a,b in zip(by["single"],rows):
            if a["correct"]!=b["correct"] or a["complete"]!=b["complete"]:
                transitions.append(dict(key=a["key"],kind=a["kind"],reference=arm,abstain=a["abstain"],
                    single_correct=a["correct"],other_correct=b["correct"],single_complete=a["complete"],
                    other_complete=b["complete"],single_found=a["found"],other_found=b["found"]))
            if arm=="whole" and (a["correct"]!=b["correct"] or a["complete"]!=b["complete"]):
                review.append(dict(key=a["key"],question=a["question"],reference=a["reference"],
                    single=a["prediction"],whole=b["prediction"],single_correct=a["correct"],
                    whole_correct=b["correct"],single_complete=a["complete"],whole_complete=b["complete"]))
    export("summary.csv",summary)
    export("paired.csv",paired)
    export("resources.csv",resources)
    export("questions.csv",[r for rows in by.values() for r in rows])
    if transitions:
        export("transitions.csv",transitions)
    if review:
        export("review.csv",review)


if __name__=="__main__":
    main()
