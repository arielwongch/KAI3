"""Round 9. Filter round 8 boundaries by question before reservation."""
import csv
import re
from types import SimpleNamespace

from experiments.packing import QualifierReplay as q

DEST = q.archive.ROOT / "weekly result/2027-01-01/qualifiers"
STAGE = re.compile(r"\b(childhood|young|younger|kid|child|growing up|teenager)\b", re.I)
ASK = re.compile(r"\b(when|how long|how old|age|(?:what|which) (?:date|time|day|week|month|year))\b", re.I)
STOP = set("""
when what which where whose whom does have that this those these their they them
were with from about into would could should there been doing long year date time
month week hour tell said both
""".split())


def words(text):
    return {w.removesuffix("s") for w in re.findall("[a-z]{4,}", q.TIME.sub(" ", text.lower()))}


def body(turn):
    return turn.text.partition("] ")[2].partition(": ")[2].split("\nImage caption:")[0]


def relevant(question, pairs, cues):
    if not (ASK.search(question) or q.TIME.search(question)):
        return {}
    topic = words(question) - STOP
    result = {}
    for i, cue in cues.items():
        if not cue[2]:
            continue
        a, b = pairs[i][-1], pairs[i+1][0]
        if STAGE.search(question) and not STAGE.search(body(a)):
            continue
        names = words(a.metadata["speaker"]) | words(b.metadata["speaker"])
        if (topic - names) & words(body(a) + " " + body(b)):
            result[i] = cue
    return result


def replay():
    with (q.DEST/"cases.csv").open(encoding="utf8", newline="") as f:
        saved = list(csv.DictReader(f))
    tok = q.archive.get_provider_tokenizer()
    old = q.archive.read(q.d4.DEST/"freeze.json")
    reviews = q.reviews()
    lengths = {}
    for expected, control, sample in zip(saved, q.replay(), q.d5.inputs(), strict=True):
        key, sid, qa, pairs, prior = sample
        if expected != {k: str(v) for k, v in control.items()} or control["key"] != key:
            raise ValueError(f"Round 8 drift at {key}")
        if sid not in lengths:
            lengths[sid] = [tok.count(q.d1.render(pairs, [i])[1]) for i in range(len(pairs))]
        index = SimpleNamespace(units=pairs, tokenizer=tok, length=lengths[sid])
        base = prior["contexts"]["3200"]
        fixed = set(base["ids"])
        blanket = (fixed - set(control["lost"].split())) | set(control["added"].split())
        ranking = prior["ranking"]
        cues = q.boundaries(pairs, ranking)
        filtered = relevant(qa["question"], pairs, cues)
        order, chosen = q.reserve(ranking, filtered, fixed)
        ids, rendered, tokens = q.pack(index, order)
        target = set(ids)
        required = set(" ".join(qa["evidence"]).split())
        cited = set(reviews[key][1]["turns"].split()) if key in reviews else set()
        row = dict(key=key, ranking_hash=control["ranking_hash"], required=len(required),
                   filtered=len(filtered), promoted=" ".join(cues[i][0] for i in chosen),
                   fixed_tokens=base["tokens"], blanket_tokens=control["reserved_tokens"],
                   target_tokens=tokens, fixed_hash=base["input_hash"], blanket_hash=control["input_hash"],
                   target_hash=q.digest([old, qa["question"], rendered]))
        for arm, visible in (("fixed", fixed), ("blanket", blanket), ("target", target)):
            row[arm+"_complete"] = int(required <= visible)
            row[arm+"_found"] = len(required & visible)
            row[arm+"_temporal"] = sum(t and {a, b} <= visible for a, b, t in cues.values())
            row[arm+"_filtered"] = sum({a, b} <= visible for a, b, _ in filtered.values())
            row[arm+"_lost_citations"] = " ".join(sorted(cited-visible))
            if arm != "target":
                delta = q.score(required, cues, visible, target)
                for field in ("added", "lost", "added_marked", "lost_marked"):
                    row["vs_"+arm+"_"+field] = delta[field]
        yield row


def main():
    rows = list(replay())
    if len(rows) != 80 or len({r["key"] for r in rows}) != 80:
        raise ValueError("Incomplete cohort")
    with (DEST/"cases.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print({k: sum(r[k] for r in rows) for k, v in rows[0].items() if isinstance(v, int)})
    for arm in ("fixed", "blanket"):
        print(arm, "changed", sum(r[arm+"_hash"] != r["target_hash"] for r in rows))
        for r in rows:
            gain, loss = (r["vs_"+arm+"_"+s+"_marked"] for s in ("added", "lost"))
            if gain or loss:
                print(r["key"], "+", gain, "-", loss, r["target_complete"]-r[arm+"_complete"])


if __name__ == "__main__":
    main()
