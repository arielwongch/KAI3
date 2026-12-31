"""D6. Produce method-blind LoCoMo packets and join staged ratings to D5."""
import argparse
import csv
import json
from collections import Counter
from hashlib import sha256

from experiments.evaluation.BlindPacket import ROOT, DEST as D5, MODES, read, tag

DEST = ROOT / "weekly result/2026-12-29/d6"
CACHE = ROOT / "instance/d6"
GRADES = ("full", "partial", "wrong", "ambiguous")
SUPPORT = ("supported", "contradicted", "unverified", "abstained")


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(name, records):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]))
        w.writeheader()
        w.writerows(records)


def draw(selected, excluded):
    for sid, indices in sorted(selected.items()):
        keys = {f"{sid}-{j}" for j in indices} - excluded
        if len(keys) < 2:
            raise ValueError(f"Not enough eligible questions for {sid}")
        yield from sorted(keys, key=lambda k: tag(["D6", k]))[:2]


def sources(conversation):
    for k, turns in conversation.items():
        if k.startswith("session_") and isinstance(turns, list):
            for t in turns:
                yield t["dia_id"], [conversation[k + "_date_time"], t["speaker"], t["text"]]


def packet():
    metrics = {(r["key"], r["mode"]): r for r in rows(D5 / "cases.csv")}
    assert len(metrics) == 320
    changes = {k for k, m in metrics if m == "small" and
               metrics[k, m]["complete"] != metrics[k, "lookup"]["complete"]}
    previous = {r["key"] for r in rows(D5 / "review.csv")}
    old = read(D5.parent / "d4/freeze.json")
    path = ROOT / "data/locomo/locomo10.json"
    assert sha256(path.read_bytes()).hexdigest() == old["source"]
    data = {s["sample_id"]: s for s in read(path)}
    sample = list(draw(old["selected"], previous | changes))
    assert len(sample) == len(previous) == 20 and len(changes) == 3
    blind, evidence, mapping = [], [], []
    for key in sample + sorted(changes):
        sid, index = key.rsplit("-", 1)
        qa = data[sid]["qa"][int(index)]
        q, ref = qa["question"], str(qa["answer"])
        marked = set(" ".join(qa["evidence"]).split())
        turns = dict(sources(data[sid]["conversation"]))
        base = read(ROOT / f"instance/d4/{key}.json")["contexts"]
        lookup = read(ROOT / f"instance/d5/{key}.json")
        answers = [base["3200"], base["6000"], lookup]
        codes = {r["answer"]: tag(["D6", q, ref, r["answer"]])[:12] for r in answers}
        blind.append(dict(question=q, reference=ref,
                          answers={codes[a]: a for a in sorted(codes, key=codes.get)}))
        evidence.append({i: turns[i] for i in sorted(marked)})
        for mode, r in zip(MODES, answers):
            metric = metrics[key, mode]
            visible = marked.intersection(r["ids"])
            assert int(metric["complete"]) == (visible == marked)
            assert int(metric["found"]) == len(visible)
            mapping.append(dict(group="changes" if key in changes else "sample", key=key,
                                mode=mode, code=codes[r["answer"]], complete=metric["complete"],
                                f1=metric["f1"], visible=" ".join(sorted(visible)),
                                binding=tag([q, ref, r["ids"], r["input_hash"], r["answer"]])))
    assert len({r["code"] for r in mapping}) == sum(len(p["answers"]) for p in blind)
    return blind, evidence, mapping


def ratings(name, codes, allowed):
    entries = rows(DEST / name)
    result = {r["code"]: r for r in entries}
    if len(result) != len(entries) or result.keys() != codes:
        raise ValueError(f"Missing, duplicate or changed answer in {name}")
    if any(r["label"] not in allowed for r in entries):
        raise ValueError(f"Unexpected label in {name}")
    return result


def freeze(name, obj, create):
    path = DEST / name
    if create and not path.exists():
        path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf8")
    if read(path) != obj:
        raise ValueError(f"Frozen inputs changed for {name}")


