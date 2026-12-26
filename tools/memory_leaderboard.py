"""Offline inventory of completed KAI3 memory experiments. Run from any directory."""
import csv
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "instance/locomo_diagnostic"
ARC = ROOT / "instance/archive_memory"
PROMPTS = ROOT / "experiments/compaction_prompts/results"
DEST = ROOT / "weekly result/2026-12-21/leaderboard"


def read(path):
    with path.open(encoding="utf8") as stream:
        return json.load(stream)


def avg(seq):
    numbers = list(seq)
    if numbers and all(isinstance(x, (int, float)) for x in numbers):
        return round(mean(numbers), 3)


def write(filename, rows):
    with (DEST / filename).open("w", newline="", encoding="utf8") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def result(group, name, values, source, **metrics):
    assert all(x in (0, 1, None) for x in values) and values, name
    judged = [x for x in values if x is not None]
    data = dict(cohort=group, method=name, correct=sum(judged), n=len(values), judged=len(judged),
                accuracy_pct=round(100*mean(judged), 2), success_pct=round(100*sum(judged)/len(values), 2), answerable_pct=None,
                reader_tokens=None, answer_api_tokens=None, answer_seconds=None,
                text_bytes_per_history=None, vector_bytes_per_history=None,
                extra_matrix_bytes_per_history=None, build_api_tokens=None,
                reused=0, notes="", source=str(source.relative_to(ROOT)))
    assert not metrics.keys() - data.keys()
    data.update(metrics)
    return data


def locomo(path, group, name, keys):
    d = read(path)
    cases = d["cases"]
    assert d["status"] == "completed"
    found = {(c["sample_id"], c["question_index"], c["question"], c["category"]) for c in cases}
    assert len(found) == len(cases) and found == keys, name
    ds = [c["diagnostics"] for c in cases]
    memories = {m["sample_id"]: m["ingestion"] for m in
                d.get("previous_ingestions", []) + d["memories"]}
    assert len(memories) == 10
    size = avg(m.get("final_storage", {}).get("stored_text_bytes") for m in memories.values())
    notes = []
    if name == "full_context":
        notes.append("Unbounded reference. No stored module state.")
    if any(c["correct"] is None for c in cases):
        notes.append("Incomplete judgments. Check judged count.")
    if d.get("resume_count"):
        notes.append("Resumed. Latest snapshots only.")
    if not d.get("judge_prompt_hash") or not d.get("answer_prompt_hash"):
        notes.append("Incomplete prompt provenance.")
    build = [m.get("memory_tokens") for m in memories.values()]
    total = sum(build) if avg(build) is not None and not d.get("resume_count") else None
    return result(group, name, [c["correct"] for c in cases], path,
                  answerable_pct=avg(100*c["correct"] for c in cases if c["category"] != 5 and c["correct"] is not None),
                  reader_tokens=avg(x.get("memory_context_tokens") for x in ds),
                  answer_api_tokens=avg(x.get("answer_tokens") for x in ds),
                  answer_seconds=avg(x.get("answer_seconds") for x in ds),
                  text_bytes_per_history=size, build_api_tokens=total, notes=" ".join(notes))


def longmem(path, expected):
    d = read(path)
    m, cases = d["manifest"], d["cases"]
    signature = (m["dataset_sha256"], sorted((c["question_id"], c["history_sha256"]) for c in cases))
    assert expected.setdefault("key", signature) == signature
    assert d["status"] == "completed" and len(cases) == 50
    opt = m["options"]
    label = opt["modules"][0]
    if label == "compaction":
        label += f" {opt['compaction_mode']} {opt['retain_percent']}%"
    if label == "sliding_window":
        label += f" {opt['max_stored_entries']}"
    usage = d["summary"]["provider_usage"]
    answer = usage["answer"]["tokens"]
    return result("LongMemEval S", label, [c["judgment"]["correct"] for c in cases], path,
                  reader_tokens=avg(c["diagnostics"].get("memory_context_tokens") for c in cases),
                  answer_api_tokens=answer/len(cases) if answer is not None else None,
                  answer_seconds=avg(c["diagnostics"].get("answer_seconds") for c in cases),
                  text_bytes_per_history=avg(c["builds"][-1]["final_storage"]["stored_text_bytes"]
                                             for c in cases),
                  build_api_tokens=usage["memory"]["tokens"],
                  notes="Unbounded reference. No stored module state." if label == "full_context" else "")


