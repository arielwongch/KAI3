"""A44. Reuse A43 and A26 scores. Cache only missing documents locally."""
from time import perf_counter
from experiments.ranking import ContextualPairsScores as a43
from experiments.transfer import FreshUserTransfer as a26
from experiments.speaker_routing import SpeakerShortlists as policy
from experiments.ranking.ContextualPairsScores import a40, a5, ce, lp, lm, pools
from experiments.transfer.FreshRecoveryStress import relocate

DEST = a43.DEST.parent / "speaker-shortlists"
OUT = lp.ROOT / "instance/speaker-shortlists-a44"


def freeze():
    transfer, multi, parent = a43.freeze()
    samples, manifest = a26.cohort()
    assert manifest == lp.read(a26.DEST / "cohort.json")
    stress = [case for case in samples.values() if case["question_type"] == "single-session-assistant"]
    assert len(stress) == 30
    spec = dict(parent=lm.sha(parent), stress=lm.sha(manifest), policy=a40.a33.fingerprint(policy),
                rules=list(policy.RULES), pools=["original", "neighbor"], width=8,
                primary="neighbor_reserved", stress_sensitivity="relocate after neighbor substitution",
                thresholds={"temporal-reasoning":18, "knowledge-update":20, "multi-session":47,
                            "stress":17}, model=ce.MODEL, revision=ce.REV)
    DEST.mkdir(exist_ok=True)
    path = DEST / "freeze.json"
    if path.exists():
        assert lp.read(path) == spec
    else:
        lp.save(path, spec)
    return transfer, multi, parent, stress, manifest, spec


def histories(frozen, tok):
    transfer, multi, parent, stress, manifest, _ = frozen
    for case in stress:
        key = case["question_id"]
        prefix = "assistant-" if key in manifest["assistant_reserve"] else ""
        data = lp.read(a26.OUT / f"{prefix}{key}.json")
        assert data["identity"] == lm.sha([manifest, key, tok.identity, data["limit"]])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        prior, pool = relocate(data["original"], data["pool"])
        alt = pools.neighbors(pairs, prior, pool)
        before = pools.neighbors(pairs, data["original"], data["pool"])
        _, late = relocate(data["original"], before)
        yield "stress", case, data, entries, pairs, prior, dict(original=pool, neighbor=alt, late=late), {}
    for case, data, entries, pairs, alt, cached, unseen in a43.histories(transfer, multi, tok):
        old = lp.read(a43.OUT / (case["question_id"]+".json"))
        extra = old["extra"]
        if unseen:
            assert unseen.keys() == extra.keys()
        else:
            assert cached == extra
        users = a43.shortlist(data, pairs, alt, extra)
        docs = a43.policy.passages(entries, a43.policy.links(entries, users), a5.clean)
        assert old["identity"] == a43.identity(parent, data, alt, extra, docs)
        yield (case["question_type"], case, data, entries, pairs, data["original"],
               dict(original=data["pool"], neighbor=alt), extra)


def missing(item):
    group, case, data, _, pairs, prior, variants, extra = item
    docs = {}
    if group == "stress":
        docs.update({f"p{j}": "\n".join(map(a5.clean, pairs[j])) for j in prior})
    for pool in variants.values():
        assert len(set(pool)) == len(variants["original"]) == len(pool)
        assert set(prior).isdisjoint(pool)
        for j in pool:
            if j in data["pool"]:
                continue
            for i, e in enumerate(pairs[j]):
                tag = f"{j}.{i}"
                if tag not in extra:
                    docs[tag] = a5.clean(e)
    digest = lm.sha([data["identity"], case["question_id"], variants, extra, docs, ce.MODEL, ce.REV])
    return docs, digest


def main():
    frozen = freeze()
    tok = a5.get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    encoder = ce.Encoder()
    encoder.score("warm up", {0:"short passage"})
    for n, item in enumerate(histories(frozen, tok), 1):
        case = item[1]
        path = OUT / (case["question_id"]+".json")
        docs, digest = missing(item)
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        scores, windows = encoder.score(case["question"], docs) if docs else ({}, 0)
        lp.save(path, dict(identity=digest, scores=scores, windows=windows, seconds=perf_counter()-start))
        if n % 20 == 0:
            print(n, flush=True)


if __name__ == "__main__":
    main()
