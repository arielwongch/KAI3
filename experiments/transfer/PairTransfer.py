"""A38. Freeze all remaining eligible LongMemEval S multi-session histories."""
from experiments.transfer import IndependentTransfer as a33
from experiments.ranking import PairContext as a37
from experiments.message_slots.ThirdMessageAudit import a35, a34, SOURCE, lp, lm

DEST = SOURCE.parent / "pair-transfer"
OUT = lp.ROOT / "instance/pair-transfer-a38"


def cohort():
    _, previous = a33.cohort()
    assert previous == lp.read(a33.DEST / "multi-cohort.json")
    samples = lp.read(lp.DATA / "longmemeval_s_cleaned.json")
    excluded = set(previous["excluded"] + previous["selected"])
    chosen = a33.select(samples, excluded, n=None)
    if not chosen:
        raise ValueError("No eligible multi-session questions remain")
    indexed = {s["question_id"]: s for s in samples}
    hashes = {m.__name__: a33.fingerprint(m) for m in (a34.policy, a35, a37)}
    for m, directory in ((a34.policy, a34.DEST), (a35, SOURCE), (a37, SOURCE.parent / "pair-context")):
        assert hashes[m.__name__] == lp.read(directory / "freeze.json")["policy"]
    manifest = dict(source=previous["source"], excluded=sorted(excluded), selected=chosen,
                    policies=hashes, control="three", primary="blend", secondary=["guarded_blend", "pair"],
                    endpoint="paired complete evidence", model=previous["model"], revision=previous["revision"],
                    selection="A33 deterministic order, all remaining eligible multi-session histories")
    return [indexed[k] for k in chosen], manifest


if __name__ == "__main__":
    a33.prepare(*cohort(), "multi", dest=DEST, out=OUT)

