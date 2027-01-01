"""A34 frozen second-slot competition on A33 and earlier development checks."""
import csv

from experiments.message_slots import SecondSlot as policy
from experiments.message_slots import SelectiveAudit as a32
from experiments.transfer import IndependentAudit as a33
from experiments.retrieval.TargetedRecovery import promote
from experiments.packing.PairCostAudit import a28, a26, lp, lm, mp, a5, replay, summary, passed

DEST = a33.DEST.parent / "second-slot"
CONTROLS = ("user_first", "allow_both", "enhanced", "guarded")
MODES = CONTROLS + policy.MODES


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def freeze():
    DEST.mkdir(exist_ok=True)
    spec = dict(policy=a28.fingerprint(policy), modes=list(policy.MODES),
                min_complete=35, max_evicted=2, min_recovered=16, min_each_wording=5,
                min_multi=12, max_displaced=0, min_targeted=20, min_linked=24)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return spec


def inputs(tok):
    for source, module in (("multi", a33.multi), ("sgd", a33.sgd)):
        cases, manifest = module.cohort()
        assert manifest == lp.read(a33.DEST / f"{source}-cohort.json")
        for case in cases:
            key = case["question_id"]
            data = lp.read(a33.OUT / f"{source}-{key}.json")
            assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
            link = manifest.get("links", {}).get(key)
            yield source, case, data, link
            if link:
                yield "sgd_stress", case, data, link
                pairs = a5.group(lm.history_entries(case), "session_index")
                gold = a5.marked_ids(case)
                target, = [j for j, pair in enumerate(pairs) if gold.intersection(map(mp.ident, pair))]
                yield "targeted", case, dict(data, original=promote(data["original"], target)), link
    samples, base = a26.cohort()
    rewrites, manifest = a28.freeze()
    for group, keys in (("primary", base["selected"]), ("reserve", base["assistant_reserve"]),
                        ("stress", [k for k, s in samples.items() if s["question_type"] == "single-session-assistant"]),
                        ("rewrite", list(rewrites)), ("rewrite_stress", list(rewrites)[6:])):
        changed = group.startswith("rewrite")
        for key in keys:
            case = (rewrites if changed else samples)[key]
            prefix = "assistant-" if not changed and key in base["assistant_reserve"] else ""
            data = lp.read((a28.OUT if changed else a26.OUT) / f"{prefix}{key}.json")
            assert data["identity"] == lm.sha([manifest if changed else base, key, tok.identity, data["limit"]])
            yield group, case, data, None


def evaluate(group, case, data, link, tok, encoder):
    selected, decisions = {}, {}

    def capture(entries, pairs, original, pool, whole, turns, rows):
        args = entries, pairs, original, pool, whole, turns, rows["user_first"], case["question"], tok
        old, _ = a32.policy.replace(*args)
        new, diagnostics = policy.select(*args)
        rows.update(old)
        rows.update(new)
        selected.update(rows)
        decisions.update(diagnostics)

    stress = group in ("stress", "rewrite_stress", "sgd_stress", "targeted")
    results, clues = replay(case, data, stress, tok, encoder, a32.a31.policy.select, capture)
    base = next(r for r in results if r["mode"] == "user_first")
    if link:
        session = case["haystack_session_ids"].index(case["answer_session_ids"][0])
        anchor = [mp.ident(e) for e in lm.history_entries(case)
                  if e.metadata["session_index"] == session][link["offer"]]
    rows = []
    for r in results:
        mode = r["mode"]
        if mode not in MODES:
            continue
        lost = [c for c in clues if c["user_first"] and not c[mode]]
        rows.append(dict(group=group, **r, linked=int(r["complete"] and anchor in selected[mode]["ids"])
                         if link else "", displaced=sum(c["speaker"] == "user" and not c["prior"] for c in lost),
                         prior_displaced=sum(c["prior"] for c in lost),
                         wins=int(r["complete"] > base["complete"]), losses=int(r["complete"] < base["complete"])))
    traces = [dict(group=group, key=case["question_id"], mode=m, **d) for m, d in decisions.items()]
    return rows, traces, [dict(group=group, **c) for c in clues]


def aggregate(group, batch):
    for r in summary(group, batch, MODES):
        rows = [x for x in batch if x["mode"] == r["mode"]]
        for k in ("displaced", "prior_displaced", "wins", "losses"):
            r[k] = sum(x[k] for x in rows)
        r["linked"] = sum(x["linked"] for x in rows) if rows[0]["linked"] != "" else ""
        yield r


def qualifies(totals, mode, spec):
    by = {r["group"]: r for r in totals if r["mode"] == mode}
    return (passed(totals, mode, spec) and by["multi"]["complete"] >= spec["min_multi"]
            and by["multi"]["displaced"] <= spec["max_displaced"]
            and by["targeted"]["assistant_recovered"] >= spec["min_targeted"]
            and by["sgd"]["linked"] >= spec["min_linked"])


def main():
    spec = freeze()
    controls = {}
    for path in (a32.DEST / "cases.csv", a33.DEST / "cases.csv", a33.DEST / "targeted-cases.csv"):
        with path.open(encoding="utf8") as f:
            for r in csv.DictReader(f):
                if r["mode"] in CONTROLS:
                    controls[r["group"], r["key"], r["mode"]] = r
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, marks, totals = [], [], [], []
    for n, (group, case, data, link) in enumerate(inputs(tok), 1):
        rows, decisions, clues = evaluate(group, case, data, link, tok, encoder)
        for r in rows:
            if r["mode"] in CONTROLS:
                old = controls.pop((group, r["key"], r["mode"]))
                for k in ("context", "complete", "found", "incoming", "reader", "evicted"):
                    assert str(r[k]) == old[k], (group, r["key"], r["mode"], k)
        results.extend(rows)
        traces.extend(decisions)
        marks.extend(clues)
        if n % 25 == 0:
            print(n, group, flush=True)
    assert not controls and len(results) == 203 * len(MODES)
    for group in dict.fromkeys(r["group"] for r in results):
        totals.extend(aggregate(group, [r for r in results if r["group"] == group]))
    matched = set(lp.read(a28.DEST / "rewrites.json"))
    totals.extend(aggregate("matched_stress", [r for r in results if r["group"] == "stress" and r["key"] in matched]))
    write("summary.csv", totals)
    write("cases.csv", results)
    write("decisions.csv", traces)
    write("clues.csv", marks)
    print("Passed", [mode for mode in policy.MODES if qualifies(totals, mode, spec)])


if __name__ == "__main__":
    main()
