"""Paired evidence audit on the frozen A38 cohort. No reader calls."""
from math import comb
from experiments.transfer.PairTransfer import cohort, DEST, OUT, lp, lm, a37
from experiments.message_slots.ThirdMessageAudit import evaluate, aggregate, export, a5, mp

MODES = ("three", *a37.MODES)


def paired(rows, mode):
    def index(name):
        selected = [r for r in rows if r["mode"] == name]
        by = {r["key"]: r for r in selected}
        assert selected and len(by) == len(selected)
        return by

    ref, other = index("three"), index(mode)
    assert ref.keys() == other.keys()
    delta = [other[k]["complete"] - ref[k]["complete"] for k in ref]
    wins, losses = delta.count(1), delta.count(-1)
    n = wins + losses
    p = min(1., 2 * sum(comb(n, i) for i in range(min(wins, losses)+1)) / 2**n)
    return dict(mode=mode, wins=wins, losses=losses, ties=delta.count(0),
                discordant=n, exact_two_sided=p,
                reader_delta=sum(other[k]["reader"] - ref[k]["reader"] for k in ref),
                incoming_delta=sum(other[k]["incoming"] - ref[k]["incoming"] for k in ref))


def opportunity(rows, trace):
    ref = rows[0]
    feasible = [d for d in trace if d["reason"] == "feasible"]
    assert [d for d in trace if d["three"]] == feasible[:1]
    fixed = ref["found"] - sum(d["mark"] for d in feasible[:1])
    for r in rows:
        chosen = [d for d in trace if d[r["mode"]]]
        assert len(chosen) == r["optional"] == int(bool(feasible))
        assert all(d in feasible for d in chosen)
        assert fixed + sum(d["mark"] for d in chosen) == r["found"]
        assert r["evicted"] == ref["evicted"]
    best = fixed + max((d["mark"] for d in feasible), default=0)
    return dict(key=ref["key"], feasible=len(feasible), mixed=int(len({d["mark"] for d in feasible}) > 1),
                fixed_found=fixed, best_found=best, best_complete=int(best == ref["required"]),
                control_complete=ref["complete"], blend_complete=next(r["complete"] for r in rows if r["mode"] == "blend"))


def availability(case, data, tok):
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    gold = a5.marked_ids(case)
    prior = set(data["rows"]["prior"]["ids"])
    pool = {mp.ident(e) for j in data["pool"] for e in pairs[j]}
    assert not prior & pool
    assert len({e.metadata["session_index"] for e in entries if mp.ident(e) in gold}) >= 2
    missing = gold - prior
    cost = sum(tok.count(e.text)+1 for e in entries if mp.ident(e) in missing)
    # Necessary conditions only. A feasible pack also has to meet both total caps.
    if missing - pool:
        barrier = "outside_pool"
    elif len(missing) > 3:
        barrier = "slots"
    elif cost > 800:
        barrier = "incoming"
    else:
        barrier = "none_identified"
    return dict(required=len(gold), prior_found=len(gold & prior), missing=len(missing),
                outside_pool=len(missing - pool), cost=cost, barrier=barrier)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "multi-cohort.json")
    tok = a5.get_provider_tokenizer()
    results, traces, limits = [], [], []
    for n, case in enumerate(cases, 1):
        key = case["question_id"]
        data = lp.read(OUT / f"multi-{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        rows, trace = evaluate("multi", case, data, None, tok, None, a37)
        assert [r["mode"] for r in rows] == list(MODES)
        limit = dict(**opportunity(rows, trace), **availability(case, data, tok))
        assert not limit["best_complete"] or limit["barrier"] == "none_identified"
        results.extend(rows)
        traces.extend(trace)
        limits.append(limit)
        if n % 10 == 0:
            print(n, flush=True)
    summary = list(aggregate("multi", results, MODES))
    comparisons = [paired(results, mode) for mode in a37.MODES]
    for name, rows in (("summary", summary), ("cases", results), ("decisions", traces),
                       ("opportunities", limits), ("paired", comparisons)):
        export(name + ".csv", rows, DEST)
    print(comparisons)


if __name__ == "__main__":
    main()

