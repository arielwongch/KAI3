"""Offline paired replay against all 203 saved A34 contexts."""
import csv
from statistics import mean
from experiments.message_slots import AdaptiveSlots as policy
from experiments.message_slots.SlotCeiling import DEST, write, a34, lm, mp, a5, render
from experiments.message_slots.SecondSlotAudit import a28, a26, lp

MODES = ("pool_reply", *policy.MODES)


def evaluate(group, case, data, link, tok, encoder):
    selected, trace, info = {}, [], {}
    key = case["question_id"]

    def capture(entries, pairs, original, pool, whole, turns, rows):
        args = entries, pairs, original, pool, whole, turns, rows["user_first"]
        control = a34.policy.select(*args, case["question"], tok)[0]["pool_reply"]
        rows["pool_reply"] = control
        variants, decisions = policy.extend(*args, control, tok)
        selected.update(pool_reply=control, **variants)
        trace.extend(dict(group=group, key=key, **d) for d in decisions)
        info.update(entries=entries, pool={mp.ident(e) for j in pool for e in pairs[j]},
                    prior=set(rows["prior"]["ids"]), first=set(rows["user_first"]["ids"]))

    stress = group in ("stress", "rewrite_stress", "sgd_stress", "targeted")
    a34.replay(case, data, stress, tok, encoder, lambda *args: {}, capture)
    entries, prior = info["entries"], info["prior"]
    lookup = {mp.ident(e): e for e in entries}
    users = {i for i, e in lookup.items() if e.metadata["speaker"] == "user"}
    gold = a5.marked_ids(case)
    missing = gold - prior - users
    if link:
        session = case["haystack_session_ids"].index(case["answer_session_ids"][0])
        anchor = [i for i, e in lookup.items() if e.metadata["session_index"] == session][link["offer"]]
    results = []
    base = previous = set(selected["pool_reply"]["ids"])
    for mode, limit in zip(MODES, (2, 3, 3, 4)):
        row = selected[mode]
        ids = set(row["ids"])
        new = ids - prior
        assert previous <= ids and ids - base <= users - prior
        assert new <= info["pool"] and len(new) <= limit
        assert row["ids"] == [i for i in lookup if i in ids]
        assert sum(tok.count(lookup[i].text)+1 for i in new) == row["incoming"] <= 800
        assert tok.count("\n\n".join(lookup[i].text for i in row["ids"])) == row["tokens"] <= 3200
        assert tok.count(render(entries, row["ids"])) == row["reader"] <= 3200
        results.append(dict(group=group, key=key, mode=mode, required=len(gold), found=len(ids & gold),
                            complete=int(gold <= ids), evicted=len((prior & gold)-ids),
                            displaced=len((info["first"] & gold & users)-prior-ids),
                            assistant_missing=len(missing), assistant_recovered=len(missing & ids),
                            linked=int(gold <= ids and anchor in ids) if link else "",
                            changed=int(base != ids), extra=len(ids-base), gained=len((ids-base) & gold),
                            incoming=row["incoming"], reader=row["reader"], context=lm.sha(row["ids"])))
        previous = ids
    return results, trace


def aggregate(group, batch):
    for mode in MODES:
        rows = [r for r in batch if r["mode"] == mode]
        fields = "required found complete evicted displaced assistant_missing assistant_recovered changed extra gained"
        yield dict(group=group, mode=mode, n=len(rows),
                   **{k: sum(r[k] for r in rows) for k in fields.split()},
                   linked=sum(r["linked"] for r in rows) if rows[0]["linked"] != "" else "",
                   **{k: round(mean(r[k] for r in rows), 2) for k in ("incoming", "reader")})


def main():
    DEST.mkdir(exist_ok=True)
    spec = dict(lp.read(a34.DEST / "freeze.json"), policy=a28.fingerprint(policy), modes=list(policy.MODES))
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    with (a34.DEST / "cases.csv").open(encoding="utf8") as f:
        controls = {(r["group"], r["key"]): r for r in csv.DictReader(f) if r["mode"] == "pool_reply"}
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, totals = [], [], []
    for n, args in enumerate(a34.inputs(tok), 1):
        rows, decisions = evaluate(*args, tok, encoder)
        r = rows[0]
        old = controls.pop((r["group"], r["key"]))
        for k in ("context", "complete", "found", "incoming", "reader", "evicted", "linked", "displaced"):
            assert str(r[k]) == old[k], (r["key"], k)
        results.extend(rows)
        traces.extend(decisions)
        if n % 25 == 0:
            print(n, flush=True)
    assert not controls and len(results) == 203 * len(MODES)
    for group in dict.fromkeys(r["group"] for r in results):
        totals.extend(aggregate(group, [r for r in results if r["group"] == group]))
    matched = set(lp.read(a28.DEST / "rewrites.json"))
    totals.extend(aggregate("matched_stress", [r for r in results if r["group"] == "stress" and r["key"] in matched]))
    write("summary.csv", totals)
    write("cases.csv", results)
    write("decisions.csv", traces)
    print("Passed", [m for m in MODES if a34.qualifies(totals, m, spec)])


if __name__ == "__main__":
    main()

