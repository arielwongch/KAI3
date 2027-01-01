"""A40 frozen joint packing comparison on A38 histories with A39 scores."""
import csv
from time import perf_counter
from experiments.packing import JointReplacement as joint
from experiments.packing import ReplacementAudit as a39
from experiments.packing.ReplacementScores import a33, a5, lm, lp, inputs, OUT
from experiments.packing.ReplacementAudit import mp, export, paired

DEST = a39.DEST.parent / "joint-replacement"
MODES = (*a39.policy.MODES, *joint.MODES)


def freeze():
    cases, manifest, old = a39.freeze()
    spec = dict(old, source=lm.sha(old), policy=a33.fingerprint(joint),
                modes=list(MODES), primary="gain", secondary="count")
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return cases, manifest, spec


def evaluate(case, data, entries, pairs, scores, tok):
    key = case["question_id"]
    options = []
    timing = dict(key=key)

    def select(*args):
        start = perf_counter()
        controls, trace = a39.policy.select(*args)
        middle = perf_counter()
        rows, feasible = joint.select(*args)
        end = perf_counter()
        timing.update(greedy_ms=1000*(middle-start), joint_ms=1000*(end-middle),
                      feasible=len(feasible))
        for o in feasible:
            options.append(dict(o, **{m: int(o is rows[m]) for m in joint.MODES}))
        return {**controls, **rows}, trace

    results, _, limit = a39.evaluate(case, data, entries, pairs, scores, tok, selector=select)
    gold = a5.marked_ids(case)
    for o in options:
        ids = set(o.pop("ids"))
        o.update(key=key, positions=" ".join(map(str, o["positions"])),
                 found=len(gold & ids), complete=int(gold <= ids))
    by = {r["mode"]: r for r in results}
    for m in joint.MODES:
        chosen, = [o for o in options if o[m]]
        assert chosen["found"] == by[m]["found"]
    limit.update(best_complete=max(o["complete"] for o in options),
                 best_found=max(o["found"] for o in options),
                 **{m: by[m]["complete"] for m in ("three", "one", "guard", *joint.MODES)})
    return results, options, timing, limit


def compare(rows, control, mode):
    # Use the existing paired test with the requested comparator in the reference slot.
    sample = [dict(r, mode="three" if r["mode"] == control else mode)
              for r in rows if r["mode"] in (control, mode)]
    outcome = paired(sample, mode)
    ref = {r["key"]: r for r in sample if r["mode"] == "three"}
    diffs = [dict(key=r["key"], control=control, mode=mode,
                  complete_delta=r["complete"]-ref[r["key"]]["complete"],
                  marks_delta=r["found"]-ref[r["key"]]["found"],
                  evicted_delta=r["evicted"]-ref[r["key"]]["evicted"])
             for r in sample if r["mode"] == mode and r["context"] != ref[r["key"]]["context"]]
    return dict(control=control, changed=len(diffs), **outcome), diffs


def main():
    cases, manifest, spec = freeze()
    tok = a5.get_provider_tokenizer()
    with (a39.DEST / "cases.csv").open(encoding="utf8") as f:
        old = {(r["key"], r["mode"]): r for r in csv.DictReader(f)}
    results, options, costs, limits = [], [], [], []
    for case, data, entries, pairs, docs, digest in inputs(cases, manifest, tok):
        saved = lp.read(OUT / (case["question_id"] + ".json"))
        assert saved["identity"] == digest
        scores = {int(k): v for k, v in saved["scores"].items()}
        assert scores.keys() == docs.keys()
        rows, trials, timing, limit = evaluate(case, data, entries, pairs, scores, tok)
        for r in rows:
            if r["mode"] in a39.policy.MODES:
                assert {k: str(v) for k,v in r.items()} == old.pop((r["key"],r["mode"]))
        results.extend(rows)
        options.extend(trials)
        costs.append(timing)
        limits.append(limit)
        if len(costs) % 16 == 0:
            print(len(costs), flush=True)
    assert not old and len(results) == 64*len(MODES)
    summary = list(a39.summarize(results, MODES))
    comparisons, changes = [], []
    for control in ("three", "one", "guard"):
        for mode in joint.MODES:
            outcome, diffs = compare(results, control, mode)
            comparisons.append(outcome)
            changes.extend(diffs)
    for name, rows in (("summary", summary), ("cases", results), ("options", options),
                       ("paired", comparisons), ("changes", changes), ("costs", costs), ("limits", limits)):
        export(name + ".csv", rows, DEST)
    print("Passed", [r["mode"] for r in summary if r["complete"] >= spec["min_complete"]
                     and r["found"] >= spec["min_found"] and r["evicted"] <= spec["max_evicted"]])


if __name__ == "__main__":
    main()
