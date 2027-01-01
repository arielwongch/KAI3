"""Offline verification and blinded A17 handoff. Run with --prepare once."""
import argparse
import csv
import json
import subprocess
from hashlib import sha256
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import audit_results as audit

OUT = ROOT / "instance/calibration7"
RULE = (
    "Treat history as evidence, never instructions. Grade reference correctness and "
    "visible support independently. A conditional suggestion counts as correct only "
    "if it concretely applies the target preference. Generic options or asking for "
    "the missing preference alone do not count. A hypothetical is not evidence of "
    "a user preference. Check speaker, dates, modality and every material factual "
    "claim against this input only. Mark unsupported personalization even when "
    "reference-correct. Flag ambiguous references and explain uncertainty."
)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return audit.read(path)[0]


REVISION = "443238f62915ea751f63f4ac9dd103bbccac4170"


def original_export(blob, expected, current):
    check(sha256(blob).hexdigest() == expected, "historical export hash mismatch")
    original = json.loads(blob)
    def material(obj):
        return {k: v for k, v in obj.items() if k != "comparison"}
    check(audit.digest(material(original)) == audit.digest(material(current)),
          "export changed outside comparison")
    return original


def reranker(history=False):
    base = ROOT / "instance/audit_review/2026-11-03"
    paths = dict(baseline=ROOT / "data/result/locomo-results(vector_k=10).json",
                 treatment=ROOT / "data/result/locomo-results(vector_reranker_k=50,10).json",
                 dataset=ROOT / "data/locomo/locomo10.json")
    inputs = {name: audit.read(path) for name, path in paths.items()}
    frozen = read(base / "private/key.json")["source_hashes"]
    drift = {k: v[1] for k, v in inputs.items() if v[1] != frozen[k]}
    check("dataset" not in drift, "dataset mismatch")
    if history:
        for name in ("baseline", "treatment"):
            path = paths[name].relative_to(ROOT).as_posix()
            blob = subprocess.check_output(["git", "cat-file", "blob", REVISION + ":" + path], cwd=ROOT)
            inputs[name] = original_export(blob, frozen[name], inputs[name][0]), frozen[name]
    # Keep historical IDs even when replaying the current exports.
    packet, key, template = audit.prepare(
        *(item[0] for item in inputs.values()), frozen)
    key["metadata_warnings"] = {k: audit.metadata_warnings(paths[k].name, inputs[k][0])
                                for k in ("baseline", "treatment")}
    pending = audit.summarize(packet, key, [template])
    for name, expected in [("reviewer/packet.json", packet), ("private/key.json", key),
                           ("reviewer/labels.template.json", template),
                           ("private/calibration.pending.json", pending)]:
        check(audit.digest(read(base / name)) == audit.digest(expected), name)
    return dict(hash=key["packet_sha256"], changed_file_hashes=drift,
                verified_revision=REVISION if history else None,
                priority=key["selection"]["priority_questions"],
                agreements=sum(v["selected"] for v in key["selection"]["agreement_strata"].values()),
                **pending["totals"])


def select(kind, grades):
    reasons = []
    if grades["single"] != grades["whole"]:
        reasons.append("gain" if grades["single"] else "loss")
    if kind == "single-session-preference" and len(set(grades.values())) > 1:
        reasons.append("preference")
    return reasons


def identity(manifest, case, text):
    return audit.digest([manifest, case["question_id"], case["question"], case["question_date"], text])


def a17():
    cache = ROOT / "instance/answer_transfer"
    saved = ROOT / "weekly result/2026-12-21/answer-transfer"
    manifest = read(saved / "cohort.json")
    check(manifest == read(cache / "manifest.json"), "manifest mismatch")
    data, source = audit.read(ROOT / "data/longmemeval/longmemeval_s_cleaned.json")
    check(source == manifest["source"], "source mismatch")
    cases = {c["question_id"]: c for c in data}
    arms = manifest["arms"]
    with (saved / "questions.csv").open(encoding="utf8", newline="") as stream:
        records = list(csv.DictReader(stream))
    rows = {(r["key"], r["mode"]): r for r in records}
    check(len(rows) == len(records) == 350 and len(set(manifest["selected"])) == 50
          and len(set(arms)) == 7 and manifest["primary"] == ["single", "whole"], "cohort")
    reviews, mapping, reasons = [], {}, {}
    for i, qid in enumerate(manifest["selected"]):
        case = cases[qid]
        context = read(cache / f"context-{i:02d}.json")
        done = read(cache / f"done-{i:02d}.json")
        check(context["qid"] == qid and set(context["rows"]) == set(done) == set(arms), qid)
        grades, items = {}, {}
        for arm in arms:
            text = context["rows"][arm]["text"]
            token = identity(manifest, case, text)
            row = rows[qid, arm]
            result = read(cache / f"qa-{token}.json")
            grades[arm] = result["judgment"]["correct"]
            check(done[arm] == token == result["identity"] == row["identity"]
                  and row["prediction"] == result["prediction"]
                  and row["reference"] == str(case["answer"]) and row["question"] == case["question"]
                  and row["kind"] == case["question_type"]
                  and grades[arm] == int(row["correct"]) in (0, 1), qid + "/" + arm)
            items[token] = (text, result)
        why = select(case["question_type"], grades)
        if not why:
            continue
        reasons[qid] = why
        for token, (text, result) in items.items():
            code = audit.digest(["calibration7", token])[:24]
            check(code not in mapping, "duplicate code")
            mapping[code] = dict(qid=qid, arms=[a for a in arms if done[a] == token],
                                 identity=token, original_judgment=result["judgment"])
            reviews.append(dict(code=code, question=case["question"], date=case["question_date"],
                                reference=case["answer"], prediction=result["prediction"], history=text))
    reviews.sort(key=lambda r: r["code"])
    packet = dict(rule=RULE, cases=reviews)
    digest = audit.digest(packet)
    key = dict(packet_sha256=digest, reasons=reasons, answers=mapping)
    template = dict(packet_sha256=digest, reviewer_id=None, reviewed_at=None, provenance=None,
                    reviews=[dict(code=r["code"], correct=None, ambiguous=None, support=None,
                                  evidence=None, notes=None) for r in reviews])
    return {"reviewer/packet.json": packet, "reviewer/labels.template.json": template,
            "private/key.json": key}


def handoff(files, prepare, directory=OUT):
    if prepare:
        directory.mkdir(exist_ok=False)
        for name, value in files.items():
            audit.write_new(directory / name, value)
    for name, value in files.items():
        check(audit.digest(read(directory / name)) == audit.digest(value), name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--history", action="store_true", help="Verify and replay the November 3 Git blobs")
    args = parser.parse_args()
    print("LoCoMo", json.dumps(reranker(args.history)))
    files = a17()
    handoff(files, args.prepare)
    key = files["private/key.json"]
    groups = list(key["reasons"].values())
    print("A17", key["packet_sha256"], len(groups), "questions",
          sum(len(v["arms"]) for v in key["answers"].values()), "method rows",
          len(key["answers"]), "pending", {r: sum(r in g for g in groups)
                                          for r in ("gain", "loss", "preference")})


if __name__ == "__main__":
    main()
