"""Offline comparison of two paired caps and verified LongMemEval controls."""
from collections import Counter
import csv
from math import comb
from statistics import mean, median
from experiments.archive_memory.LongMemEvalPairs import ROOT, OLD, OUT, CAPS, read, cohort, validate, lm

DEST = ROOT / "weekly result/2026-12-21/longmemeval"


def export(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def controls(ref):
    scores, costs = {}, {}
    for path in sorted(OLD.glob("*-????-????????????.json")):
        d = read(path)
        m = d["manifest"]
        for field in ("dataset_sha256","selected_ids","reader_settings","answer_prompt_sha256",
                      "reader_model","judge_version","judge_model","judge_settings","renderer"):
            assert m[field] == ref["manifest"][field], (field,path)
        assert d["status"] == "completed"
        assert [(c["question_id"],c["history_sha256"]) for c in d["cases"]] == [
            (c["question_id"],c["history_sha256"]) for c in ref["cases"]]
        opt = m["options"]
        name = opt["modules"][0]
        if name == "compaction":
            name += "_" + str(opt["retain_percent"])
        if name == "sliding_window":
            name += "_" + str(opt["max_stored_entries"])
        assert name not in scores and d["tokenizer"] == ref["tokenizer"]
        scores[name] = [c["judgment"]["correct"] for c in d["cases"]]
        usage = d["summary"]["provider_usage"]
        costs[name] = dict(mean_context=round(mean(c["diagnostics"]["memory_context_tokens"]
                                                   for c in d["cases"]),1),
                           answer_tokens=usage["answer"]["tokens"], write_tokens=usage["memory"]["tokens"],
                           mean_answer_s=round(mean(c["diagnostics"]["answer_seconds"] for c in d["cases"]),3))
    assert len(scores) == 9
    return scores,costs


def marked_ids(sample):
    return {f"session:{i}:{sid}:message:{j}"
            for i,(sid,turns) in enumerate(zip(sample["haystack_session_ids"], sample["haystack_sessions"]))
            for j,t in enumerate(turns) if t.get("has_answer") is True}


def paired(a,b):
    diff = Counter(x-y for x,y in zip(a,b))
    n = diff[1]+diff[-1]
    p = min(1., 2*sum(comb(n,i) for i in range(min(diff[1],diff[-1])+1))/2**n)
    return dict(wins=diff[1],losses=diff[-1],ties=diff[0],exact_two_sided_p=float(f"{p:.8g}"))


def analyze():
    DEST.mkdir(exist_ok=True)
    samples,ref = cohort()
    scores,costs = controls(ref)
    ids = list(range(len(samples)))
    groups = {"all":ids, "answerable":[i for i in ids if not ref["cases"][i]["is_abstention"]],
              "abstention":[i for i in ids if ref["cases"][i]["is_abstention"]]}
    for kind in lm.TYPES:
        groups[kind] = [i for i in ids if samples[i]["question_type"]==kind]
    rows, resources, by_cap = [], [], {}
    for cap in CAPS:
        name = f"pairs_{cap}"
        batch = []
        for i,sample in enumerate(samples):
            history = read(OUT / f"history-{i:02d}.json")
            assert history["history"] == ref["cases"][i]["history_sha256"]
            row = next(item for item in history["rows"] if item["cap"] == cap)
            records = validate(sample,row)
            qid = sample["question_id"]
            result = read(OUT / f"qa-{i:02d}-{cap}.json")
            assert qid == history["qid"] == result["qid"]
            assert result["identity"] == lm.sha([ref["manifest"]["answer_prompt_sha256"],
                                                 lm.JUDGE_VERSION,sample,row["text"]])
            requests = result["requests"]
            assert any(x["phase"] == "answer" and x["status"] == "completed" for x in requests)
            assert any(x["phase"] == "judge" and x["status"] == "completed" for x in requests)
            marked = marked_ids(sample)
            found = marked.intersection(row["ids"])
            entry = dict(question_id=qid, question_type=sample["question_type"], cap=cap,
                         abstention=i in groups["abstention"], correct=result["judgment"]["correct"],
                         context_tokens=row["tokens"], messages=len(records),
                         marked=len(marked), present=len(found), missed=" ".join(sorted(marked-found)),
                         session_recall=lm.evidence_coverage(sample,records)["intact_session_recall"],
                         answer_tokens=sum(x["tokens"] for x in requests if x["phase"]=="answer"),
                         answer_s=round(result["answer_seconds"],4),
                         lookup_ms=round(1000*(history["rank_seconds"]+row["pack_seconds"]),2),
                         question=sample["question"], reference=sample["answer"], answer=result["prediction"])
            batch.append(entry)
        rows.extend(batch)
        by_cap[cap]=batch
        scores[name]=[r["correct"] for r in batch]
        costs[name]=dict(mean_context=round(mean(r["context_tokens"] for r in batch),1),
                         answer_tokens=sum(r["answer_tokens"] for r in batch),write_tokens=0,
                         mean_answer_s=round(mean(r["answer_s"] for r in batch),3))
        for group, indexes in groups.items():
            eligible = [batch[i] for i in indexes if not batch[i]["abstention"] and batch[i]["marked"]]
            if not eligible:
                continue
            complete = [r for r in eligible if r["present"]==r["marked"]]
            resources.append(dict(method=name, group=group, n=len(eligible), all_marked=len(complete),
                all_sessions=sum(r["session_recall"]==1 for r in eligible),
                correct=sum(r["correct"] for r in eligible),
                correct_with_all=sum(r["correct"] for r in complete),
                no_marked=sum(r["present"]==0 for r in eligible)))
    summary, changes = [], []
    for name, values in scores.items():
        assert len(values)==50 and all(v in (0,1) for v in values)
        totals = {g:sum(values[i] for i in ii) for g,ii in groups.items()}
        summary.append(dict(method=name,**totals,accuracy=round(100*mean(values),1),
                            macro_accuracy=round(100*mean(totals[g]/len(groups[g]) for g in lm.TYPES),1),
                            **costs[name]))
        if name.startswith("pairs_"):
            for other,b in scores.items():
                if name!=other:
                    changes.append(dict(method=name,reference=other,**paired(values,b)))
    export("leaderboard.csv", sorted(summary,key=lambda r:-r["accuracy"]))
    export("paired.csv", changes)
    export("evidence.csv",resources)
    export("questions.csv",rows)
    export("groups.csv",[dict(group=g,n=len(ii)) for g,ii in groups.items()])
    print("Index seconds, vector bytes and raw bytes per history")
    histories=[read(OUT/f"history-{i:02d}.json") for i in ids]
    print({k:round(mean(r[k] for r in histories),2) for k in ("index_seconds","vector_bytes","text_bytes")})
    efficiency = []
    for cap,batch in by_cap.items():
        efficiency.append(dict(cap=cap, mean_index_seconds=round(mean(r["index_seconds"] for r in histories),3),
            mean_vector_bytes=round(mean(r["vector_bytes"] for r in histories),2),
            mean_text_bytes=round(mean(r["text_bytes"] for r in histories),2),
            mean_messages=round(mean(r["messages"] for r in batch),2),
            mean_lookup_ms=round(mean(r["lookup_ms"] for r in batch),2),
            median_answer_seconds=round(median(r["answer_s"] for r in batch),3)))
        print(cap,"lookup ms",round(mean(r["lookup_ms"] for r in batch),2),
              "median answer seconds",median(r["answer_s"] for r in batch))
    export("efficiency.csv", efficiency)
    print("Question outcomes", Counter((a["correct"],b["correct"]) for a,b in zip(*by_cap.values())))


if __name__ == "__main__":
    analyze()

