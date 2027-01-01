"""A26 exploratory stress test. Move the top original pair to the pool."""
from experiments.transfer.FreshUserTransfer import (DEST, OUT, a5, a10, a14, ce, cohort, lm, lp, render,
                                 member_view, speaker_scores)
from experiments.transfer.FreshUserAudit import audit, write


def relocate(original, pool):
    if len(original) < 2 or set(original) & set(pool):
        raise ValueError("Need a disjoint pool and at least two prior pairs")
    return original[1:], pool + original[:1]


def challenge(case, data, tok, encoder):
    original, pool = relocate(data["original"], data["pool"])
    pairs = a5.group(lm.history_entries(case), "session_index")
    j = pool[-1]
    q = case["question"]
    whole = {int(k): v for k, v in data["whole"].items()}
    whole.update(encoder.score(q, {j: "\n".join(map(a5.clean, pairs[j]))})[0])
    turns = data["logits"].copy()
    if len(pairs[j]) == 2:
        turns.update(encoder.score(q, {f"{j}.{i}": a5.clean(e) for i, e in enumerate(pairs[j])})[0])
    user = speaker_scores(pool, pairs, whole, turns, "user")
    terms = set(a5.terms(q))
    view = list(pairs)
    for k in pool:
        view[k] = [max(pairs[k], key=lambda e: len(terms.intersection(a5.terms(a10.a9.spoken([e])))))]
    keyword = a10.Pack(view, original, q, tok, "session_index")
    first = a10.Pack(member_view(pairs, pool, keyword), original, q, tok, "session_index")
    rows = dict(prior=keyword.base.copy(), pair_keyword=a14.rerank(keyword, pool, whole, None),
                user_first=a14.rerank(first, pool, user, None))
    entries = [e for pair in pairs for e in pair]
    for row in rows.values():
        row["reader"] = tok.count(render(entries, row["ids"]))
    return audit(case, dict(rows=rows, original=original, pool=pool), tok)


def main():
    cases, manifest = cohort()
    assert manifest == lp.read(DEST / "cohort.json")
    tok = a5.get_provider_tokenizer()
    encoder = ce.Encoder()
    rows, clues = [], []
    for group in ("selected", "assistant_reserve"):
        for key in manifest[group]:
            case = cases[key]
            if case["question_type"] != "single-session-assistant":
                continue
            prefix = "" if group == "selected" else "assistant-"
            data = lp.read(OUT / f"{prefix}{key}.json")
            assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
            batch, trace = challenge(case, data, tok, encoder)
            rows.extend(dict(group=group, **r) for r in batch)
            clues.extend(dict(group=group, **r) for r in trace)
    assert len(clues) == 30 and len(rows) == 90
    write("stress-cases.csv", rows)
    write("stress-clues.csv", clues)
    for speaker in ("assistant", "user"):
        missing = [r for r in clues if r["speaker"] == speaker and not r["prior"]]
        print(speaker, len(missing), {m: sum(r[m] for r in missing) for m in manifest["arms"]})


if __name__ == "__main__":
    main()
