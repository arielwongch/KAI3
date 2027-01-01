"""Round 10. Offline event similarity and tense ablation on D4."""
import csv
from pathlib import Path
import re
import sys
from types import SimpleNamespace

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from experiments.packing import TargetedQualifier as target
from Embeddings import MODEL_NAME, embed_checked, similarity

q = target.q
DEST = target.DEST.parent / "semantic"
REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
PAST = re.compile(r"\b(did|was|were|had|ago|last|\w+ed)\b", re.I)
FUTURE = re.compile(
    r"\b(will|going to|gonna|tomorrow|next|someday|one day|would like|"
    r"hope[sd]?|hoping|plan[sn]?|planning|dreams?|wants? to|goals?)\b|['’]ll\b", re.I)
ARMS = ("overlap", "overlap_tense", "semantic", "semantic_tense")


class Encoder:
    def __init__(self):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(MODEL_NAME, device="cpu", revision=REV, local_files_only=True)

    def embed(self, texts):
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


def decisions(question, pairs, cues, encoder):
    overlap = target.relevant(question, pairs, cues)
    if not (target.ASK.search(question) or q.TIME.search(question)):
        return
    for i, (previous, reply, temporal) in cues.items():
        if not temporal:
            continue
        a, b = pairs[i][-1], pairs[i+1][0]
        left, right = target.body(a), target.body(b)
        if target.STAGE.search(question) and not target.STAGE.search(left):
            continue
        names = "|".join(re.escape(t.metadata["speaker"]) for t in (a, b))
        clean = [re.sub(r"\b(?:" + names + r")\b", "", s, flags=re.I).strip()
                 for s in (question, left, right)]
        query, x, y = embed_checked(encoder, clean)
        score = max(similarity(query, x), similarity(query, y))
        veto = bool(PAST.search(question) and FUTURE.search(left + " " + right))
        yield i, dict(previous=previous, reply=reply, cosine=round(score, 8), veto=int(veto),
                      overlap=int(i in overlap), overlap_tense=int(i in overlap and not veto),
                      semantic=int(score >= .30), semantic_tense=int(score >= .30 and not veto))


def replay(encoder):
    with (target.DEST/"cases.csv").open(encoding="utf8", newline="") as f:
        saved = list(csv.DictReader(f))
    tok = q.archive.get_provider_tokenizer()
    old = q.archive.read(q.d4.DEST/"freeze.json")
    reviews = q.reviews()
    lengths = {}
    for expected, control, sample in zip(saved, target.replay(), q.d5.inputs(), strict=True):
        key, sid, qa, pairs, prior = sample
        if expected != {k: str(v) for k, v in control.items()} or control["key"] != key:
            raise ValueError(f"Round 9 drift at {key}")
        if sid not in lengths:
            lengths[sid] = [tok.count(q.d1.render(pairs, [i])[1]) for i in range(len(pairs))]
        index = SimpleNamespace(units=pairs, tokenizer=tok, length=lengths[sid])
        ranking = prior["ranking"]
        base = prior["contexts"]["3200"]
        fixed = set(base["ids"])
        cues = q.boundaries(pairs, ranking)
        choices = dict(decisions(qa["question"], pairs, cues, encoder))
        required = set(" ".join(qa["evidence"]).split())
        cited = set(reviews[key][1]["turns"].split()) if key in reviews else set()
        visible = {"fixed": fixed}
        rows = []
        for arm in ("fixed", *ARMS):
            filtered = {i: cues[i] for i, d in choices.items() if d[arm]} if arm != "fixed" else {}
            order, chosen = q.reserve(ranking, filtered, fixed)
            ids, text, tokens = q.pack(index, order)
            digest = q.digest([old, qa["question"], text])
            if arm in ("fixed", "overlap") and digest != control[
                    "fixed_hash" if arm == "fixed" else "target_hash"]:
                raise ValueError(f"{arm} drift at {key}")
            visible[arm] = current = set(ids)
            row = dict(key=key, arm=arm, ranking_hash=control["ranking_hash"], input_hash=digest,
                       tokens=tokens, promoted=" ".join(cues[i][0] for i in chosen),
                       required=len(required), complete=int(required <= current),
                       found=len(required & current), lost_citations=" ".join(sorted(cited-current)),
                       temporal=sum(t and {a, b} <= current for a, b, t in cues.values()))
            rows.append(row)
        for row in rows:
            for ref in ("fixed", "overlap"):
                delta = q.score(required, cues, visible[ref], visible[row["arm"]])
                for field in ("added", "lost", "added_marked", "lost_marked"):
                    row[f"vs_{ref}_{field}"] = delta[field]
        yield rows, [dict(key=key, missing=int(d["previous"] not in fixed), **d)
                     for d in choices.values()]


def main():
    cases, boundaries = [], []
    for rows, choices in replay(Encoder()):
        cases.extend(rows)
        boundaries.extend(choices)
    if len(cases) != 400 or len({r["key"] for r in cases}) != 80:
        raise ValueError("Incomplete cohort")
    for name, records in (("cases", cases), ("boundaries", boundaries)):
        with (DEST/(name+".csv")).open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    for arm in ("fixed", *ARMS):
        rows = [r for r in cases if r["arm"] == arm]
        print(arm, {k: sum(r[k] for r in rows) for k in ("complete", "found", "temporal", "tokens")},
              {k: sum(len(r[k].split()) for r in rows) for k in
               ("promoted", "lost_citations", "vs_fixed_added", "vs_fixed_lost")})


if __name__ == "__main__":
    main()
