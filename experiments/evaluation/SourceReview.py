"""Create a method-blind source audit from the locked D6 answers."""
import argparse
import csv
import json
from collections import Counter

from experiments.evaluation import AnswerReview as d

DEST = d.DEST.parent / "d7a"
CACHE = d.ROOT / "instance/d7a"
LABELS = {"supported", "contradicted", "unverified", "abstained"}


def render(conversation):
    for session, turns in conversation.items():
        if not session.startswith("session_") or not isinstance(turns, list):
            continue
        for t in turns:
            date = conversation[session + "_date_time"]
            text = f"[{session} | {date} | {t['dia_id']}] {t['speaker']}: {t['text']}"
            if t.get("blip_caption"):
                text += "\nImage caption: " + str(t["blip_caption"])
            yield t["dia_id"], text


def bind(old, question, entries, response):
    ids = response["ids"]
    text = "\n\n".join(entries[i] for i in ids)
    if len(set(ids)) != len(ids) or d.tag([old, question, text]) != response["input_hash"]:
        raise ValueError("Context differs from saved reader input")
    code = d.tag(["D7a", question, response["answer"], text])[:16]
    return code, dict(question=question, answer=response["answer"], context=text)


def build():
    blind, evidence, mapping = d.packet()
    d.freeze("freeze.json", dict(protocol=d.tag((d.DEST/"protocol.md").read_text(encoding="utf8")),
                                 inputs=d.tag([blind, evidence, mapping])), False)
    grades = d.ratings("grades.csv", {r["code"] for r in mapping}, d.GRADES)
    d.freeze("ratings.json", dict(primary=d.tag(grades)), False)
    data = {s["sample_id"]: s for s in d.read(d.ROOT/"data/locomo/locomo10.json")}
    old = d.read(d.D5.parent/"d4/freeze.json")
    packet, index, visible = {}, [], {}
    for r in mapping:
        key, mode = r["key"], r["mode"]
        sid, j = key.rsplit("-", 1)
        qa = data[sid]["qa"][int(j)]
        if mode == "lookup":
            response = d.read(d.ROOT/f"instance/d5/{key}.json")
        else:
            width = "3200" if mode == "small" else "6000"
            response = d.read(d.ROOT/f"instance/d4/{key}.json")["contexts"][width]
        entries = dict(render(data[sid]["conversation"]))
        code, item = bind(old, qa["question"], entries, response)
        if packet.setdefault(code, item) != item:
            raise ValueError("Code collision")
        visible[code] = set(response["ids"])
        index.append(dict(group=r["group"], key=key, mode=mode, answer_code=r["code"],
                          source_code=code, grade=grades[r["code"]]["label"], binding=r["binding"]))
    if Counter(r["group"] for r in index) != {"sample": 60, "changes": 9}:
        raise ValueError("Incomplete input set")
    return dict(sorted(packet.items())), index, visible


def validate(labels, visible):
    by_code = {}
    for r in labels:
        code = r["source_code"]
        cited = set(r["turns"].split())
        if code not in visible or code in by_code or r["decision"] not in LABELS:
            raise ValueError("Unknown code, duplicate or invalid decision")
        if not cited <= visible[code] or (r["decision"] in {"supported","contradicted"} and not cited):
            raise ValueError(f"Check visible citations for {code}")
        if not r["reason"].strip():
            raise ValueError("Missing rationale")
        by_code[code] = r
    if by_code.keys() != visible.keys():
        raise ValueError("Incomplete review")
    return by_code


def write(name, rows):
    with (DEST/name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def compare_full(index, labels, prior):
    """Only D6 full grades received the extra check beyond marked turns."""
    earlier = {(r["key"], r["mode"]): r for r in prior}
    if len(earlier) != len(prior):
        raise ValueError("Duplicate prior grade")
    results = []
    for r in index:
        if r["grade"] != "full":
            continue
        old = earlier.pop((r["key"], r["mode"]), None)
        if not old or old["code"] != r["answer_code"] or old["group"] != r["group"]:
            raise ValueError("D6 source comparison mismatch")
        decision = labels[r["source_code"]]["decision"]
        results.append(dict(group=r["group"], key=r["key"], mode=r["mode"],
                            source_code=r["source_code"], previous=old["context"],
                            current=decision, changed=int(old["context"] != decision)))
    if earlier:
        raise ValueError("Unpaired D6 full answers")
    return results


def main(stage):
    packet, index, visible = build()
    path = CACHE/"blind.json"
    freeze = DEST/"freeze.json"
    identity = dict(packet=d.tag(packet), index=d.tag(index))
    if stage == "prepare":
        CACHE.mkdir(parents=True, exist_ok=True)
        if not freeze.exists():
            freeze.write_text(json.dumps(identity, indent=2)+"\n", encoding="utf8")
    if identity != d.read(freeze):
        raise ValueError("Review inputs changed")
    if stage == "prepare":
        path.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf8")
        write("index.csv", index)
        print("Verified", len(index), "inputs and", len(packet), "source codes")
        return
    if packet != d.read(path) or index != d.rows(DEST/"index.csv"):
        raise ValueError("Packet or index changed")
    labels = validate(d.rows(DEST/"support.csv"), visible)
    comparisons = compare_full(index, labels, d.rows(d.DEST/"full.csv"))
    results = []
    for group in ("sample", "changes"):
        for mode in d.MODES:
            batch = [r for r in index if r["group"] == group and r["mode"] == mode]
            full = [r for r in batch if r["grade"] == "full"]
            counts = Counter(labels[r["source_code"]]["decision"] for r in full)
            results.append(dict(group=group, mode=mode, n=len(batch), full=len(full),
                                **{k: counts[k] for k in sorted(LABELS)}))
    write("summary.csv", results)
    write("comparison.csv", comparisons)
    print("Validated", len(labels), "source judgments")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "audit"])
    main(parser.parse_args().stage)
