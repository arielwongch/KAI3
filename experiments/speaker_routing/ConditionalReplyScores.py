"""A45. Prepare ordinary and paraphrased assistant controls from existing caches."""
from experiments.speaker_routing import ConditionalReply as policy
from experiments.speaker_routing import SpeakerShortlistScores as a44
from experiments.speaker_routing import ParaphraseTransfer as a28
from experiments.speaker_routing.SpeakerShortlistScores import a40, a5, ce, lm, lp, relocate

DEST = a44.DEST.parent / "conditional-reply"
OUT = lp.ROOT / "instance/conditional-reply-a45"


def freeze():
    frozen = a44.freeze()
    rewrites, old = a28.freeze()
    spec = dict(base=lm.sha(frozen[-1]), rewrite=lm.sha(old), policy=a28.fingerprint(policy),
                modes=list(policy.MODES), primary="conditional", pool="original",
                thresholds=frozen[-1]["thresholds"], stretch=dict(multi=48, stress=18),
                ordinary="no loss versus user-only", model=ce.MODEL, revision=ce.REV)
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return frozen, rewrites, old, spec


def extra_cases(frozen, rewrites, old, tok):
    for case in frozen[3]:
        key = case["question_id"]
        prefix = "assistant-" if key in frozen[4]["assistant_reserve"] else ""
        data = lp.read(a44.a26.OUT / f"{prefix}{key}.json")
        assert data["identity"] == lm.sha([frozen[4], key, tok.identity, data["limit"]])
        yield "ordinary", case, data, data["original"], data["pool"]
    for key in list(rewrites)[6:]:
        case = rewrites[key]
        data = lp.read(a28.OUT / f"{key}.json")
        assert data["identity"] == lm.sha([old, key, tok.identity, data["limit"]])
        yield "rewrite", case, data, *relocate(data["original"], data["pool"])


def extra_inputs(frozen, rewrites, old, tok):
    for group, case, data, prior, pool in extra_cases(frozen, rewrites, old, tok):
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        docs = {f"p{j}": "\n".join(map(a5.clean, pairs[j])) for j in prior}
        if group == "rewrite":
            j = pool[-1]
            docs.update({f"{j}.{i}": a5.clean(e) for i,e in enumerate(pairs[j])})
        digest = lm.sha([data["identity"], group, prior, pool, docs, ce.MODEL, ce.REV])
        path = OUT / (group+"-"+case["question_id"]+".json")
        yield group, case, data, entries, pairs, prior, pool, docs, digest, path


def main():
    frozen, rewrites, old, _ = freeze()
    tok = a5.get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up", {0: "short passage"})
    for n, args in enumerate(extra_inputs(frozen, rewrites, old, tok), 1):
        case = args[1]
        docs, digest, path = args[-3:]
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        scores, windows = model.score(case["question"], docs)
        lp.save(path, dict(identity=digest, scores=scores, windows=windows))
        if n % 10 == 0:
            print(n, flush=True)


if __name__ == "__main__":
    main()
