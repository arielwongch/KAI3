"""Offline LoCoMo export inventory and case-linked compaction footprint."""
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "weekly result/2026-12-29/compaction7"


def header(path):
    """Read report fields preceding the bulky recording in compact JSON exports."""
    buf = bytearray()
    marker = b', "recording": {'
    with path.open("rb") as stream:
        while chunk := stream.read(1024**2):
            start = max(0, len(buf) - len(marker))
            buf.extend(chunk)
            pos = buf.find(marker, start)
            if pos >= 0:
                return json.loads(buf[:pos] + b"}")
            if len(buf) > 32 * 1024**2:
                raise ValueError(f"Unsupported large report layout in {path}")
    return json.loads(buf)


def inventory(root):
    report = (root / "reports/saved-run-audit-2026-11-18.md").read_text(encoding="utf8")
    pattern = r"\| `(locomo-results.*?\.json)` \| (\d+) / (\d+) "
    for name, score, judged in re.findall(pattern, report):
        row = dict(file=name, expected=f"{score}/{judged}", status="unavailable")
        path = root / "data/result" / name
        try:
            data = header(path)
            cases = data["cases"]
            valid = [c["correct"] for c in cases if c.get("correct") in (0, 1)]
            actual = f"{sum(valid)}/{len(valid)}"
            row.update(actual=actual, cases=len(cases), run=data["run_id"],
                       dataset=data["dataset_hash"], condition=data["condition"],
                       status="match" if actual == row["expected"] and len(cases) == 100 else "check")
        except (OSError, KeyError, ValueError) as error:
            row["reason"] = type(error).__name__
        yield row


def builds(data):
    linked = defaultdict(list)
    for case in data["cases"]:
        linked[case["diagnostics"]["ingestion_id"]].append(case)
    found = set()
    for memory in data.get("previous_ingestions", []) + data["memories"]:
        ingestion = memory["ingestion"]
        uid = ingestion["ingestion_id"]
        if uid in found:
            raise ValueError("Duplicate ingestion")
        found.add(uid)
        cases = linked.get(uid, [])
        sid = memory["sample_id"]
        if any(c["sample_id"] != sid for c in cases):
            raise ValueError("Cross-conversation ingestion")
        contexts = {c["diagnostics"]["supplied_context"] for c in cases}
        if len(contexts) > 1:
            raise ValueError("Variable reader context")
        events = ingestion["compaction_events"]
        committed = [e for e in events if e["committed"]]
        requests = ingestion.get("provider_requests", [])
        context = contexts.pop().encode() if contexts else None
        terminal = [e["attempts"][-1] for e in events if not e["committed"] and e["attempts"]]
        yield dict(run=data["run_id"], sample=sid, ingestion=uid,
                   action=ingestion.get("construction_action"),
                   source=memory.get("compaction_source_sha256"), complete=memory["formation_complete"],
                   cases=len(cases), text_bytes=ingestion.get("final_storage", {}).get("stored_text_bytes"),
                   reader_bytes=len(context) if context is not None else None,
                   reader_sha256=hashlib.sha256(context).hexdigest() if context is not None else None,
                   last_failure="|".join(a.get("validation_error") or a["status"] for a in terminal),
                   build_error=(memory.get("error") or "").split(".")[0][:65],
                   committed=len(committed), failed=len(events)-len(committed),
                   attempts=sum(len(e["attempts"]) for e in events),
                   failures="|".join(sorted({a["status"] for e in events if not e["committed"]
                                             for a in e["attempts"]})),
                   policies="|".join(sorted({e.get("retry_policy") or "unknown" for e in events})),
                   tokenizers="|".join(sorted({e["tokenizer"]["id"] for e in events})),
                   before=sum(e["before_tokens"] for e in committed),
                   after=sum(e["after_tokens"] for e in committed),
                   recorded_tokens=ingestion.get("memory_tokens"), requests=len(requests),
                   missing_requests=int("provider_requests" not in ingestion),
                   unknown_usage=sum(r.get("usage_complete") is not True for r in requests))
    if linked.keys() - found:
        raise ValueError("Missing reader ingestion")


def summarize(label, data, rows):
    used = [r for r in rows if r["cases"]]
    histories = {}
    for row in used:
        identity = row["source"], row["reader_sha256"], row["text_bytes"]
        if not row["complete"] or histories.setdefault(row["sample"], identity) != identity:
            raise ValueError("Incomplete or inconsistent reader history")
    tokenizers = {t for r in used for t in r["tokenizers"].split("|") if t}
    before = sum(r["before"] for r in used)
    return dict(label=label, run=data["run_id"], dataset=data["dataset_hash"],
                states=json.dumps(Counter(c["case_state"] for c in data["cases"]), sort_keys=True),
                builds=len(rows), used=len(used), histories=len(histories),
                incomplete=sum(not r["complete"] for r in rows),
                text_bytes=sum(v[2] for v in histories.values()),
                reader_bytes=sum({r["sample"]: r["reader_bytes"] for r in used}.values()),
                rewrite_pct=round(100 * sum(r["after"] for r in used) /
                                  before, 2) if before and len(tokenizers) == 1 else None,
                missing_token_totals=sum(r["recorded_tokens"] is None for r in rows),
                **{key: sum(r[key] for r in rows if r[key] is not None) for key in
                   ("committed", "failed", "attempts", "recorded_tokens", "requests", "unknown_usage",
                    "missing_requests")})


def reader_baseline(data):
    contexts = {}
    for case in data["cases"]:
        sample = case["sample_id"]
        context = case["diagnostics"]["supplied_context"].encode()
        if contexts.setdefault(sample, context) != context:
            raise ValueError("Variable full reader context")
    return {sample: len(context) for sample, context in contexts.items()}


def case_keys(data):
    return Counter((c["sample_id"], c["question_index"], c["question"]) for c in data["cases"])


def save(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf8") as stream:
        writer = csv.DictWriter(stream, fieldnames=dict.fromkeys(k for row in rows for k in row))
        writer.writeheader()
        writer.writerows(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    exports = list(inventory(ROOT))
    save("exports.csv", exports)
    sources = [(r["file"], ROOT / "instance/benchmark_runs" / (r["run"] + ".json"), r["dataset"])
               for r in exports if r.get("condition") == "compaction"]
    sources += [(name, ROOT / "instance/locomo_diagnostic" / (name + ".json"), None)
                for name in ("one_shot", "repeated", "dated")]
    details, totals = [], []
    baseline = ROOT / "instance/locomo_diagnostic/full_context.json"
    full = header(baseline) if baseline.exists() else None
    sizes = reader_baseline(full) if full else {}
    for label, path, dataset in sources:
        if not path.exists():
            totals.append(dict(label=label, states="unavailable"))
            continue
        data = json.loads(path.read_bytes()) if path.parent.name == "benchmark_runs" else header(path)
        if dataset and (data["run_id"] != path.stem or data["dataset_hash"] != dataset):
            raise ValueError("Snapshot identity mismatch")
        rows = list(builds(data))
        details.extend(rows)
        total = summarize(label, data, rows)
        if full and dataset is None:
            if data["dataset_hash"] != full["dataset_hash"] or case_keys(data) != case_keys(full):
                raise ValueError("Unpaired full-context comparison")
            total.update(full_run=full["run_id"], full_bytes=sum(sizes.values()),
                         reader_pct=round(100 * total["reader_bytes"] / sum(sizes.values()), 2))
        totals.append(total)
        del data
    save("builds.csv", details)
    save("runs.csv", totals)


if __name__ == "__main__":
    main()
