"""Replay A30 and check same-pair admissions, losses and feasibility."""
import csv

from experiments.message_slots import AllowCompanions as policy
from experiments.packing import PairCostAudit as a30
from experiments.packing.PairCostAudit import a28, a26, lp, lm, a5, replay, summary, passed

DEST = a30.DEST.parent / "companions"
POLICIES = ("pair_keyword", "user_first", "enhanced", "message", "allow_both")


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def aggregate(group, batch):
    for totals in summary(group, batch, POLICIES):
        rows = [r for r in batch if r["mode"] == totals["mode"]]
        for field in ("same_pair", "win_vs_message", "loss_vs_message", "marks_saved", "marks_dropped"):
            totals[field] = sum(r[field] for r in rows)
        yield totals


def main():
    DEST.mkdir(exist_ok=True)
    spec = dict(policy=a28.fingerprint(policy), baseline=lp.read(a30.DEST / "freeze.json")["policy"],
                min_complete=35, max_evicted=2, min_recovered=16, min_each_wording=5)
    assert spec["baseline"] == a28.fingerprint(a30.policy)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    with (a30.DEST / "cases.csv").open(encoding="utf8") as f:
        previous = {(r["group"], r["key"], r["mode"]): r for r in csv.DictReader(f)}
    samples, base = a26.cohort()
    rewrites, manifest = a28.freeze()
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, totals, checks = [], [], [], []
    for group, keys in (("primary", base["selected"]), ("reserve", base["assistant_reserve"]),
                        ("stress", [k for k, s in samples.items() if s["question_type"] == "single-session-assistant"]),
                        ("rewrite", list(rewrites)), ("rewrite_stress", list(rewrites)[6:])):
        changed = group.startswith("rewrite")
        stress = group.endswith("stress")
        batch = []
        for key in keys:
            case = (rewrites if changed else samples)[key]
            prefix = "assistant-" if not changed and key in base["assistant_reserve"] else ""
            data = lp.read((a28.OUT if changed else a26.OUT) / f"{prefix}{key}.json")
            assert data["identity"] == lm.sha([manifest if changed else base, key, tok.identity, data["limit"]])
            selected = {}

            def capture(*args):
                selected.update(args[-1])
                for item in policy.companion_checks(case, tok, *args):
                    checks.append(dict(group=group, **item))

            rows, clues = replay(case, data, stress, tok, encoder, policy.select, capture)
            standard = next(r for r in rows if r["mode"] == "message")
            for r in rows:
                mode = r["mode"]
                if mode != "allow_both":
                    old = previous[group, key, mode]
                    for field in ("context", "complete", "found", "evicted", "incoming", "reader"):
                        assert str(r[field]) == old[field], (group, key, mode, field)
                batch.append(dict(group=group, **r, same_pair=int(policy.same_parent(selected[mode])),
                                  pairs=" ".join(map(str, selected[mode]["added"])),
                                  win_vs_message=int(r["complete"] > standard["complete"]),
                                  loss_vs_message=int(r["complete"] < standard["complete"]),
                                  marks_saved=sum(c[mode] and not c["message"] for c in clues),
                                  marks_dropped=sum(c["message"] and not c[mode] for c in clues)))
            traces.extend(dict(group=group, **r) for r in clues)
        results.extend(batch)
        totals.extend(aggregate(group, batch))
        print(group, len(keys), flush=True)
    for group, source in (("matched", "primary"), ("matched_stress", "stress")):
        totals.extend(aggregate(group, [r for r in results if r["group"] == source and r["key"] in rewrites]))
    assert len(results) == 111 * len(POLICIES)
    write("summary.csv", totals)
    write("cases.csv", results)
    write("clues.csv", traces)
    write("feasibility.csv", checks)
    print("Passed", passed(totals, "allow_both", spec))


if __name__ == "__main__":
    main()
