"""A42. Matched user shortlists from the A41 pool or a fixed-size neighbor pool."""
from time import perf_counter
from experiments.transfer.JointTransfer import a40, a5, ce, cohort, identity, lp, lm, DEST as SOURCE, OUT as CACHE
from experiments.message_slots.ThirdMessageAudit import mp

DEST = SOURCE.parent / "wider-proposals"
OUT = lp.ROOT / "instance/wider-proposals-a42"
MODES = {"original4": (False, 4), "original8": (False, 8),
         "neighbor4": (True, 4), "neighbor8": (True, 8)}


def neighbors(pairs, original, pool):
    """Reserve the final quarter for nearby unseen pairs. Match speaker layouts."""
    anchors = [j for ab in zip(original[:5], pool[:5]) for j in ab]
    anchors += original[len(pool):5] + pool[len(original):5]
    used = set(original + pool)
    result = list(pool)
    slots = list(range(len(pool)-1, len(pool)-1-len(pool)//4, -1))

    def roles(j):
        return tuple(e.metadata["speaker"] for e in pairs[j])

    for delta in (-1, 1, -2, 2):
        for anchor in anchors:
            j = anchor + delta
            if j in used or not 0 <= j < len(pairs):
                continue
            if pairs[j][0].metadata["session_index"] != pairs[anchor][0].metadata["session_index"]:
                continue
            slot = next((i for i in slots if roles(pool[i]) == roles(j)), None)
            if slot is not None:
                used.add(j)
                result[slot] = j
                slots.remove(slot)
    return result


def inputs(cases, manifest, tok):
    for case in cases:
        key = case["question_id"]
        data = lp.read(CACHE / f"{key}.json")
        assert data["identity"] == identity(manifest, key, tok, data["limit"])
        entries = list(lm.history_entries(case))
        pairs = a5.group(entries, "session_index")
        pool = data["pool"]
        alt = neighbors(pairs, data["original"], pool)
        assert len(set(alt)) == len(pool) and not set(alt).intersection(data["original"])
        docs = {f"{j}.{i}": a5.clean(e) for j in alt if j not in pool
                for i, e in enumerate(pairs[j]) if e.metadata["speaker"] == "user"}
        digest = lm.sha([data["identity"], alt, docs, ce.MODEL, ce.REV])
        yield case, data, entries, pairs, alt, docs, digest


def verified():
    cases, manifest = cohort()
    assert manifest == lp.read(SOURCE / "cohort.json")
    return cases, manifest


def main():
    cases, manifest = verified()
    tok = a5.get_provider_tokenizer()
    OUT.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up", {0: "short passage"})
    for n, (case, data, entries, pairs, alt, docs, digest) in enumerate(inputs(cases, manifest, tok), 1):
        path = OUT / (case["question_id"] + ".json")
        if path.exists():
            assert lp.read(path)["identity"] == digest
            continue
        start = perf_counter()
        scores, windows = model.score(case["question"], docs) if docs else ({}, 0)
        lp.save(path, dict(identity=digest, scores=scores, windows=windows, seconds=perf_counter()-start))
        if n % 10 == 0:
            print(n, flush=True)


if __name__ == "__main__":
    main()
