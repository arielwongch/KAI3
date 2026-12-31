"""A26 frozen fresh-history comparison of A25's two policies, offline."""
from hashlib import sha256
from time import perf_counter

from experiments.transfer.TransferContexts import lp, lm, mp, a5, a10, a14, ce, gi, family, render, DEST as A17
from experiments.speaker_routing.UserFirst import member_view, speaker_scores, DEST as A25

OUT = lp.ROOT / "instance/user-transfer-a26"
DEST = A25.parent / "fresh-user-transfer"
VERSION = "a26-v1"
QUOTAS = {"single-session-user": 7, "multi-session": 7, "single-session-preference": 5,
          "temporal-reasoning": 7, "knowledge-update": 7, "single-session-assistant": 9}


def select(samples, excluded, quotas):
    used = set(map(family, excluded))
    prior = [s for s in samples if family(s["question_id"]) in used]
    sessions = {sid for s in prior for sid in s["answer_session_ids"]}
    questions = {s["question"] for s in prior}
    unused = [s for s in samples if family(s["question_id"]) not in used]
    reserve = sorted(s["question_id"] for s in unused if "_abs" in s["question_id"])
    used.update(map(family, reserve))
    selected, extra = [], []
    for kind, quota in quotas.items():
        candidates = sorted((s for s in unused if s["question_type"] == kind),
                            key=lambda s: lm.sha([VERSION, s["question_id"]]))
        count = 0
        for s in candidates:
            key = s["question_id"]
            if family(key) in used or s["question"] in questions or sessions.intersection(s["answer_session_ids"]):
                continue
            if count >= quota and kind != "single-session-assistant":
                break
            (selected if count < quota else extra).append(key)
            used.add(family(key))
            sessions.update(s["answer_session_ids"])
            questions.add(s["question"])
            count += 1
        if count < quota:
            raise ValueError(f"Only {count} available for {kind}")
    return selected, reserve, extra


def cohort():
    source = lp.DATA / "longmemeval_s_cleaned.json"
    old = lp.read(A17 / "cohort.json")
    assert sha256(source.read_bytes()).hexdigest() == old["source"]
    samples = lp.read(source)
    excluded = set(old["excluded"] + old["selected"])
    for path in lp.DATA.glob("*ids.json"):
        excluded.update(lp.read(path))
    for path in lp.OLD.glob("*-????-????????????.json"):
        excluded.update(lp.read(path)["manifest"]["selected_ids"])
    keys, reserve, extra = select(samples, excluded, QUOTAS)
    assert len(keys) == 42 and len(reserve) == 8
    manifest = dict(version=VERSION, source=old["source"], excluded=sorted(excluded),
                    selected=keys, reserved_abstentions=reserve, assistant_reserve=extra,
                    quotas=QUOTAS, model=ce.MODEL, revision=ce.REV, embedding=gi.MODEL_NAME,
                    arms=["pair_keyword", "user_first"], slots=2, incoming=800, cap=3200,
                    advance="More complete sets and no additional prior marks lost")
    return {s["question_id"]: s for s in samples if s["question_id"] in keys + extra}, manifest


def build(case, tok, model, limit, encoder):
    entries = list(lm.history_entries(case))
    for e in entries:
        e.metadata["session"] = e.metadata["session_index"]
    q = case["question"]
    field = "session_index"
    model.max_seq_length = limit
    archive = lp.DialogueArchive(entries, tok, 2)
    pairs = archive.units
    ranks, _ = archive.rank(q)
    ranking = ranks["fusion"]
    packed, count = archive.pack(ranking, 3200)
    ids = [mp.ident(e) for e in packed]
    prior = set(ids)
    original = [j for j in ranking if mp.ident(pairs[j][0]) in prior]
    # Same mixed discovery pool as A17.
    model.max_seq_length = gi.LIMIT
    index = gi.Index(pairs, field, model)
    turn, session, _ = index.retrieve(q, set(original))
    lead = [j for j in ranking if j not in original]
    lex = [j for j in a5.search(pairs, original[:5], q, "lexical", field) if j not in original][:24]
    near = {j for i in original[:5] for j in (i-2, i-1, i+1, i+2)
            if 0 <= j < len(pairs) and j not in original and
            pairs[j][0].metadata[field] == pairs[i][0].metadata[field]}
    k = len(near.union(lex))
    pool = gi.interleave([lead[:k], turn[:k], session[:k]])[:k]
    assert len(pool) == k and prior.isdisjoint(mp.ident(e) for j in pool for e in pairs[j])
    docs = {j: "\n".join(map(a5.clean, pairs[j])) for j in pool}
    whole, _ = encoder.score(q, docs)
    turns = {f"{j}.{i}": a5.clean(e) for j in pool if len(pairs[j]) == 2
             for i, e in enumerate(pairs[j])}
    logits = encoder.score(q, turns)[0] if turns else {}
    user = speaker_scores(pool, pairs, whole, logits, "user")
    terms = set(a5.terms(q))
    view = list(pairs)
    for j in pool:
        view[j] = [max(pairs[j], key=lambda e: len(terms.intersection(a5.terms(a10.a9.spoken([e])))))]
    keyword = a10.Pack(view, original, q, tok, field)
    assert keyword.base == dict(ids=ids, tokens=count)
    first = a10.Pack(member_view(pairs, pool, keyword), original, q, tok, field)
    rows = dict(prior=keyword.base.copy())
    for name, pack, scores in (("pair_keyword", keyword, whole), ("user_first", first, user)):
        rows[name] = a14.rerank(pack, pool, scores, None)
    for row in rows.values():
        row["reader"] = tok.count(render(entries, row["ids"]))
        assert 0 < row["reader"] <= 3200 and row["tokens"] <= 3200
    return dict(pool=pool, original=original, whole=whole, logits=logits, rows=rows)


def main():
    cases, manifest = cohort()
    DEST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    path = DEST / "cohort.json"
    if path.exists():
        assert lp.read(path) == manifest
    else:
        lp.save(path, manifest)
    print("Frozen", len(cases), len(manifest["selected"]), flush=True)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up", {0: "a short passage"})
    gi.encode(model, ["warm up"])
    for i, key in enumerate(manifest["selected"]):
        path = OUT / f"{key}.json"
        digest = lm.sha([manifest, key, tok.identity, limit])
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        data = build(cases[key], tok, model, limit, encoder)
        lp.save(path, dict(identity=digest, limit=limit, **data))
        print(i+1, key, round(perf_counter()-start, 1), flush=True)


if __name__ == "__main__":
    main()