def judge(r, grades, support, marked):
    code = r["code"]
    s = support[code]
    cited = set(s["turns"].split())
    if not cited <= marked or (not cited and s["label"] != "abstained"):
        raise ValueError(f"Check cited turns for {code}")
    full = grades[code]["label"] == "full"
    visible = cited <= set(r["visible"].split())
    return dict(**r, grade=grades[code]["label"], support=s["label"],
                full_visible=int(full and s["label"] == "supported" and visible))


def totals(joined):
    control = {r["key"]: r for r in joined if r["mode"] == "small"}
    for group in ("sample", "changes"):
        for mode in MODES:
            batch = [r for r in joined if r["group"] == group and r["mode"] == mode]
            labels = Counter(r["grade"] for r in batch)
            diff = [(r["grade"] == "full") - (control[r["key"]]["grade"] == "full") for r in batch]
            yield dict(group=group, mode=mode, n=len(batch), **{g: labels[g] for g in GRADES},
                       gains=diff.count(1), losses=diff.count(-1),
                       complete=sum(int(r["complete"]) for r in batch),
                       supported=sum(r["support"] == "supported" for r in batch),
                       full_visible=sum(r["full_visible"] for r in batch))


def contextual(joined, extra):
    """Check supplementary citations against the actual input for every unresolved full grade."""
    needed = {r["code"] for r in joined if r["grade"] == "full" and not r["full_visible"]}
    if needed != set(extra):
        raise ValueError("Check the set of unresolved full answers")
    for r in joined:
        if r["grade"] != "full":
            continue
        result = "supported"
        if not r["full_visible"]:
            note = extra[r["code"]]
            key = r["key"]
            if r["mode"] == "lookup":
                ctx = read(ROOT / f"instance/d5/{key}.json")
            else:
                width = "3200" if r["mode"] == "small" else "6000"
                ctx = read(ROOT / f"instance/d4/{key}.json")["contexts"][width]
            cited = set(note["turns"].split())
            if not cited or not cited <= set(ctx["ids"]):
                raise ValueError(f"Missing cited turn in {key} {r['mode']}")
            result = note["decision"]
            assert result in SUPPORT
        yield dict(group=r["group"], key=r["key"], mode=r["mode"], code=r["code"],
                   marked_visible=r["full_visible"], context=result)


def main(stage):
    blind, evidence, mapping = packet()
    CACHE.mkdir(parents=True, exist_ok=True)
    freeze("freeze.json", dict(protocol=tag((DEST / "protocol.md").read_text(encoding="utf8")),
                              inputs=tag([blind, evidence, mapping])), stage == "blind")
    if stage == "blind":
        for name, split in [("sample", blind[:20]), ("changes", blind[20:])]:
            (CACHE / f"{name}.json").write_text(json.dumps(split, indent=2), encoding="utf8")
            print(name, len(split), sum(len(p["answers"]) for p in split))
        return
    marks = {code: set(e) for p, e in zip(blind, evidence) for code in p["answers"]}
    grades = ratings("grades.csv", marks.keys(), GRADES)
    freeze("ratings.json", dict(primary=tag(grades)), stage == "sources")
    if stage == "sources":
        (CACHE / "sources.json").write_text(json.dumps(evidence, indent=2), encoding="utf8")
        return
    support = ratings("support.csv", marks.keys(), SUPPORT)
    joined = [judge(r, grades, support, marks[r["code"]]) for r in mapping]
    write("review.csv", joined)
    write("summary.csv", list(totals(joined)))
    extra = rows(DEST / "context.csv")
    notes = {r["code"]: r for r in extra}
    assert len(notes) == len(extra)
    write("full.csv", list(contextual(joined, notes)))
    if (DEST / "second.csv").exists():
        codes = {r["code"] for r in joined if r["group"] == "sample"}
        second = ratings("second.csv", codes, GRADES)
        print("Distinct agreements", sum(second[c]["label"] == grades[c]["label"] for c in codes), len(codes))
        check = [judge(r, second, support, marks[r["code"]]) for r in mapping if r["group"] == "sample"]
        write("second_summary.csv", [r for r in totals(check) if r["group"] == "sample"])
    print("Verified", len(joined), "comparisons and", len(grades), "distinct answers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["blind", "sources", "audit"])
    main(parser.parse_args().stage)
