"""A28. Freeze query rewrites and router versions, then rerun A26 retrieval."""
from experiments.FrozenSources import historical_source
from hashlib import sha256
from pathlib import Path

from experiments.speaker_routing import SpeakerRouter as original
from experiments.speaker_routing import SpeakerFollowup as enhanced
from experiments.transfer.FreshUserTransfer import lp, lm, build, cohort, a5, gi, ce
from experiments.transfer.FreshRecoveryStress import challenge

DEST = original.DEST.parent / "routing-robustness"
OUT = lp.ROOT / "instance/routing-a28"
ROUTERS = {"original": original.route, "enhanced": enhanced.followup}


def fingerprint(module):
    return historical_source(Path(module.__file__))[1]


def freeze():
    samples, base = cohort()
    assert lp.read(original.A26 / "cohort.json") == base
    rewrites = lp.read(DEST / "rewrites.json")
    keys = base["selected"][:6] + base["selected"][33:39]
    assert set(keys) == rewrites.keys() and len(keys) == 12
    queries = {k: dict(original=samples[k]["question"], rewrite=rewrites[k]) for k in keys}
    assert all(q["original"] != q["rewrite"] for q in queries.values())
    routes = {k: {v: {name: fn(q)[0] for name, fn in ROUTERS.items()}
                  for v, q in variants.items()} for k, variants in queries.items()}
    manifest = dict(version="a28-v1", source=lm.sha(base), queries=lm.sha(queries),
                    original=fingerprint(original), enhanced=fingerprint(enhanced), routes=routes)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == manifest
    else:
        lp.save(path, manifest)
    return {k: dict(samples[k], question=rewrites[k]) for k in keys}, manifest


def main():
    cases, manifest = freeze()
    OUT.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up", {0: "a short passage"})
    gi.encode(model, ["warm up"])
    for n, (key, case) in enumerate(cases.items(), 1):
        path = OUT / f"{key}.json"
        digest = lm.sha([manifest, key, tok.identity, limit])
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        data = build(case, tok, model, limit, encoder)
        stress = challenge(case, data, tok, encoder) if n > 6 else None
        lp.save(path, dict(identity=digest, limit=limit, stress=stress, **data))
        print(n, key, flush=True)


if __name__ == "__main__":
    main()
