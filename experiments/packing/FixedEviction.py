"""A21. Isolate the effect of retaining original query-term sources."""
from statistics import mean

from experiments.retrieval.EvidenceCeiling import witness, DEST as A18
from experiments.transfer.TransferReplay import verified, a5, a10, render, lm, mp
import csv

DEST = A18.parent / "fixed-eviction"


class SourcePack(a10.Pack):
    def cover(self, indices):
        # Apply the original term check only to retained prior pairs.
        return super().cover([j for j in indices if j in self.original])


def stricter(pack, question, added):
    strict = SourcePack(pack.pairs, pack.original, question, pack.tok, "session_index", pack.cap)
    assert strict.base == pack.base and strict.known == pack.known
    row = strict.try_pack(added)
    if row is None:
        return strict.try_pack(()), True
    return row, False


def analyze(case, entries, pack, standard):
    requested = standard["added"]
    strict, rejected = stricter(pack, case["question"], requested)
    prior = set(pack.base["ids"])
    incoming = set(standard["ids"]) - prior
    assert len(incoming) == len(requested) <= 2 and standard["incoming"] <= 800
    assert set(strict["ids"]) - prior == (set() if rejected else incoming)
    if rejected:
        assert set(strict["ids"]) == prior
    else:
        assert strict["added"] == requested and strict["incoming"] == standard["incoming"]

    # The two decisions are frozen. Gold is used only for scoring and the bound.
    gold = a5.marked_ids(case)
    original = [{mp.ident(e) for e in pack.pairs[j]} for j in pack.original]
    assert set.union(*original) == prior
    ideal = witness(entries, original, prior & gold, incoming, pack.tok)
    assert ideal is not None
    ids, count = ideal
    assert set(ids) - prior == incoming and gold & set(ids) == gold & (prior | incoming)
    oracle = dict(ids=ids, tokens=count, incoming=standard["incoming"])
    reference = set(standard["ids"])
    rows = []
    for mode, row in (("standard", standard), ("strict", strict), ("oracle", oracle)):
        kept = set(row["ids"])
        reader = pack.tok.count(render(entries, row["ids"]))
        assert reader <= pack.cap and row["tokens"] <= pack.cap
        sources = [j for j, unit in zip(pack.original, original) if unit <= kept]
        lost = pack.known - pack.cover(sources)
        if mode == "strict":
            assert not lost
        rows.append(dict(key=case["question_id"], kind=case["question_type"], mode=mode,
            required=len(gold), found=len(gold & kept), complete=int(gold <= kept),
            won=int(gold <= kept and not gold <= reference),
            lost=int(gold <= reference and not gold <= kept),
            evicted=len((gold & prior) - kept), recovered=len((gold & kept) - prior),
            saved=len((gold & kept) - reference), dropped=len((gold & reference) - kept),
            missing_source_terms=len(lost), changed=int(kept != reference),
            rejected=len(incoming - kept), added=len(kept-prior), incoming=row["incoming"],
            raw=row["tokens"], reader=reader, context=lm.sha(row["ids"])))
    return rows


def write(name, rows):
    with (DEST / name).open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    rows = []
    for args in verified(a5.get_provider_tokenizer()):
        rows.extend(analyze(*args))
    summary = []
    for mode in ("standard", "strict", "oracle"):
        batch = [r for r in rows if r["mode"] == mode]
        assert len({r["key"] for r in batch}) == len(batch) == 42
        totals = {k: sum(r[k] for r in batch) for k in (
            "required", "found", "complete", "won", "lost", "evicted", "recovered",
            "saved", "dropped", "missing_source_terms", "changed", "rejected", "added")}
        summary.append(dict(mode=mode, **totals, mean_reader=round(mean(r["reader"] for r in batch), 2)))
    assert (summary[0]["complete"], summary[0]["found"], summary[0]["evicted"]) == (31, 54, 2)
    DEST.mkdir(exist_ok=True)
    write("summary.csv", summary)
    write("cases.csv", rows)
    for row in summary:
        print(row)


if __name__ == "__main__":
    main()
