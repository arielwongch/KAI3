"""A46. Rebuild retrieval from scratch on fixed, manually rewritten questions."""
import json
from hashlib import sha256
from time import perf_counter
from experiments.speaker_routing.ConditionalReplyScores import a5, ce, lm, lp
from experiments.speaker_routing import ConditionalReplyScores as a45
from experiments.transfer.IndependentTransfer import build, gi

DEST = a45.DEST.parent / "indirect-wording"
OUT = lp.ROOT / "instance/indirect-wording-a46"


def select(keys, n=12):
    return sorted(keys, key=lambda k: sha256(("a46-v1:"+k).encode()).hexdigest())[:n]


def freeze():
    frozen, old, _, spec = a45.freeze()
    assert spec == lp.read(a45.DEST / "freeze.json")
    assistants = {s["question_id"]:s for s in frozen[3] if s["question_id"] not in old}
    personal = {s["question_id"]:s for s in frozen[1][0]}
    rewrites = json.loads((DEST / "rewrites.json").read_text(encoding="utf-8-sig"))
    groups = dict(assistant=select(assistants), personal=select(personal))
    keys = groups["assistant"] + groups["personal"]
    assert len(set(keys)) == 24 and set(keys) == set(rewrites)
    originals = {**assistants, **personal}
    assert all(rewrites[k].strip() and rewrites[k] != originals[k]["question"] for k in keys)
    manifest = dict(base=lm.sha(spec), policy=spec["policy"], groups=groups,
                    queries=lm.sha([[k, originals[k]["question"], rewrites[k]] for k in keys]),
                    model=ce.MODEL, revision=ce.REV, embedding=gi.MODEL_NAME,
                    order="sha256(a46-v1:ID)", primary="conditional", controls=["user","mixed"])
    path = DEST/"freeze.json"
    if path.exists():
        assert lp.read(path) == manifest
    else:
        lp.save(path, manifest)
    return {k:dict(originals[k], question=rewrites[k]) for k in keys}, manifest


def main():
    cases, manifest = freeze()
    OUT.mkdir(exist_ok=True)
    print("Frozen", len(cases), flush=True)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up", {0:"short passage"})
    gi.encode(model, ["warm up"])
    for n, (key, case) in enumerate(cases.items(), 1):
        start = perf_counter()
        path = OUT / (key+".json")
        digest = lm.sha([manifest, key, tok.identity, limit])
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        data = build(case, tok, model, limit, encoder)
        pairs = a5.group(lm.history_entries(case), "session_index")
        docs = {f"p{j}": "\n".join(map(a5.clean, pairs[j])) for j in data["original"]}
        if key in manifest["groups"]["assistant"]:
            j = data["original"][0]
            docs.update({f"{j}.{i}": a5.clean(e) for i,e in enumerate(pairs[j])})
        extra = encoder.score(case["question"], docs)[0]
        lp.save(path, dict(identity=digest, limit=limit, extra=extra, **data))
        print(n, key, round(perf_counter()-start, 1), flush=True)


if __name__ == "__main__":
    main()
