"""Locate D4 evidence misses and check label-aware recovery at a fixed budget."""
import csv
from pathlib import Path
import sys
from types import SimpleNamespace

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from experiments.packing import QualifierReplay as q

DEST = q.archive.ROOT / "weekly result/2027-01-01/pool"


def positions(units, ranking):
    if sorted(ranking) != list(range(len(units))):
        raise ValueError("D4 ranking is not a full permutation")
    owner = {}
    for i, unit in enumerate(units):
        for turn in unit:
            key = turn.metadata["dialogue_id"]
            if key in owner:
                raise ValueError(f"Duplicate dialogue ID {key}")
            owner[key] = i
    return owner, {i: r for r, i in enumerate(ranking, 1)}


def neighbors(units, seeds):
    return {j for i in seeds for j in (i-1, i+1)
            if 0 <= j < len(units)
            and units[i][0].metadata["session"] == units[j][0].metadata["session"]}


def classify(rank, last):
    if rank is None:
        return "absent"
    return "skipped" if rank < last else "tail"


def priority(ranking, protected, marked):
    return sorted(ranking, key=lambda i: 0 if i in protected else 1 if i in marked else 2)


def diagnose(key, qa, index, prior, cited):
    ranking = prior["ranking"]
    owner, ranks = positions(index.units, ranking)
    base = prior["contexts"]["3200"]
    fixed = set(base["ids"])
    wide = set(prior["contexts"]["6000"]["ids"])
    required = set(" ".join(qa["evidence"]).split())
    packed = {owner[t] for t in fixed}
    last = max(ranks[i] for i in packed)
    anchors = set(ranking[:8])
    if not anchors <= packed or not cited <= fixed:
        raise ValueError(f"Unprotected baseline at {key}")
    protected = anchors | {owner[t] for t in cited}
    temporal = {i for i, cue in q.boundaries(index.units, ranking).items() if cue[2]}
    pools = {"fixed": set(), "temporal": temporal, "neighbors8": neighbors(index.units, anchors),
             "neighbors_all": neighbors(index.units, packed),
             **{f"top{n}": set(ranking[:n]) for n in (32, 64, 128, 256)},
             "archive": set(ranking)}
    missing = []
    for t in sorted(required - fixed):
        i = owner.get(t)
        rank = ranks.get(i)
        missing.append(dict(key=key, turn=t, stage=classify(rank, last), rank=rank, last=last,
                            tokens=index.length[i] if i is not None else None, wide=int(t in wide),
                            temporal=int(i in temporal), neighbors8=int(i in pools["neighbors8"]),
                            neighbors_all=int(i in pools["neighbors_all"])))
    cases = []
    for name, extra in pools.items():
        pool = packed | extra
        offered = {t for t in required if owner.get(t) in pool}
        visible, tokens = fixed, base["tokens"]
        if offered - fixed:
            order = priority(ranking, protected, {owner[t] for t in offered})
            ids, _, tokens = q.pack(index, order)
            visible = set(ids)
        if not cited <= visible or not anchors <= {owner[t] for t in visible}:
            raise ValueError(f"Anchor or citation loss at {key}")
        cases.append(dict(key=key, pool=name, units=len(pool), required=len(required),
                          available=len(offered), possible=int(required <= offered),
                          found=len(visible & required), complete=int(required <= visible),
                          lost=len((fixed - visible) & required), displaced=len(fixed - visible),
                          tokens=tokens, wide_found=len(wide & required), wide_complete=int(required <= wide)))
    return cases, missing


def replay():
    with (DEST.parent/"semantic/cases.csv").open(encoding="utf8", newline="") as stream:
        saved = [row for row in csv.DictReader(stream) if row["arm"] == "fixed"]
    tok = q.archive.get_provider_tokenizer()
    old = q.archive.read(q.d4.DEST/"freeze.json")
    reviews = q.reviews()
    lengths = {}
    for ref, control, sample in zip(saved, q.replay(), q.d5.inputs(), strict=True):
        key, sid, qa, units, prior = sample
        if sid not in lengths:
            lengths[sid] = [tok.count(q.d1.render(units, [i])[1]) for i in range(len(units))]
        index = SimpleNamespace(units=units, tokenizer=tok, length=lengths[sid])
        records, n = q.DialogueArchive.pack(index, prior["ranking"], 6000)
        text = "\n\n".join(t.text for t in records)
        wide = prior["contexts"]["6000"]
        if (ref["key"] != control["key"] or key != ref["key"]
                or control["ranking_hash"] != ref["ranking_hash"]
                or prior["contexts"]["3200"]["input_hash"] != ref["input_hash"]
                or wide["tokens"] != n or n > 6000
                or wide["ids"] != [t.metadata["dialogue_id"] for t in records]
                or wide["input_hash"] != q.digest([old, qa["question"], text])):
            raise ValueError(f"Frozen input drift at {key}")
        cited = set(reviews[key][1]["turns"].split()) if key in reviews else set()
        yield diagnose(key, qa, index, prior, cited)


def main():
    rows, misses = [], []
    for cases, missing in replay():
        rows.extend(cases)
        misses.extend(missing)
    fixed = [r for r in rows if r["pool"] == "fixed"]
    if (len({r["key"] for r in fixed}), len(fixed), len(misses),
            sum(r["found"] for r in fixed), sum(r["complete"] for r in fixed)) != (80, 80, 31, 86, 58):
        raise ValueError("Cohort mismatch")
    totals = []
    for pool in dict.fromkeys(r["pool"] for r in rows):
        subset = [r for r in rows if r["pool"] == pool]
        total = {"pool": pool, **{k: sum(r[k] for r in subset) for k in subset[0] if k not in ("key", "pool")}}
        totals.append(total)
        print(total)
    for name, records in (("cases", rows), ("misses", misses), ("summary", totals)):
        with (DEST/(name+".csv")).open("w", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)


if __name__ == "__main__":
    main()
