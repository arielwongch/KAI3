"""Round 8. Offline boundary reservation on D4's frozen rankings."""
import csv
import re
from types import SimpleNamespace

from DialogueArchive import DialogueArchive
from experiments.reader import SecondSearch as d5
from experiments.reader.SecondSearch import archive, d1, d4, digest

DEST = archive.ROOT / "weekly result/2026-12-31/qualifiers"
REVIEW = archive.ROOT / "weekly result/2026-12-29/d7a"
CAP = 3200
TIME = re.compile(
    r"\b(today|tomorrow|yesterday|last|next|ago|recently|before|after|during|"
    r"childhood|young|younger|kid|child|growing up|teenager|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|"
    r"march|april|may|june|july|august|september|october|november|december|"
    r"(?:19|20)\d\d)\b", re.I)


def boundaries(pairs, ranking):
    """Return (previous turn, reply, temporal cue) keyed by predecessor pair."""
    result = {}
    for i in ranking[:8]:
        if not i:
            continue
        a, b = pairs[i-1][-1], pairs[i][0]
        if (a.metadata["session"] != b.metadata["session"] or
                a.metadata["speaker"] == b.metadata["speaker"]):
            continue
        body = a.text.partition("] ")[2].partition(": ")[2].split("\nImage caption:")[0]
        temporal = bool(TIME.search(body))
        if temporal or "?" in body:
            result[i-1] = a.metadata["dialogue_id"], b.metadata["dialogue_id"], temporal
    return result


def reserve(ranking, cues, fixed):
    missing = [i for i in cues if cues[i][0] not in fixed]
    chosen = sorted(missing, key=lambda i: not cues[i][2])[:2]
    order = list(dict.fromkeys([*ranking[:8], *chosen, *ranking[8:]]))
    if sorted(order) != list(range(len(ranking))):
        raise ValueError("Invalid candidate permutation")
    return order, chosen


def pack(index, order):
    records, count = DialogueArchive.pack(index, order, CAP)
    text = "\n\n".join(e.text for e in records)
    ids = [e.metadata["dialogue_id"] for e in records]
    if not (0 < count == index.tokenizer.count(text) <= CAP and len(set(ids)) == len(ids)):
        raise ValueError("Invalid context")
    return ids, text, count


def score(required, cues, fixed, changed):
    def metrics(ids):
        visible = [t for a, b, t in cues.values() if {a, b} <= ids]
        return dict(complete=int(required <= ids), found=len(required & ids),
                    boundaries=len(visible), temporal=sum(visible))

    row = dict(required=len(required), eligible=len(cues), dated=sum(t for _, _, t in cues.values()))
    for arm, ids in (("fixed", fixed), ("reserved", changed)):
        row.update({arm+"_"+k: v for k, v in metrics(ids).items()})
    for name, delta in (("added", changed-fixed), ("lost", fixed-changed)):
        row[name] = " ".join(sorted(delta))
        row[name+"_marked"] = " ".join(sorted(required & delta))
    return row


def reviews():
    def read(name):
        with (REVIEW/name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    labels = {r["source_code"]: r for r in read("support.csv")}
    return {r["key"]: (r["grade"], labels[r["source_code"]])
            for r in read("index.csv") if r["mode"] == "small"}


def replay():
    tok = archive.get_provider_tokenizer()
    old = archive.read(d4.DEST/"freeze.json")
    spec = archive.read(d5.DEST/"freeze.json")
    if old["tokenizer"] != tok.identity or spec["d4"] != digest(old):
        raise ValueError("Tokenizer or freeze mismatch")
    review = reviews()
    lengths = {}
    for key, sid, qa, pairs, prior in d5.inputs():
        if archive.read(d5.CACHE/(key+".json"))["binding"] != digest([spec, key, prior]):
            raise ValueError(key)
        ranking = prior["ranking"]
        if sid not in lengths:
            lengths[sid] = [tok.count(d1.render(pairs, [i])[1]) for i in range(len(pairs))]
        index = SimpleNamespace(units=pairs, tokenizer=tok, length=lengths[sid])
        base = prior["contexts"]["3200"]
        ids, text, n = pack(index, ranking)
        if (ids != base["ids"] or n != base["tokens"] or
                digest([old, qa["question"], text]) != base["input_hash"]):
            raise ValueError(key)
        fixed = set(ids)
        cues = boundaries(pairs, ranking)
        order, chosen = reserve(ranking, cues, fixed)
        new, rendered, m = pack(index, order)
        changed = set(new)
        required = set(" ".join(qa["evidence"]).split())
        row = score(required, cues, fixed, changed)
        if key in review:
            grade, label = review[key]
            cited = set(label["turns"].split())
            if not cited <= fixed:
                raise ValueError(key)
            row.update(fixed_grade=grade, fixed_support=label["decision"],
                       lost_citations=" ".join(sorted(cited-changed)))
        else:
            row.update(fixed_grade="", fixed_support="", lost_citations="")
        yield dict(key=key, ranking_hash=digest(ranking), fixed_tokens=n, reserved_tokens=m,
                   changed=int(ids != new), promoted=" ".join(cues[i][0] for i in chosen),
                   input_hash=digest([old, qa["question"], rendered]), **row)


def main():
    rows = list(replay())
    if len(rows) != 80 or len({r["key"] for r in rows}) != 80:
        raise ValueError("Incomplete replay")
    with (DEST/"cases.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print({k: sum(r[k] for r in rows) for k, v in rows[0].items() if isinstance(v, int)})


if __name__ == "__main__":
    main()