def archive(qa, repeated):
    plan = read(ARC / "plan.json")
    ext = read(ARC / "extensions.json")
    banks = read(ARC / "banks.json")
    assert plan["source"] == banks["source"] == ext["source"]
    assert plan["source"] == read(BASE / "repeated.json")["run_id"]
    rows = defaultdict(list)
    for batch in (plan, ext, banks):
        for r in batch["rows"]:
            rows[r["arm"]].append(r)
    blocks = [read(p) for p in (ARC / "observations").glob("conv-*.json")]
    assert len(blocks) == banks["blocks"] and all(b["valid"] for b in blocks)
    joint = sum(a["tokens"] for b in blocks for a in b["attempts"])
    baselines = {r["sid"]: r["texts"][0] for r in rows["tiered"]}
    checks = []
    for name, batch in rows.items():
        assert {(r["sid"], r["j"]) for r in batch} == qa.keys() and len(batch) == len(qa)
        bank = name in ("profiles", "episodes", "mixed")
        if not bank:
            annotated = []
            for r in batch:
                q = qa[r["sid"], r["j"]]
                gold = set(" ".join(q["evidence"]).split())
                if gold and q["category"] != 5:
                    annotated.append(gold <= set(r["ids"]))
            assert len(annotated) == 156
            checks.append(dict(method=name, all_ids_found=sum(annotated), n=len(annotated),
                               coverage_pct=round(100*mean(annotated), 2)))
        if name in ("dense", "bm25"):
            continue
        results = []
        for r in batch:
            q = qa[r["sid"], r["j"]]
            key = f"{r['sid']}-{r['j']}-{name}"
            case = read(ARC / "cases" / (key+".json"))
            identity = sha256(json.dumps([plan["source"], r["texts"], q], sort_keys=True).encode()).hexdigest()
            assert case["identity"] == identity and r["tokens"] <= r["budget"], key
            results.append((case, q["category"]))
        stats = [s for s in plan["stats"] if s["width"] == (2 if name in ("pairs","graph","mmr") else 1)]
        text = avg(s["text_bytes"] for s in stats)
        vector = avg(s["vector_bytes"] for s in stats)
        extra, build, note = 0, 0, "Local indexing. Lexical index excluded."
        if name in ("mmr", "graph"):
            extra = avg(s["cosine_bytes"] + (s["graph_bytes"] if name == "graph" else 0)
                        for s in ext["stats"])
        if name == "tiered":
            text += avg(len(t.encode()) for t in baselines.values())
            build, note = repeated["build_api_tokens"], "Includes reused repeated summary cost."
        if bank:
            text = avg(sum(len(t.encode()) for t in r["texts"]) for r in batch)
            vector, build, note = 0, joint, "Shared extraction across three arms. Packed notes only."
        yield result("LoCoMo diagnostic", name, [c["judge"]["correct"] for c,_ in results],
                     ARC / "cases", answerable_pct=avg(100*c["judge"]["correct"] for c,k in results if k != 5),
                     reader_tokens=avg(r["tokens"] for r in batch),
                     answer_api_tokens=avg(c["answer_tokens"] for c,_ in results),
                     answer_seconds=avg(c["answer_seconds"] for c,_ in results),
                     text_bytes_per_history=round(text, 1), vector_bytes_per_history=vector,
                     extra_matrix_bytes_per_history=extra, build_api_tokens=build,
                     reused=sum("reused_from" in c for c,_ in results), notes=note)
    write("retrieval.csv", checks)


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    data = read(BASE / "dataset.json")
    qa = {(s["sample_id"], j):q for s in data for j,q in enumerate(s["qa"])}
    keys = {(s,j,q["question"],q["category"]) for (s,j),q in qa.items()}
    scores = [locomo(BASE / (a+".json"), "LoCoMo diagnostic", a, keys)
              for a in ("full_context","repeated","one_shot","dated")]
    scores.extend(archive(qa, scores[1]))
    print("Diagnostic complete", flush=True)
    expected = {}
    for path in sorted((ROOT / "instance/longmemeval").glob("*-????-????????????.json")):
        scores.append(longmem(path, expected))
    old = {(s["sample_id"],j,q["question"],q["category"])
           for s in read(ROOT / "data/locomo/locomo10.json") for j,q in enumerate(s["qa"][:10])}
    for path in sorted((ROOT / "data/result").glob("locomo-results(*).json")):
        name = path.stem.split("(", 1)[1][:-1]
        print(name, flush=True)
        scores.append(locomo(path, "LoCoMo historical", name, old))
    scores.sort(key=lambda r: (r["cohort"], -r["success_pct"], r["method"]))
    write("leaderboard.csv", scores)


if __name__ == "__main__":
    main()
