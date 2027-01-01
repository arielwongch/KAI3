"""A33. Hold out twenty previously unused multi-session question families."""
from hashlib import sha256

from experiments.message_slots import SelectiveCompanion as policy
from experiments.message_slots.SelectiveAudit import DEST as A32
from experiments.transfer.FreshUserTransfer import DEST as A26, lp, lm, family, build, a5, ce, gi
from experiments.transfer.FreshUserAudit import answers
from experiments.speaker_routing.ParaphraseTransfer import fingerprint

DEST = A32.parent / "independent-validation"
OUT = lp.ROOT / "instance/independent-a33"


def select(samples, excluded, n=20):
    seen = set(map(family, excluded))
    past = [s for s in samples if family(s["question_id"]) in seen]
    questions = {s["question"] for s in past}
    used = {sid for s in past for sid in s["answer_session_ids"]}
    content = set().union(*(answers(s) for s in past))
    chosen = []
    for s in sorted(samples, key=lambda s: lm.sha(["a33-v1", s["question_id"]])):
        key = s["question_id"]
        if s["question_type"] != "multi-session" or "_abs" in key or family(key) in seen:
            continue
        ids = set(s["answer_session_ids"])
        if len(ids) < 2 or ids & used or s["question"] in questions:
            continue
        texts = answers(s)
        if len(texts) < 2 or texts & content:
            continue
        chosen.append(key)
        seen.add(family(key))
        questions.add(s["question"])
        used.update(ids)
        content.update(texts)
        if len(chosen) == n:
            return chosen
    if n is None:
        return chosen
    raise ValueError(f"Only {len(chosen)} eligible histories")


def cohort():
    old = lp.read(A26 / "cohort.json")
    source = lp.DATA / "longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == old["source"]
    samples = lp.read(source)
    excluded = set(old["excluded"] + old["selected"] + old["assistant_reserve"] + old["reserved_abstentions"])
    for path in lp.DATA.glob("*ids.json"):
        excluded.update(lp.read(path))
    for path in lp.OLD.glob("*-????-????????????.json"):
        excluded.update(lp.read(path)["manifest"]["selected_ids"])
    chosen = select(samples, excluded)
    indexed = {s["question_id"]: s for s in samples}
    assert fingerprint(policy) == lp.read(A32 / "freeze.json")["policy"]
    manifest = dict(source=old["source"], policy=fingerprint(policy), excluded=sorted(excluded),
                    selected=chosen, primary="guarded", model=ce.MODEL, revision=ce.REV)
    return [indexed[k] for k in chosen], manifest


def prepare(cases, manifest, name, dest=DEST, out=OUT):
    dest.mkdir(exist_ok=True)
    out.mkdir(exist_ok=True)
    path = dest / f"{name}-cohort.json"
    if path.exists():
        assert lp.read(path) == manifest
    else:
        lp.save(path, manifest)
    print("Frozen", name, len(cases), flush=True)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up", {0: "a short passage"})
    gi.encode(model, ["warm up"])
    for n, case in enumerate(cases, 1):
        key = case["question_id"]
        path = out / f"{name}-{key}.json"
        digest = lm.sha([manifest, key, tok.identity, limit])
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        data = build(case, tok, model, limit, encoder)
        lp.save(path, dict(identity=digest, limit=limit, **data))
        print(n, key, flush=True)


if __name__ == "__main__":
    prepare(*cohort(), "multi")
