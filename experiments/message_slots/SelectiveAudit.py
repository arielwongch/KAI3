"""A32. Measure companion replacements and separate incoming from prior losses."""
import csv

from experiments.message_slots import SelectiveCompanion as policy
from experiments.message_slots import CompanionAudit as a31
from experiments.packing.PairCostAudit import a28, a26, lp, lm, a5, replay, summary, passed

DEST = a31.DEST.parent / "selective-companion"
POLICIES = ("pair_keyword", "user_first", "enhanced", "message", "allow_both", "unguarded", "guarded")


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def aggregate(group, batch):
    for totals in summary(group, batch, POLICIES):
        rows = [r for r in batch if r["mode"] == totals["mode"]]
        for field in ("replaced", "wins", "losses", "user_clues_displaced", "prior_clues_displaced", "new_assistant_clues"):
            totals[field] = sum(r[field] for r in rows)
        yield totals


def main():
    DEST.mkdir(exist_ok=True)
    spec = dict(policy=a28.fingerprint(policy), baseline=lp.read(a31.DEST / "freeze.json")["policy"],
                min_complete=35, max_evicted=2, min_recovered=16, min_each_wording=5)
    assert spec["baseline"] == a28.fingerprint(a31.policy)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    with (a31.DEST / "cases.csv").open(encoding="utf8") as f:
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

            def capture(entries, pairs, original, pool, whole, turns, rows):
                variants, reason = policy.replace(entries, pairs, original, pool, whole, turns,
                                                  rows["user_first"], case["question"], tok)
                rows.update(variants)
                selected.update(rows)
                checks.append(dict(group=group, key=key, decision=reason,
                                   before=rows["user_first"]["evicted"],
                                   proposed=rows["unguarded"]["evicted"],
                                   after=rows["guarded"]["evicted"]))

            rows, clues = replay(case, data, stress, tok, encoder, a31.policy.select, capture)
            base_row = next(r for r in rows if r["mode"] == "user_first")
            for r in rows:
                mode = r["mode"]
                if mode in a31.POLICIES:
                    old = previous[group, key, mode]
                    for field in ("context", "complete", "found", "evicted", "incoming", "reader"):
                        assert str(r[field]) == old[field], (group, key, mode, field)
                else:
                    assert selected[mode]["evicted"] <= selected["user_first"]["evicted"] or mode == "unguarded"
                    assert r["context"] == base_row["context"] or a31.policy.same_parent(selected[mode])
                lost = [c for c in clues if c["user_first"] and not c[mode]]
                batch.append(dict(group=group, **r, decision=checks[-1]["decision"],
                                  replaced=int(r["context"] != base_row["context"]),
                                  pairs=" ".join(map(str, selected[mode]["added"])),
                                  wins=int(r["complete"] > base_row["complete"]),
                                  losses=int(r["complete"] < base_row["complete"]),
                                  user_clues_displaced=sum(not c["prior"] and c["speaker"] == "user" for c in lost),
                                  prior_clues_displaced=sum(c["prior"] for c in lost),
                                  new_assistant_clues=sum(c["speaker"] == "assistant" and c[mode]
                                                          and not c["user_first"] for c in clues)))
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
    write("decisions.csv", checks)
    print("Passed", [m for m in ("unguarded", "guarded") if passed(totals, m, spec)])


if __name__ == "__main__":
    main()
