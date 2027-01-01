"""Replay frozen synthetic histories against the unchanged B7 and B8 writers."""
from hashlib import sha256
import json
from pathlib import Path

from experiments.fact_memory import EffectiveDates as b8

DEST = b8.DEST.parents[1] / "2027-01-01/dates"
INPUTS = {
    "histories.json": "7f295daf647385c5372c14ab542fc2d6fbfc9cd3ce4548e90cba122b7046d897",
    "protocol.md": "a3f3d24ce7fe7dd4e03873750a930c623f3058fd698068f36707a06297e4347c",
}


def histories():
    for name, digest in INPUTS.items():
        data = (DEST / name).read_bytes().replace(b"\r\n", b"\n")
        if sha256(data).hexdigest() != digest:
            raise RuntimeError(f"Changed predeclared input {name}")
    for name, digest in json.loads((b8.DEST / "freeze.json").read_bytes()).items():
        if name.endswith(".py"):
            data = Path(b8.__file__).with_name(name).read_bytes()
            if sha256(data.replace(b"\r\n", b"\n")).hexdigest() != digest:
                raise RuntimeError(f"Changed B8 source {name}")
    for name, turns in json.loads((DEST / "histories.json").read_bytes()).items():
        fields = tuple(dict.fromkeys(row[1] for row in turns if row[1]))
        yield name, fields, [row if row[1] else row[:1] for row in turns]


def conditions():
    for name, fields, rows in histories():
        yield name, fields, rows
        # Secondary stress test only. Both arms receive the same day-five request.
        busy = rows.copy()
        value = "Flint" if name == "harbor" else "Silver"
        busy[4] = [f"My {fields[1]} should read {value}.", fields[1], value, 5]
        yield name + "_busy", fields, busy


def evaluate():
    results = {}
    for name, fields, rows in conditions():
        runs = results[name] = {}
        for service in ("auto", "fifo", "imperfect"):
            pair = runs[service] = {"reads": len(fields) * len(rows)}
            hits = []
            for arm, writer in (("guard", b8.preserve_amendment), ("repair", b8.corrected)):
                stats, current, past = b8.measure(
                    fields, rows, writer, "auto" if service == "auto" else "fifo",
                    service == "imperfect")
                stats["requests"] = [
                    day for day, (text, *_) in enumerate(rows, 1)
                    if writer(b8.Turn(day, "user", text), fields).flag
                ]
                pair[arm] = stats
                hits.append((current, past))
            for metric, control, candidate in zip(("current", "historical"), *hits):
                pair[metric + "_gains"] = sorted(candidate - control)
                pair[metric + "_losses"] = sorted(control - candidate)
    return results


if __name__ == "__main__":
    (DEST / "results.json").write_text(json.dumps(evaluate(), indent=2) + "\n")
