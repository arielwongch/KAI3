"""Recover the actual memory lineage used for each disputed historical answer."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ExperimentRecording import get

OUT = ROOT / "instance/locomo_diagnostic"


def trace(mode, disputed):
    with (ROOT / f"data/result/locomo-results(Compaction_50%_{mode}).json").open(encoding="utf8") as f:
        report = json.load(f)
    memories = {m["ingestion"]["ingestion_id"]: m for m in
                report.get("previous_ingestions", []) + report["memories"]}
    result = {}
    for case in report["cases"]:
        sid = case["sample_id"]
        index = case["question_index"]
        if (sid, index) not in disputed:
            continue
        diag = case["diagnostics"]
        m = memories[diag["ingestion_id"]]
        assert m["sample_id"] == sid and m["memory_state_artifact"] == diag["memory_state_artifact"]
        sample = result.setdefault(sid, {"events": [], "questions": {}})
        context = diag["supplied_context"]
        assert context == sample.setdefault("reader", context)
        sample["questions"][index] = {k: case[k] for k in
                                      ("question", "answer", "category", "prediction", "evidence", "correct")}
        if sample["events"]:
            continue
        for event in m["memory"]["compaction_events"]:
            if event.get("committed") and event["status"] == "completed":
                src = get(report["recording"], event["source_artifact"], "compaction-source")
                entries = get(report["recording"], event["replacement_artifact"], "compaction-replacement")
                sample["events"].append(dict(source=src["rendered_text"],
                                             output="\n\n".join(e["text"] for e in entries)))
    assert sum(len(v["questions"]) for v in result.values()) == len(disputed)
    (OUT / f"trace_{mode}.json").write_text(json.dumps(result, ensure_ascii=False), encoding="utf8")


if __name__ == "__main__":
    with (OUT / "disagreements.csv").open(encoding="utf8") as f:
        keys = {(r["sample"], int(r["original_index"])) for r in csv.DictReader(f)}
    for mode in ("repeated", "one_shot"):
        trace(mode, keys)
