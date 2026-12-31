"""Cache incremental prior-pair relevance costs for A39 on the A38 histories."""
from time import perf_counter
from experiments.packing import Replacement as policy
from experiments.transfer import PairTransfer as source
from experiments.transfer.PairTransfer import a33, lp, lm
from experiments.transfer.IndependentTransfer import ce, a5

DEST = source.DEST.parent / "replacement"
OUT = lp.ROOT / "instance/replacement-a39"


def freeze():
    cases, manifest = source.cohort()
    assert manifest == lp.read(source.DEST / "multi-cohort.json")
    spec = dict(source=lm.sha(manifest), policy=a33.fingerprint(policy), modes=list(policy.MODES),
                primary="guard", min_complete=42, min_found=132, max_evicted=6,
                model=ce.MODEL, revision=ce.REV)
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return cases, manifest, spec


def inputs(cases, manifest, tok):
    for case in cases:
        key = case["question_id"]
        data = lp.read(source.OUT / f"multi-{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        docs = {j: "\n".join(map(a5.clean, pairs[j])) for j in data["original"]}
        digest = lm.sha([data["identity"], ce.MODEL, ce.REV, case["question"], list(docs.items())])
        yield case, data, entries, pairs, docs, digest


def main():
    cases, manifest, _ = freeze()
    tok = a5.get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up", {0: "short passage"})
    for n, (case, data, entries, pairs, docs, digest) in enumerate(inputs(cases, manifest, tok), 1):
        path = OUT / (case["question_id"] + ".json")
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        scores, windows = model.score(case["question"], docs)
        elapsed = perf_counter()-start
        lp.save(path, dict(identity=digest, scores=scores, windows=windows,
                           seconds=elapsed, device=model.device))
        if n % 8 == 0:
            print(n, flush=True)


if __name__ == "__main__":
    main()
