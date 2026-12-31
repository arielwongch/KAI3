"""A17 paid reader and judge, only for frozen LongMemEval benchmark contexts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter,sleep
from experiments.transfer.TransferContexts import lp,lm,OUT,ARMS,cohort,render,a5


def requests_for(case,contexts,manifest,tok):
    assert contexts["qid"]==case["question_id"]
    assert set(contexts["rows"])==set(ARMS)
    entries = list(lm.history_entries(case))
    jobs = {}
    for arm in ARMS:
        row = contexts["rows"][arm]
        text = render(entries,row["ids"])
        assert text==row["text"] and tok.count(text)==row["reader_tokens"]
        assert 0<row["reader_tokens"]<=(6000 if arm=="pairs6000" else 3200)
        identity = lm.sha([manifest,case["question_id"],case["question"],case["question_date"],text])
        jobs.setdefault(identity,dict(text=text,arms=[]))["arms"].append(arm)
    return jobs


def evaluate(case,manifest,identity,text,tok):
    path = OUT/f"qa-{identity}.json"
    result = lp.read(path) if path.exists() else dict(identity=identity,requests=[])
    assert result["identity"]==identity
    if "prediction" not in result:
        diag = {"memory_state_artifact":None}
        start = perf_counter()
        result["prediction"] = lm.direct_answer(None,case["question"],diag,
            conversation_text=text,tokenizer=tok,answer_system=lm.ANSWER_SYSTEM,
            question_date=case["question_date"],**manifest["settings"])
        result["answer_seconds"] = perf_counter()-start
        result["requests"].extend(diag["provider_requests"])
        lp.save(path,result)
    if "judgment" not in result:
        for attempt in range(3):
            diag = {}
            try:
                result["judgment"] = lm.judge_answer(case,result["prediction"],diag)
            except ValueError:
                if attempt==2:
                    raise
            finally:
                result["requests"].extend(diag.get("provider_requests",[]))
                lp.save(path,result)
            if "judgment" in result:
                break
    return identity


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--evaluate",action="store_true",required=True,help="Paid DeepSeek A17 evaluation")
    parser.add_argument("--wait",action="store_true")
    args = parser.parse_args()
    cases,manifest = cohort()
    assert lp.read(OUT/"manifest.json")==manifest
    tok = a5.get_provider_tokenizer()
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,case in enumerate(cases):
            path = OUT/f"context-{i:02d}.json"
            if args.wait:
                deadline = perf_counter()+360
                while not path.exists() and perf_counter()<deadline:
                    sleep(2)
            jobs = requests_for(case,lp.read(path),manifest,tok)
            futures = [pool.submit(evaluate,case,manifest,key,j["text"],tok)
                       for key,j in sorted(jobs.items())]
            assert {f.result() for f in futures}==set(jobs)
            lp.save(OUT/f"done-{i:02d}.json",{a:key for key,j in jobs.items() for a in j["arms"]})
            print(i+1,len(jobs),flush=True)


if __name__=="__main__":
    main()
