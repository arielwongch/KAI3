"""A43 scores for the original A42 transfer cohorts and A38 multi-session replay."""
from time import perf_counter
from experiments.ranking import ContextualPairs as policy
from experiments.evidence_selection import WiderProposalsAudit as a42
from experiments.packing import ReplacementScores as a39
from experiments.evidence_selection.WiderProposals import a40, a5, ce, lp, lm
from experiments.evidence_selection.WiderProposalsAudit import pools, search

DEST = a42.DEST.parent / "contextual-pairs"
OUT = lp.ROOT / "instance/contextual-pairs-a43"


def freeze():
    cases, manifest = a42.freeze()
    multi, prior, spec = a39.freeze()
    frozen = dict(base=lm.sha(lp.read(a42.DEST / "freeze.json")), multi=lm.sha(spec),
                  policy=a40.a33.fingerprint(policy), model=ce.MODEL, revision=ce.REV,
                  modes=list(policy.MODES), primary="joint", control="neighbor8",
                  radius=policy.RADIUS, bonus=policy.BONUS, min_temporal=19,
                  min_updates=20, max_prior_lost=0)
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == frozen
    else:
        lp.save(path, frozen)
    return (cases, manifest), (multi, prior), frozen


def histories(transfer, multi, tok):
    for case, data, entries, pairs, alt, docs, digest in pools.inputs(*transfer, tok):
        cached = lp.read(pools.OUT / (case["question_id"]+".json"))
        assert cached["identity"] == digest and cached["scores"].keys() == docs.keys()
        yield case, data, entries, pairs, alt, cached["scores"], {}
    for case, data, entries, pairs, _, digest in a39.inputs(*multi, tok):
        saved = lp.read(a39.OUT / (case["question_id"]+".json"))
        assert saved["identity"] == digest
        data = dict(data, prior_scores=saved["scores"])
        alt = pools.neighbors(pairs, data["original"], data["pool"])
        docs = {f"{j}.{i}": a5.clean(e) for j in alt if j not in data["pool"]
                for i, e in enumerate(pairs[j]) if e.metadata["speaker"] == "user"}
        yield case, data, entries, pairs, alt, {}, docs


def shortlist(data, pairs, alt, extra):
    whole = {int(k): v for k, v in data["whole"].items()}
    order = search.users(pairs, alt, whole, {**data["logits"], **extra})
    assert len(order) >= 8
    return dict(list(order.items())[:8])


def identity(frozen, data, alt, extra, docs):
    return lm.sha([frozen, data["identity"], data["prior_scores"], alt, extra, docs])


def main():
    transfer, multi, frozen = freeze()
    tok = a5.get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up", {0: "short passage"})
    for n, item in enumerate(histories(transfer, multi, tok), 1):
        case, data, entries, pairs, alt, extra, unseen = item
        path = OUT / (case["question_id"]+".json")
        if path.exists():
            extra = lp.read(path)["extra"]
        elif unseen:
            extra = model.score(case["question"], unseen)[0]
        if unseen:
            assert extra.keys() == unseen.keys()
        scores = shortlist(data, pairs, alt, extra)
        edges = policy.links(entries, scores)
        docs = policy.passages(entries, edges, a5.clean)
        digest = identity(frozen, data, alt, extra, docs)
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        logits, windows = model.score(case["question"], docs) if docs else ({}, 0)
        elapsed = perf_counter()-start if docs else 0.
        lp.save(path, dict(identity=digest, extra=extra, scores=logits, windows=windows,
                           seconds=elapsed, device=model.device))
        if n % 10 == 0:
            print(n, flush=True)


if __name__ == "__main__":
    main()
