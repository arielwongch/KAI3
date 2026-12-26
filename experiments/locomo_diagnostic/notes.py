"""Inspect dated-note adherence and citation survival without using QA to select notes."""
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from ExperimentRecording import get
from Compaction import get_provider_tokenizer

OUT = ROOT / "instance/locomo_diagnostic"
IDS = re.compile(r"\bD\d+:\d+\b")


def audit():
    report = json.loads((OUT / "dated.json").read_text(encoding="utf8"))
    assert report["status"] == "completed"
    tokenizer = get_provider_tokenizer()
    total = retained = invalid = parsed = note_tokens = goal = size = 0
    for memory in report["memories"]:
        events = memory["memory"]["compaction_events"]
        first = set()
        for i, event in enumerate(events):
            entries = get(report["recording"], event["replacement_artifact"], "compaction-replacement")
            text = entries[0]["text"]
            parts = re.split(r"CURRENT\s+STATE", text, maxsplit=1, flags=re.I)
            cited = set(IDS.findall(parts[0])) if len(parts) == 2 else set()
            if len(parts) == 2:
                parsed += 1
                note_tokens += tokenizer.count(parts[0].rstrip("#* \n"))
                goal += event["attempts"][-1]["requested_tokens"]
                size += event["after_tokens"]
            invalid += len(cited - set(event["source_ids"]))
            if i == 0:
                first = cited
        sid = memory["sample_id"]
        reader = next(c["diagnostics"]["supplied_context"] for c in report["cases"] if c["sample_id"] == sid)
        surviving = first & set(IDS.findall(reader))
        print(sid, len(surviving), "/", len(first))
        retained += len(surviving)
        total += len(first)
    print("Sections parsed", parsed, "of", sum(len(m["memory"]["compaction_events"]) for m in report["memories"]))
    print("Notes as % of requested / actual", round(100*note_tokens/goal, 1), round(100*note_tokens/size, 1))
    print("First IDs in final context", retained, "of", total, "out-of-source ID occurrences by event", invalid)


if __name__ == "__main__":
    audit()
