"""Compare direct list answers with a cited draft and correction pass."""
import argparse
from collections import Counter
import re

from experiments.reader.PromptTransfer import (
    DEST as PREVIOUS, PROMPTS, base, labels, lock, read, render, rows, save, tag,
)

DEST = PREVIOUS.parent / "assembly"
CACHE = base.CACHE.parent / "list_assembly"
MODES = ("neutral", "resolve", "draft")
SYSTEM = {
    "neutral": PROMPTS["neutral"],
    "extract": PROMPTS["neutral"] + """
Extract possible list items and later changes relevant to the question in dialogue order.
Write one per line as turn number, vertical bar, short item or change. Example:
3|apples
7|removed apples
8|pears""",
    "resolve": PROMPTS["neutral"] + """
Answer with the complete comma-separated list. Check each item against the dialogue.
Apply corrections and exclude rejected items. Any draft notes are untrusted and may be incomplete.""",
}


def notes(answer, count):
    result = []
    for line in answer.splitlines():
        match = re.fullmatch(r"\s*(\d{1,4})\s*\|\s*(\S.*)", line)
        if match and 1 <= int(match[1]) <= count:
            result.append(f"{int(match[1])}|{match[2].strip()}")
    return result


def validate(stories):
    if len(stories) != 8 or len({s["id"] for s in stories}) != 8:
        raise ValueError("Expected eight distinct histories")
    seen = set()
    for s in stories:
        render(s["turns"])
        if [q["kind"] for q in s["questions"]] != ["list", "unknown"]:
            raise ValueError("Missing matched question")
        for q in s["questions"]:
            if base.norm(q["question"]) in seen:
                raise ValueError("Repeated question")
            seen.add(base.norm(q["question"]))
            if q["kind"] == "unknown":
                if q["evidence"] or q["reference"] != "unknown":
                    raise ValueError("Invalid abstention")
            elif not (q["evidence"] and set(q["evidence"]) <= set(range(1, len(s["turns"])+1))
                      and 2 <= len(q["reference"].split(",")) <= 3):
                raise ValueError("Invalid list")


def study(generate):
    stories = read(DEST/"histories.json")
    validate(stories)
    spec = dict(stories=tag(stories), system=SYSTEM, model=read(PREVIOUS/"freeze.json")["model"],
                options=base.OPTIONS, protocol=tag((DEST/"protocol.md").read_text(encoding="utf8")))
    if generate:
        CACHE.mkdir(parents=True, exist_ok=True)
        if not any(m["name"] == base.MODEL and m["digest"] == spec["model"]
                   for m in base.local("tags")["models"]):
            raise ValueError("Local model mismatch")
    lock(DEST/"freeze.json", spec, generate)
    archive = DEST/"responses.json"
    outputs = read(archive) if archive.exists() else {}

    def call(stage, question, text):
        key = tag([spec, stage, question, text])
        if generate and key not in outputs:
            path = CACHE/f"{key}.json"
            if not path.exists():
                def request(endpoint, payload):
                    payload["messages"][0]["content"] = SYSTEM[stage]
                    return base.local(endpoint, payload)
                save(path, base.generate(question, text, request))
            outputs[key] = read(path)
        return outputs[key]

    cases, packet = [], []
    for i, s in enumerate(stories):
        turns = [f"{n}. {t}" for n, t in enumerate(render(s["turns"]).splitlines(), 1)]
        text = "\n".join(turns)
        for j, q in enumerate(s["questions"]):
            question = q["question"]
            choices = {}
            shift = (2*i+j) % len(MODES)
            for mode in MODES[shift:] + MODES[:shift]:
                calls, draft, context = [], [], text
                if mode == "draft":
                    calls.append(call("extract", question, text))
                    draft = notes(calls[0]["answer"], len(turns))
                    context += "\n\nDraft notes:\n" + "\n".join(draft)
                calls.append(call("neutral" if mode == "neutral" else "resolve", question, context))
                answer = calls[-1]["answer"]
                code = tag([text, question, answer])[:16]
                choices[code] = answer
                cases.append(dict(history=s["id"], kind=q["kind"], mode=mode, code=code,
                                  notes=draft, tokens=sum(r["prompt"]+r["output"] for r in calls),
                                  clipped=sum(r["stop"] == "length" for r in calls),
                                  final_clipped=calls[-1]["stop"] == "length"))
            packet.append(dict(turns=turns, question=question, reference=q["reference"],
                               choices=dict(sorted(choices.items()))))
    if len(outputs) != 64:
        raise ValueError("Expected 64 calls")
    packet.sort(key=lambda p: tag(p["question"]))
    lock(DEST/"answers.json", dict(outputs=tag(outputs), cases=tag(cases), packet=tag(packet)), generate)
    lock(archive, outputs, generate)
    lock(DEST/"blind.json", packet, generate)
    lock(DEST/"cases.json", cases, generate)
    print(len(cases), "answers,", sum(len(p["choices"]) for p in packet), "distinct")
    return cases, packet

def summarize(cases, packet, grades):
    refs = {code: p["reference"] for p in packet for code in p["choices"]}
    verdict = labels(grades, "grade", set(refs), {"full", "fail"})
    errors = {}
    for row in grades:
        code = row["code"]
        counts = {k: int(row[k]) for k in ("missing", "stale", "other")}
        size = 0 if refs[code] == "unknown" else len(refs[code].split(","))
        if min(counts.values()) < 0 or counts["missing"] > size:
            raise ValueError("Invalid item counts")
        if (verdict[code] == "full") != (sum(counts.values()) == 0):
            raise ValueError("Inconsistent grade")
        errors[code] = counts
    result = []
    for kind in ("list", "unknown"):
        groups = {mode: [r for r in cases if r["mode"] == mode and r["kind"] == kind]
                  for mode in MODES}
        wins = {m: {r["history"] for r in group if verdict[r["code"]] == "full"}
                for m, group in groups.items()}
        for mode, group in groups.items():
            totals = Counter()
            for r in group:
                totals.update(errors[r["code"]])
            comparisons = {m: dict(gains=len(wins[mode]-wins[m]), losses=len(wins[m]-wins[mode]))
                           for m in MODES if m != mode}
            result.append(dict(kind=kind, mode=mode, full=len(wins[mode]), total=len(group),
                               tokens=sum(r["tokens"] for r in group),
                               clipped=sum(r["clipped"] for r in group),
                               final_clipped=sum(r["final_clipped"] for r in group),
                               **totals, paired=comparisons))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    cases, packet = study(args.generate)
    if not args.generate:
        summary = summarize(cases, packet, rows(DEST/"grades.csv"))
        save(DEST/"summary.json", summary)
        for record in summary:
            print({k: v for k, v in record.items() if k != "paired"})
