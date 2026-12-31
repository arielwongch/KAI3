"""B2 evaluation. Synthetic cases designed after fixing the parser in PersonalWiki.py."""
from collections import Counter
import csv
import json
from pathlib import Path
from statistics import mean
from time import perf_counter_ns

from experiments.fact_memory.PersonalWiki import Change, Turn, Wiki, extract, rebuild


OUT = Path(__file__).resolve().parents[2] / "weekly result/2026-12-27/b2"
FIELDS = {
    "delivery hub": "Dover Trent Dawn Dale Doverton Quebec Mill Rose Bay Pier Haven Gate Brook",
    "team colour": "red amber blue navy black orange violet white indigo olive teal yellow mint",
    "pet name": "Rufus Cleo Mimi Sam Chips Nina Hazel Bella Lucky Leia Tilly Momo Finn",
    "gym branch": "North Vale Lane Park Tower Wharf Fields Hill Street Gate Bridge Oval Lake",
    "running club": "Rockets Sharks Meteors Flyers Swans Pacers Sparks Wings Ravens Eagles Bees Jets Kites",
    "book group": "Quill Penned Paper Atlas Pen Page Read Chapter Story Ink Lines Prose Fables",
    "coffee order": "latte cortado mocha espresso piccolo macchiato americano doppio cappuccino ristretto decaf filter matcha",
    "study room": "R02 R03 R14 R25 R40 R58 R60 R79 R83 R90 R97 R99 R05",
}


def stream(field, variant, values):
    turns, writes = [], {}

    def turn(text, value=None, effective=None, role="user", name=field, write=True):
        day = len(turns) + 1
        turns.append(Turn(day, role, text))
        if write:
            writes[day] = Change(name, value, effective or day, day)

    phrases = ("My {} is {}.", "I changed my {} to {}.", "My {} has changed to {}.",
               "I now use {}: {}.", "From today, my {} is {}.")
    for i in range(10):
        turn(phrases[(i + variant) % 5].format(field, values[i]), values[i])
    turn(f"My {field} is Fiction.", role="assistant", write=False)
    turn("My travel route is Interstate.", "Interstate", name="travel route")
    turn(f"Is my {field} changing?", write=False)
    late = ("As of day 12, my {} is {}.", "Since day 12 my {} is {}.",
            "My {} became {} on day 12.", "On day 12 my {} was {}.")
    turn(late[variant].format(field, values[10]), values[10], 12)
    turn(f"If my {field} is Fiction, call me.", write=False)
    corrections = ("Correction: on day 12 my {} was {}.", "Actually, since day 12 my {} is {}.",
                   "Correction, as of day 12 my {} is {}.", "I meant {} was {} as of day 12.")
    turn(corrections[variant].format(field, values[11]), values[11], 12)
    turn("I switched my travel route to Parkway.", "Parkway", name="travel route")
    if variant == 0:
        turn(f"I switched my {field} to {values[12]}.", values[12])
    elif variant == 1:
        turn(f"Please forget my {field}.")
    elif variant == 2:
        turn(f"I no longer have a {field}.")
    else:
        turn(f"My {field} is {values[12]}?", write=False)
    turn(f"My {field} is {values[12]}.", role="assistant", write=False)
    turn(f"Could my {field} be Fiction?", write=False)
    return turns, writes


def probes(field, variant, v):
    # Independently specified answers. Query dates and source IDs are kept separate.
    yield "first", field, 1, 1, v[0], 1
    yield "before_report", field, 12, 12, v[9], 10
    yield "late_report", field, 14, 12, v[10], 14
    yield "correction", field, 16, 12, v[11], 16
    yield "before_effective", field, 20, 11, v[9], 10
    value, source = [(v[12], 18), (None, 18), (None, 18), (v[11], 16)][variant]
    yield "current", field, 20, 20, value, source
    yield "unknown", "campus address", 20, 20, None, None


def size(records):
    return len(json.dumps(records, separators=(",", ":")).encode("utf8"))


def run(field, variant, values, method):
    turns, writes = stream(field, variant, values)
    history = f"{field}-{variant}"
    wiki = Wiki()
    extractor = extract if method == "regex" else lambda t: writes.get(t.day)
    counts = Counter()
    for day, turn in enumerate(turns, 1):
        start = perf_counter_ns()
        event = extractor(turn)
        wiki.apply(event)
        counts["write_ns"] += perf_counter_ns() - start
        start = perf_counter_ns()
        pages = rebuild(turns[:day], extractor)
        counts["rebuild_ns"] += perf_counter_ns() - start
        assert pages == wiki.current
        counts["exact"] += event is not None and event == writes.get(day)
        counts["spurious"] += event is not None and day not in writes
        counts["incorrect"] += event is not None and day in writes and event != writes[day]
        counts["missed"] += event is None and day in writes
    payload = wiki.dumps()
    for day in range(1, len(turns)+1):
        start = perf_counter_ns()
        replayed = Wiki.replay(payload, day)
        counts["replay_ns"] += perf_counter_ns() - start
        assert replayed.current == rebuild(turns[:day], extractor)
        assert replayed.journal == [c for c in wiki.journal if c.source <= day]
    assert counts["exact"] + counts["missed"] + counts["incorrect"] == len(writes)
    cost = dict(history=history, method=method, turns=len(turns), writes=len(writes),
                raw_bytes=size([vars(t) for t in turns]), journal_bytes=len(payload.encode()),
                index_bytes=size({k: vars(v) for k, v in wiki.current.items()}), **counts)
    results = []
    for probe, key, observed, effective, truth, source in probes(field, variant, values):
        for mode in ("latest", "late", "early"):
            c = wiki.read(key, observed, effective, mode)
            value, cited = (c.value, c.source) if c else (None, None)
            correct = value == truth
            supported = correct and source == cited and (c is None or c == writes.get(cited))
            if method == "reference" and mode == "early":
                assert supported
            if mode != "latest" and c:
                assert cited <= observed and c.effective <= effective
            results.append(dict(history=history, method=method, mode=mode, probe=probe,
                                observed=observed, effective=effective, expected=truth, source=source,
                                answer=value, cited=cited, correct=int(correct), supported=int(supported),
                                false_claim=int(value is not None and truth is None)))
    return results, cost


def main():
    rows, costs, summary = [], [], []
    for field, vals in FIELDS.items():
        for variant in range(4):
            for method in ("reference", "regex"):
                probes_out, cost = run(field, variant, vals.split(), method)
                rows.extend(probes_out)
                costs.append(cost)
    for method in ("reference", "regex"):
        samples = [c for c in costs if c["method"] == method]
        print(method, {k: sum(c[k] for c in samples) for k in ("writes","exact","spurious","missed","incorrect")})
        print({k: round(mean(c[k] for c in samples), 1) for k in
               ("raw_bytes","journal_bytes","index_bytes","write_ns","replay_ns","rebuild_ns")})
        for mode in ("latest","late","early"):
            sample = [r for r in rows if r["mode"] == mode and r["method"] == method]
            stat = dict(method=method, mode=mode)
            for key in dict.fromkeys(r["probe"] for r in sample):
                stat[key] = sum(r["correct"] for r in sample if r["probe"] == key)
            stat["historical"] = sum(r["correct"] for r in sample if r["probe"] not in ("current","unknown"))
            stat["supported"] = sum(r["supported"] for r in sample)
            stat["false_claims"] = sum(r["false_claim"] for r in sample)
            assert len(sample) == 224
            summary.append(stat)
            print(stat)
    for name, records in (("cases",rows),("costs",costs),("summary",summary)):
        with (OUT / f"{name}.csv").open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()
