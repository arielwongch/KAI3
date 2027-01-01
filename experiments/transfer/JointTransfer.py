"""A41. Freeze two new LongMemEval S cohorts before computing retrieval scores."""
from collections import Counter
from time import perf_counter
from experiments.packing import JointReplacementAudit as a40
from experiments.transfer.IndependentTransfer import a5, answers, build, ce, family, gi, lm, lp

DEST = a40.DEST.parent / "joint-transfer"
OUT = lp.ROOT / "instance/joint-transfer-a41"
GROUPS = ("temporal-reasoning", "knowledge-update")
N = 20


def select(samples, excluded, n=N):
    seen = set(map(family, excluded))
    past = [s for s in samples if family(s["question_id"]) in seen]
    questions = {s["question"] for s in past}
    sessions = {i for s in past for i in s["answer_session_ids"]}
    content = set().union(*(answers(s) for s in past))
    selected, counts = [], Counter()
    for s in sorted(samples, key=lambda s: lm.sha(["a41-v1", s["question_id"]])):
        key, kind = s["question_id"], s["question_type"]
        if kind not in GROUPS or counts[kind] >= n or "_abs" in key or family(key) in seen:
            continue
        ids = set(s["answer_session_ids"])
        if not ids or ids & sessions or s["question"] in questions:
            continue
        texts = answers(s)
        if not texts or texts & content:
            continue
        selected.append(s)
        counts[kind] += 1
        questions.add(s["question"])
        seen.add(family(key))
        sessions.update(ids)
        content.update(texts)
    if len(selected) != n*len(GROUPS):
        raise ValueError(f"Insufficient independent cases: {counts}")
    return selected


def cohort():
    _, previous, spec = a40.freeze()
    assert spec == lp.read(a40.DEST / "freeze.json")
    excluded = set(previous["excluded"] + previous["selected"])
    cases = select(lp.read(lp.DATA / "longmemeval_s_cleaned.json"), excluded)
    manifest = dict(source=previous["source"], excluded=sorted(excluded),
                    selected={g: [s["question_id"] for s in cases if s["question_type"] == g] for g in GROUPS},
                    policy=spec["policy"], freeze=lm.sha(spec), model=ce.MODEL, revision=ce.REV,
                    embedding=gi.MODEL_NAME, primary="gain", controls=["three", "guard", "one"],
                    secondary="count", endpoint="paired complete evidence separately by category",
                    order="a41-v1", n=N, slots=3, incoming=800, cap=3200)
    return cases, manifest


def identity(manifest, key, tok, limit):
    return lm.sha([manifest, key, tok.identity, limit])


def main():
    cases, manifest = cohort()
    DEST.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    path = DEST / "cohort.json"
    if path.exists():
        assert lp.read(path) == manifest
    else:
        lp.save(path, manifest)
    print("Frozen", len(cases), flush=True)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up", {0: "short passage"})
    gi.encode(model, ["warm up"])
    for n, case in enumerate(cases, 1):
        key = case["question_id"]
        path = OUT / f"{key}.json"
        digest = identity(manifest, key, tok, limit)
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        data = build(case, tok, model, limit, encoder)
        pairs = a5.group(lm.history_entries(case), "session_index")
        docs = {j: "\n".join(map(a5.clean, pairs[j])) for j in data["original"]}
        middle = perf_counter()
        scores, windows = encoder.score(case["question"], docs)
        elapsed = perf_counter()-middle
        lp.save(path, dict(identity=digest, limit=limit, prior_scores=scores, windows=windows,
                           device=encoder.device, prior_seconds=elapsed, build_seconds=middle-start, **data))
        print(n, key, round(perf_counter()-start, 1), flush=True)


if __name__ == "__main__":
    main()
