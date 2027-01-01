"""Offline paired replay against all 203 saved A35 contexts."""
import csv
from statistics import mean
from experiments.message_slots import AdaptiveSlots as a35
from experiments.message_slots import ThirdMessage as policy
from experiments.message_slots.SlotCeiling import DEST, a34, lm, mp, a5, render
from experiments.message_slots.SecondSlotAudit import a28, a26, lp

SOURCE = DEST
DEST = SOURCE.parent / "third-message"
MODES = ("three", *policy.MODES)


def export(name, rows, dest=DEST):
    with (dest / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(group, case, data, link, tok, encoder, selector=policy):
    selected, trace, info = {}, [], {}
    key = case["question_id"]

    def capture(entries, pairs, original, pool, whole, turns, rows):
        args = entries, pairs, original, pool, whole, turns, rows["user_first"]
        control = a34.policy.select(*args, case["question"], tok)[0]["pool_reply"]
        rows["pool_reply"] = control
        old, _ = a35.extend(*args, control, tok)
        variants, decisions = selector.select(*args, old["restore"], case["question"], tok)
        selected.update(three=old["three"], **variants)
        info.update(fixed=set(old["restore"]["ids"]), base=set(control["ids"]))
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
    base = info["base"]
    ref = set(selected["three"]["ids"])
    for d in trace:
        i = mp.ident(entries[d["position"]])
        d.update(mark=int(i in gold), three=int(i in ref))
    for mode in ("three", *selector.MODES):
        row = selected[mode]
        ids = set(row["ids"])
        new = ids - prior
        assert base <= info['fixed'] <= ids and ids - base <= users - prior
        assert new <= info["pool"] and len(new) <= 3
        assert row["ids"] == [i for i in lookup if i in ids]
        assert sum(tok.count(lookup[i].text)+1 for i in new) == row["incoming"] <= 800
        assert tok.count("\n\n".join(lookup[i].text for i in row["ids"])) == row["tokens"] <= 3200
        assert tok.count(render(entries, row["ids"])) == row["reader"] <= 3200
        results.append(dict(group=group, key=key, mode=mode, required=len(gold), found=len(ids & gold),
                            complete=int(gold <= ids), evicted=len((prior & gold)-ids),
                            displaced=len((info["first"] & gold & users)-prior-ids),
                            assistant_missing=len(missing), assistant_recovered=len(missing & ids),
                            linked=int(gold <= ids and anchor in ids) if link else "",
                            changed=int(ref != ids), optional=len(ids-info["fixed"]),
                            gained=len((ids-ref) & gold), lost=len((ref-ids) & gold),
                            incoming=row["incoming"], reader=row["reader"], context=lm.sha(row["ids"])))
    return results, trace


def aggregate(group, batch, modes=MODES):
    for mode in modes:
        rows = [r for r in batch if r["mode"] == mode]
        fields = "required found complete evicted displaced assistant_missing assistant_recovered changed optional gained lost"
        yield dict(group=group, mode=mode, n=len(rows),
                   **{k: sum(r[k] for r in rows) for k in fields.split()},
                   linked=sum(r["linked"] for r in rows) if rows[0]["linked"] != "" else "",
                   **{k: round(mean(r[k] for r in rows), 2) for k in ("incoming", "reader")})


def main(selector=policy, dest=DEST):
    modes = ("three", *selector.MODES)
    dest.mkdir(exist_ok=True)
    spec = dict(lp.read(SOURCE / "freeze.json"), policy=a28.fingerprint(selector),
                modes=list(selector.MODES), min_multi=13, min_primary_marks=59,
                min_recovered=17, min_each_wording=6)
    path = dest / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    with (SOURCE / "cases.csv").open(encoding="utf8") as f:
        controls = {(r["group"], r["key"]): r for r in csv.DictReader(f) if r["mode"] == "three"}
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, totals = [], [], []
    for n, args in enumerate(a34.inputs(tok), 1):
        rows, decisions = evaluate(*args, tok, encoder, selector)
        r = rows[0]
        old = controls.pop((r["group"], r["key"]))
        for k in ("context", "complete", "found", "incoming", "reader", "evicted", "linked", "displaced"):
            assert str(r[k]) == old[k], (r["key"], k)
        results.extend(rows)
        traces.extend(decisions)
        if n % 25 == 0:
            print(n, flush=True)
    assert not controls and len(results) == 203 * len(modes)
    for group in dict.fromkeys(r["group"] for r in results):
        totals.extend(aggregate(group, [r for r in results if r["group"] == group], modes))
    matched = set(lp.read(a28.DEST / "rewrites.json"))
    totals.extend(aggregate("matched_stress", [r for r in results if r["group"] == "stress" and r["key"] in matched], modes))
    export("summary.csv", totals, dest)
    export("cases.csv", results, dest)
    export("decisions.csv", traces, dest)
    print("Passed", [m for m in modes if a34.qualifies(totals, m, spec)
                     and next(r["found"] for r in totals if r["group"] == "primary" and r["mode"] == m)
                     >= spec["min_primary_marks"]])


if __name__ == "__main__":
    main()

