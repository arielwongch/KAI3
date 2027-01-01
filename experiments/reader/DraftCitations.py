"""Post-hoc check of copying and literal citation matches in list drafts."""
import argparse

from experiments.reader.ListAssembly import (
    DEST, SYSTEM, base, lock, notes, read, render, save, tag,
)

PLAIN = SYSTEM["extract"].split(" Example:")[0]


def measure(draft, turns, reference):
    items = [line.split("|", 1) for line in draft]
    required = reference.casefold().split(", ") if reference != "unknown" else []
    return dict(notes=len(items), copied=sum(line in SYSTEM["extract"].splitlines() for line in draft),
                literal=sum(item.casefold() in turns[int(i)-1]["text"].casefold() for i, item in items),
                covered=sum(any(item.casefold() == r for _, item in items) for r in required),
                required=len(required))


def main(generate):
    frozen = read(DEST/"freeze.json")
    stories = read(DEST/"histories.json")
    cases = read(DEST/"cases.json")
    if tag(stories) != frozen["stories"] or tag(cases) != read(DEST/"answers.json")["cases"]:
        raise ValueError("Changed original study")
    if frozen["system"] != SYSTEM or frozen["options"] != base.OPTIONS:
        raise ValueError("Changed settings")
    old = {(r["history"], r["kind"]): r["notes"] for r in cases if r["mode"] == "draft"}
    path = DEST/"example_check.json"
    data = read(path) if path.exists() else {}
    if generate and not data:
        if not any(m["name"] == base.MODEL and m["digest"] == frozen["model"]
                   for m in base.local("tags")["models"]):
            raise ValueError("Model mismatch")

    def request(endpoint, payload):
        payload["messages"][0]["content"] = PLAIN
        return base.local(endpoint, payload)

    results = []
    for s in stories:
        turns = s["turns"]
        text = "\n".join(f"{n}. {t}" for n, t in enumerate(render(turns).splitlines(), 1))
        for q in s["questions"]:
            key = tag([frozen, PLAIN, text, q["question"]])
            if generate and not path.exists():
                data[key] = base.generate(q["question"], text, request)
            fresh = notes(data[key]["answer"], len(turns))
            for mode, draft in (("example", old[s["id"], q["kind"]]), ("plain", fresh)):
                results.append(dict(history=s["id"], kind=q["kind"], mode=mode,
                                    **measure(draft, turns, q["reference"])))
    lock(path, data, generate)
    lock(DEST/"example_metrics.json", dict(digest=tag(data), system=PLAIN, rows=results), generate)
    for mode in ("example", "plain"):
        batch = [r for r in results if r["mode"] == mode]
        print(mode, {k: sum(r[k] for r in batch) for k in ("notes","copied","literal","covered","required")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true")
    main(parser.parse_args().generate)
