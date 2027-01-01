"""A30 controlled replay and message-level selection traces."""
import csv
from experiments.packing import PairCost as policy
from experiments.speaker_routing import SoftSpeakerAudit as a29
from experiments.speaker_routing.SoftSpeakerAudit import a28, a26, lp, lm, mp, a5, replay, summary

DEST = a29.DEST.parent / "pair-cost"
POLICIES = ("pair_keyword", "user_first", "enhanced", *policy.MODES)


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def freeze():
    DEST.mkdir(exist_ok=True)
    spec = dict(policy=a28.fingerprint(policy), modes={k: list(v) for k, v in policy.MODES.items()},
                min_complete=35, max_evicted=2, min_recovered=16, min_each_wording=5)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return spec


def decisions(group, case, tok, entries, pairs, original, pool, whole, turns, rows):
    # Inspect only after all decisions. Report selected, evicted and available marked turns.
    gold = a5.marked_ids(case)
    positions = {mp.ident(e): n for n, e in enumerate(entries)}
    prior = set(rows["prior"]["ids"])
    pair_rank = sorted(pool, key=lambda j: -whole[j])
    scores = {mp.ident(e): whole[j] if len(pairs[j]) == 1 else turns[f"{j}.{i}"]
              for j in pool for i, e in enumerate(pairs[j])}
    order = sorted(scores, key=lambda i: -scores[i])
    for mode in POLICIES:
        ids = set(rows[mode]["ids"])
        for j in original + pool:
            for e in pairs[j]:
                i = mp.ident(e)
                if i in prior:
                    if i in ids:
                        continue
                    state = "evicted"
                elif i in ids:
                    state = "added"
                elif i in gold:
                    state = "missed"
                else:
                    continue
                yield dict(group=group, key=case["question_id"], mode=mode, state=state,
                           pair=j, position=positions[i], speaker=e.metadata["speaker"], mark=int(i in gold),
                           tokens=tok.count(e.text)+1, pair_rank=pair_rank.index(j)+1 if j in pool else "",
                           message_rank=order.index(i)+1 if i in scores else "")


def passed(totals, mode, spec):
    groups = {r["group"]: r for r in totals if r["mode"] == mode}
    return (groups["primary"]["complete"] >= spec["min_complete"]
            and groups["primary"]["evicted"] <= spec["max_evicted"]
            and groups["stress"]["assistant_recovered"] >= spec["min_recovered"]
            and all(groups[g]["assistant_recovered"] >= spec["min_each_wording"]
                    for g in ("matched_stress", "rewrite_stress")))


def main():
    spec = freeze()
    with (a29.DEST / "cases.csv").open(encoding="utf8") as f:
        previous = {(r["group"], r["key"], r["mode"]): r for r in csv.DictReader(f)}
    samples, base = a26.cohort()
    rewrites, manifest = a28.freeze()
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, totals, choices = [], [], [], []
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
            def capture(*args):
                choices.extend(decisions(group, case, tok, *args))

            rows, clues = replay(case, data, stress, tok, encoder, policy.select, capture)
            for r in rows:
                mode = r["mode"]
                if mode in ("pair_keyword", "user_first", "enhanced", "message"):
                    old = previous[group, key, "neutral" if mode == "message" else mode]
                    for field in ("context", "complete", "found", "evicted", "incoming", "reader"):
                        assert str(r[field]) == old[field], (group, key, mode, field)
                batch.append(dict(group=group, **r))
            traces.extend(dict(group=group, **r) for r in clues)
        results.extend(batch)
        totals.extend(summary(group, batch, POLICIES))
        print(group, len(keys), flush=True)
    for group, source in (("matched", "primary"), ("matched_stress", "stress")):
        totals.extend(summary(group, [r for r in results if r["group"] == source and r["key"] in rewrites], POLICIES))
    assert len(results) == 111 * len(POLICIES)
    write("summary.csv", totals)
    write("cases.csv", results)
    write("clues.csv", traces)
    write("decisions.csv", choices)
    print("Passed", [mode for mode in policy.MODES if passed(totals, mode, spec)])


if __name__ == "__main__":
    main()
