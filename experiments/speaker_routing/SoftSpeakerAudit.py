"""Replay A26 and A28 controls, compare joint message selectors, and score marks."""
import csv
from statistics import mean

from experiments.speaker_routing import SoftSpeaker as soft
from experiments.speaker_routing import ParaphraseTransfer as a28
from experiments.transfer import FreshUserTransfer as a26
from experiments.transfer.FreshUserTransfer import lp, lm, mp, a5, a10, a14, render, member_view, speaker_scores
from experiments.transfer.FreshUserAudit import audit
from experiments.transfer.FreshRecoveryStress import relocate
from experiments.speaker_routing.SpeakerFollowup import followup

DEST = a28.DEST.parent / "soft-speaker"
POLICIES = ("pair_keyword", "user_first", "enhanced", *soft.MODES)


def replay(case, data, stress, tok, encoder, selector=soft.select, trace=None):
    entries = list(lm.history_entries(case))
    pairs = a5.group(entries, "session_index")
    question = case["question"]
    original, pool = data["original"], data["pool"]
    whole = {int(k): v for k, v in data["whole"].items()}
    turns = data["logits"].copy()
    if stress:
        original, pool = relocate(original, pool)
        j = pool[-1]
        whole.update(encoder.score(question, {j: "\n".join(map(a5.clean, pairs[j]))})[0])
        if len(pairs[j]) == 2:
            docs = {f"{j}.{i}": a5.clean(e) for i, e in enumerate(pairs[j])}
            turns.update(encoder.score(question, docs)[0])
    scores = speaker_scores(pool, pairs, whole, turns, "user")
    terms = set(a5.terms(question))
    view = list(pairs)
    for j in pool:
        view[j] = [max(pairs[j], key=lambda e: len(terms.intersection(a5.terms(a10.a9.spoken([e])))))]
    keyword = a10.Pack(view, original, question, tok, "session_index")
    first = a10.Pack(member_view(pairs, pool, keyword), original, question, tok, "session_index")
    rows = dict(prior=keyword.base.copy(), pair_keyword=a14.rerank(keyword, pool, whole, None),
                user_first=a14.rerank(first, pool, scores, None))
    for r in rows.values():
        r["reader"] = tok.count(render(entries, r["ids"]))
    rows["enhanced"] = rows[followup(question)[0]]
    rows.update(selector(entries, pairs, original, pool, whole, turns, question, tok))
    if trace is not None:
        trace(entries, pairs, original, pool, whole, turns, rows)
    results, clues = audit(case, dict(rows=rows, pool=pool, original=original), tok)
    prior = set(rows["prior"]["ids"])
    role = {mp.ident(e): e.metadata["speaker"] for e in entries}
    for r in results:
        mode = r["mode"]
        added = set(rows[mode]["ids"]) - prior
        r["assistant_added"] = sum(role[i] == "assistant" for i in added)
        r["user_added"] = len(added) - r["assistant_added"]
        missing = [c for c in clues if c["speaker"] == "assistant" and not c["prior"]]
        r["assistant_missing"] = len(missing)
        r["assistant_recovered"] = sum(c[mode] for c in missing)
        r["win_vs_router"] = int(r["complete"] and not all(c["enhanced"] for c in clues))
        r["loss_vs_router"] = int(not r["complete"] and all(c["enhanced"] for c in clues))
    return [r for r in results if r["mode"] != "prior"], clues


def write(name, rows):
    with (DEST / name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def summary(group, rows, policies=POLICIES):
    for mode in policies:
        batch = [r for r in rows if r["mode"] == mode]
        totals = {k: sum(r[k] for r in batch) for k in
                  ("required", "found", "complete", "evicted", "recovered", "assistant_missing",
                   "assistant_recovered", "assistant_added", "user_added", "win_vs_router", "loss_vs_router")}
        yield dict(group=group, mode=mode, n=len(batch), **totals,
                   mean_incoming=round(mean(r["incoming"] for r in batch), 2),
                   mean_reader=round(mean(r["reader"] for r in batch), 2))


def main():
    spec = lp.read(DEST / "freeze.json")
    assert spec["policy"] == a28.fingerprint(soft) and spec["router"] == a28.fingerprint(a28.enhanced)
    samples, base = a26.cohort()
    rewrites, manifest = a28.freeze()
    tok = a5.get_provider_tokenizer()
    encoder = a26.ce.Encoder()
    results, traces, totals = [], [], []
    previous = {}
    for group, filename in (("primary", "cases.csv"), ("reserve", "assistant-reserve.csv"),
                            ("stress", "stress-cases.csv")):
        with (a26.DEST / filename).open(encoding="utf8") as f:
            for row in csv.DictReader(f):
                previous[group, row["key"], row["mode"]] = row["context"]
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
            rows, clues = replay(case, data, stress, tok, encoder)
            for r in rows:
                mode = r["mode"]
                if mode in ("pair_keyword", "user_first"):
                    if not changed:
                        expected = previous[group, key, mode]
                    elif stress:
                        expected = next(x["context"] for x in data["stress"][0] if x["mode"] == mode)
                    else:
                        expected = lm.sha(data["rows"][mode]["ids"])
                    assert r["context"] == expected, (group, key, mode)
                batch.append(dict(group=group, **r))
            traces.extend(dict(group=group, **r) for r in clues)
        results.extend(batch)
        totals.extend(summary(group, batch))
        print(group, len(keys), flush=True)
    for group, source, keys in (("matched", "primary", rewrites), ("matched_stress", "stress", rewrites)):
        totals.extend(summary(group, [r for r in results if r["group"] == source and r["key"] in keys]))
    assert len(results) == 111 * len(POLICIES)
    write("summary.csv", totals)
    write("cases.csv", results)
    write("clues.csv", traces)


if __name__ == "__main__":
    main()
