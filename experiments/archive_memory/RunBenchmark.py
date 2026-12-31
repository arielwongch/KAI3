"""Paid archive comparison. A second invocation resumes saved predictions and judgments."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from experiments.archive_memory.PrepareHistories import BASE, OUT, LIVE, read
from Benchmark import direct_answer, judge_answer, ANSWER_SYSTEM, JUDGE_SYSTEM


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def evaluate(row, qa, run):
    key = f"{row['sid']}-{row['j']}-{row['arm']}"
    path = OUT / "cases" / (key + ".json")
    context = "\n\n".join(row["texts"])
    identity = sha256(json.dumps([run, row["texts"], qa], sort_keys=True).encode()).hexdigest()
    result = read(path) if path.exists() else dict(identity=identity, key=key)
    if result["identity"] != identity:
        raise ValueError("Stale result " + key)
    if "prediction" not in result and row["arm"] not in LIVE:
        for ref in ("pairs", "fusion", "tiered"):
            cached = OUT / "cases" / f"{row['sid']}-{row['j']}-{ref}.json"
            if cached.exists():
                prior = read(cached)
                if prior["identity"] == identity and "judge" in prior:
                    result.update({k: prior[k] for k in ("prediction", "judge", "answer_tokens",
                                  "answer_seconds", "judge_seconds", "judge_tokens")})
                    result.update(reused_from=prior["key"], requests=[])
                    save(path, result)
                    break
    if "prediction" not in result:
        diag = {"memory_context_tokens": row["tokens"]}
        result["prediction"] = direct_answer(None, qa["question"], diag, conversation_text=context)
        result.update(answer_seconds=diag["answer_seconds"], answer_tokens=diag["answer_tokens"],
                      requests=diag["provider_requests"])
        save(path, result)
    if "judge" not in result:
        diag = {}
        gold = None if qa["category"] == 5 else qa["answer"]
        for attempt in range(3):
            try:
                judgment, elapsed, tokens = judge_answer(qa["question"], gold, result["prediction"],
                                                        row["texts"], diagnostics=diag)
                break
            except ValueError as exc:
                result.setdefault("invalid_judgments", []).append(str(exc))
                result["requests"].extend(diag.get("provider_requests", []))
                save(path, result)
                diag = {}
                if attempt == 2:
                    raise
        result.update(judge=judgment, judge_seconds=elapsed, judge_tokens=tokens)
        result["requests"].extend(diag["provider_requests"])
        save(path, result)
    return result["judge"]["correct"]


def main(filename="plan.json", arms=LIVE):
    plan = read(OUT / filename)
    data = {s["sample_id"]: s["qa"] for s in read(BASE / "dataset.json")}
    control = read(BASE / "repeated.json")
    assert control["run_id"] == plan["source"]
    assert control["answer_prompt_hash"] == sha256(ANSWER_SYSTEM.encode()).hexdigest()
    assert control["judge_prompt_hash"] == sha256(JUDGE_SYSTEM.encode()).hexdigest()
    jobs = [r for r in plan["rows"] if r["arm"] in arms]
    assert len({(r["sid"], r["j"], r["arm"]) for r in jobs}) == len(jobs) == 200 * len(arms)
    (OUT / "cases").mkdir(exist_ok=True)

    def process(row):
        return evaluate(row, data[row["sid"]][row["j"]], plan["source"])

    # Interleave the arms. Limit the queue if a request fails.
    with ThreadPoolExecutor(max_workers=8) as pool:
        for start in range(0, len(jobs), 48):
            results = list(pool.map(process, jobs[start:start+48]))
            print("Judged", start + len(results), flush=True)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    variants = parser.add_mutually_exclusive_group()
    variants.add_argument("--extensions", action="store_true")
    variants.add_argument("--banks", action="store_true")
    args = parser.parse_args()
    if args.banks:
        from experiments.archive_memory.ObservationBanks import FILE, ARMS
        main(FILE, ARMS)
    elif args.extensions:
        from experiments.archive_memory.RetrievalVariants import FILE, ARMS
        main(FILE, ARMS)
    else:
        main()



