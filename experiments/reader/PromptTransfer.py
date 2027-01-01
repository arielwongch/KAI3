"""Compare the locked original and neutral prompts with complete dated histories."""
import argparse
import csv
from datetime import date
from random import Random
from statistics import mean

from experiments.reader.PromptFactors import (
    PROMPTS, base, generate, lock, read, save, sha256, sources, tag,
)
from experiments.evaluation.ConciseReview import labels, rows

DEST = sources.d.ROOT / "weekly result/2027-01-01/reader-transfer"
CACHE = base.CACHE.parent / "reader_transfer"
MODES = ("original", "neutral")


def export(name, data):
    with (DEST/name).open("w", encoding="utf8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def render(turns):
    dates = [date.fromisoformat(t["date"]) for t in turns]
    if not dates or dates != sorted(dates):
        raise ValueError("Empty or unordered history")
    return "\n".join(f"[{t['date']}] {t['speaker']}: {t['text']}" for t in turns)


def validate(stories, known):
    seen = set()
    for s in stories:
        n = len(s["turns"])
        render(s["turns"])
        if [q["kind"] for q in s["questions"]] != ["single", "list"]:
            raise ValueError("Expected a single question followed by a list")
        for q in s["questions"]:
            if not q["reference"] or not q["evidence"] or not set(q["evidence"]) <= set(range(1,n+1)):
                raise ValueError("Missing reference or invalid citations")
        for text in [t["text"] for t in s["turns"]] + [q["question"] for q in s["questions"]]:
            key = base.norm(text)
            if not key or key in seen or key in known:
                raise ValueError(f"Repeated text in {s['id']}")
            seen.add(key)
    if len(stories) != len({s["id"] for s in stories}):
        raise ValueError("Repeated history ID")


def prepare(run):
    stories = read(DEST/"histories.json")
    old = read(base.DEST/"freeze.json")
    previous = read(DEST.parent/"reader/freeze.json")
    assert sha256(base.SOURCE.read_bytes()).hexdigest() == old["source"]
    assert len(stories) == 12 and old["options"] == base.OPTIONS and old["model"] == base.MODEL
    known = set()
    for s in read(base.SOURCE):
        known.update(base.norm(q["question"]) for q in s["qa"])
        for name, turns in s["conversation"].items():
            if name.startswith("session_") and isinstance(turns,list):
                known.update(base.norm(t["text"]) for t in turns)
    validate(stories, known)
    prompts = {m:PROMPTS[m] for m in MODES}
    assert all(previous["prompts"][m] == prompts[m] for m in MODES)
    spec = dict(stories=tag(stories), prompts=prompts, model=old["model_digest"],
                options=base.OPTIONS, protocol=tag((DEST/"protocol.md").read_text(encoding="utf8")))
    if run:
        CACHE.mkdir(parents=True, exist_ok=True)
        assert any(m["name"]==base.MODEL and m["digest"]==spec["model"] for m in base.local("tags")["models"])
    lock(DEST/"freeze.json",spec,run)
    archive = DEST/"responses.json"
    responses = {} if run else read(archive)
    cases, blind, visible = [], [], {}
    for i,s in enumerate(stories):
        text = render(s["turns"])
        for j,q in enumerate(s["questions"]):
            choices = {}
            for m in MODES[::(-1 if (i+j)%2 else 1)]:
                binding = tag([spec, prompts[m], q["question"], text])
                path = CACHE/f"{binding}.json"
                if run and not path.exists():
                    r = generate(m,q["question"],text)
                    save(path,dict(binding=binding,result=r,checksum=tag(r)))
                if run:
                    responses[binding] = read(path)
                stored = responses[binding]
                r = stored["result"]
                assert stored["binding"] == binding and tag(r) == stored["checksum"]
                code = tag([text,q["question"],q["reference"],r["answer"]])[:16]
                choices[code] = r["answer"]
                visible[code] = len(s["turns"])
                cases.append(dict(history=s["id"],kind=q["kind"],mode=m,code=code,
                                  tokens=r["prompt"]+r["output"],output=r["output"],
                                  clipped=int(r["stop"]=="length"),binding=binding))
            blind.append(dict(turns=text.splitlines(),question=q["question"],reference=q["reference"],
                              choices=dict(sorted(choices.items()))))
    blind.sort(key=lambda r:tag(r["question"]))
    assert len(cases)==48 and len(visible)==sum(len(p["choices"]) for p in blind)
    lock(DEST/"answers.json",dict(cases=tag(cases),blind=tag(blind)),run)
    if run:
        save(CACHE/"blind.json",blind)
        if not archive.exists():
            save(archive,responses)
    export("cases.csv",cases)
    print("Verified",len(cases),"reader inputs and",len(visible),"distinct responses")
    return cases, visible


def interval(differences):
    rng = Random(101)
    draws = sorted(mean(rng.choices(differences,k=len(differences))) for _ in range(5000))
    return draws[124], draws[4874]


def summarize(cases):
    for kind in ("all","single","list"):
        subset = [r for r in cases if kind=="all" or r["kind"]==kind]
        by_mode = {m:[r for r in subset if r["mode"]==m] for m in MODES}
        before, after = [{(r["history"],r["kind"]):int(r["grade"]=="full") for r in by_mode[m]} for m in MODES]
        assert before.keys()==after.keys() and len(before)*2 == len(subset)
        delta = {k:after[k]-v for k,v in before.items()}
        gaps = [mean(v for k,v in delta.items() if k[0]==h) for h in sorted({k[0] for k in delta})]
        low, high = interval(gaps)
        record = dict(kind=kind,n=len(before),original=sum(before.values()),neutral=sum(after.values()),
                      gains=list(delta.values()).count(1),losses=list(delta.values()).count(-1),
                      delta=mean(gaps),low=low,high=high)
        for m,batch in by_mode.items():
            for k in ("tokens","output","clipped"):
                record[m+"_"+k] = sum(r[k] for r in batch)
        yield record


def audit(cases, visible):
    review = rows(DEST/"grades.csv")
    grades = labels(review,"grade",set(visible),{"full","wrong","partial","ambiguous"})
    for r in review:
        cited = {int(v) for v in r["turns"].split()}
        if (not cited and r["grade"]=="full") or not cited <= set(range(1,visible[r["code"]]+1)):
            raise ValueError(f"Check citation for {r['code']}")
    joined = [dict(r,grade=grades[r["code"]]) for r in cases]
    export("review.csv",joined)
    export("summary.csv",list(summarize(joined)))


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate",action="store_true",help="Generate missing answers with local Ollama")
    parser.add_argument("--audit",action="store_true",help="Validate the completed grading sheet")
    args = parser.parse_args()
    cases, visible = prepare(args.generate)
    if args.audit:
        audit(cases,visible)
