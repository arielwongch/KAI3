"""A52. Whole-history lexical candidates under the same eight-message shortlist."""
from functools import lru_cache
from types import SimpleNamespace
from time import perf_counter
import os

from experiments.packing import ReplacementScores as a39
from experiments.packing.ReplacementScores import a5, ce, lm, lp
from experiments.packing.PackingCeiling import ceiling, a47, read, export, search
from experiments.speaker_routing.SpeakerShortlists import rank

DEST = a47.DEST.parents[1] / "2026-12-28/a52"
OUT = lp.ROOT / "instance/a52"
MODES = ("mixed", "compete", "reserve", "in_pool")


def candidates(lexical, prior, scores):
    return [i for i in lexical if i not in prior and i not in scores][:4]


def slates(scores, novel, lexical):
    ranked = list(scores)
    assert len(ranked) >= 8 and not scores.keys() & novel.keys()
    merged = {**scores, **novel}
    outside = sorted(novel, key=novel.get, reverse=True)
    inside = [i for i in lexical if i in scores and i not in ranked[:8]]

    def reserve(extra):
        return (ranked[:6] + extra[:2] + ranked[6:8])[:8]

    choices = dict(mixed=ranked[:8], compete=sorted(merged, key=merged.get, reverse=True)[:8],
                   reserve=reserve(outside), in_pool=reserve(inside))
    return {name: {i: merged[i] for i in ids} for name, ids in choices.items()}


def new_scores(case, docs, model):
    path = OUT / (case["question_id"]+".json")
    identity = lm.sha([ce.MODEL, ce.REV, case["question"], list(docs.items())])
    if not path.exists():
        start = perf_counter()
        scores = model.score(case["question"], docs)[0] if docs else {}
        lp.save(path, dict(identity=identity, values=list(scores.items()),
                           ms=round((perf_counter()-start)*1000, 3)))
    saved = lp.read(path)
    assert saved["identity"] == identity
    novel = dict(saved["values"])
    assert novel.keys() == docs.keys()
    return novel, saved["ms"]


def evaluate(item, tok, model, ref, miss):
    case, data, entries, pairs, _, digest = item
    key, question = case["question_id"], case["question"]
    lookup = {search.mp.ident(e): e for e in entries}
    original = data["original"]
    prior = {search.mp.ident(e) for j in original for e in pairs[j]}
    costs = lp.read(a39.OUT / (key+".json"))
    assert costs["identity"] == digest
    priors = {int(k): v for k, v in costs["scores"].items()}
    whole = {int(k): v for k, v in data["whole"].items()}
    scores = {i: score for i, _, score in rank(pairs, data["pool"], whole, data["logits"])}
    start = perf_counter()
    lexical = [search.mp.ident(entries[j]) for j in
               a5.search([[e] for e in entries], [], question, "lexical", "session_index")]
    new = candidates(lexical, prior, scores)
    lex_ms = round((perf_counter()-start)*1000, 3)
    novel, ms = new_scores(case, {i:a5.clean(lookup[i]) for i in new}, model)
    shortlists = slates(scores, novel, lexical)
    cached = SimpleNamespace(count=lru_cache(2400)(tok.count))
    answers = {}
    for name, offered in shortlists.items():
        assert len(offered) == 8 and prior.isdisjoint(offered)
        options = list(search.choices(entries, pairs, original, offered, priors, question, cached))
        winner = search.choose(options, entries, cached, lambda o: (o["net"], o["victim"] is None))[0]
        answers[name] = winner, options

    # Annotations only after all four packs have been selected.
    gold = a5.marked_ids(case)
    base = answers["mixed"][0]
    assert lm.sha(base["ids"]) == ref["context"]
    assert len(gold & base["keep"]) == int(ref["found"])
    assert (miss is None) == (gold <= base["keep"])
    hidden = gold - prior - scores.keys()

    def positions(ids):
        return " ".join(str(n) for n, i in enumerate(lookup) if i in ids)

    rows = []
    for name, (winner, options) in answers.items():
        offered = set(shortlists[name])
        added = set(winner["added"])
        keep = winner["keep"]
        assert keep-prior == added <= offered and len(added) <= 3
        victim = winner["victim"]
        removed = set() if victim is None else set(map(search.mp.ident, pairs[victim]))
        assert prior - keep == removed and victim != original[0]
        assert winner["ids"] == [i for i in lookup if i in keep]
        assert cached.count(search.render(entries, winner["ids"])) == winner["reader"] <= 3200
        assert cached.count("\n\n".join(lookup[i].text for i in winner["ids"])) == winner["tokens"] <= 3200
        assert sum(cached.count(lookup[i].text)+1 for i in added) == winner["incoming"] <= 800
        best = winner if gold <= keep else ceiling(options, entries, cached, gold)
        if name == "mixed" and miss:
            assert len(best["keep"] & gold) == int(miss["ceiling"])
        expanded = name in ("compete", "reserve")
        discoveries = set(new) if expanded else set()
        rows.append(dict(key=key, mode=name, reason=miss["reason"] if miss else "complete",
                         required=len(gold), found=len(keep & gold), complete=int(gold <= keep),
                         wins=int(gold <= keep and not gold <= base["keep"]),
                         losses=int(gold <= base["keep"] and not gold <= keep),
                         hidden=len(hidden), discovered=len(hidden & discoveries),
                         admitted=len(hidden & offered), packed=len(hidden & keep),
                         below_recovered=len((gold & scores.keys() & offered) - shortlists["mixed"].keys()),
                         available=int(not (gold - prior - offered)),
                         feasible=int(gold <= best["keep"]), max_marks=len(gold & best["keep"]),
                         changed_list=int(offered != shortlists["mixed"].keys()),
                         changed_pack=int(keep != base["keep"]), extra=len(discoveries),
                         incoming=winner["incoming"], reader=winner["reader"],
                         lex_ms=lex_ms if name != "mixed" else 0, score_ms=ms if expanded else 0,
                         hits=positions(discoveries), shortlist=positions(offered), added=positions(added),
                         removed=positions(removed), marks=positions(gold), initial=positions(prior),
                         absent=positions(hidden), gained=positions((gold & keep) - base["keep"]),
                         lost=positions((gold & base["keep"]) - keep)))
    return rows


def main():
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    manifest = lp.read(a39.source.DEST / "multi-cohort.json")
    source = lp.DATA / "longmemeval_s_cleaned.json"
    from hashlib import sha256
    assert sha256(source.read_bytes()).hexdigest() == manifest["source"]
    selected = set(manifest["selected"])
    cases = [s for s in lp.read(source) if s["question_id"] in selected]
    assert len(cases) == len(selected) == 64
    refs = {r["key"]:r for r in read(a47.DEST/"cases.csv")
            if r["group"] == "multi-session" and r["mode"] == "mixed"}
    failures = {r["key"]:r for r in read(a47.DEST.parent/"packing-ceiling/misses.csv")
                if r["group"] == "multi-session"}
    OUT.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    model = ce.Encoder()
    assert model.device == "cpu"
    model.torch.set_num_threads(2)
    model.score("warm up", {0:"a short passage"})
    rows = []
    for n, item in enumerate(a39.inputs(cases, manifest, tok),1):
        k = item[0]["question_id"]
        rows.extend(evaluate(item, tok, model, refs.pop(k), failures.pop(k,None)))
        if n == 1 or n % 8 == 0:
            print(n, flush=True)
    assert len(rows) == 256 and not refs and not failures
    export("cases.csv", rows, DEST)
    summarize(read(DEST/"cases.csv"))


def summarize(rows):
    metrics = ("required", "found", "complete", "wins", "losses", "hidden", "discovered",
               "admitted", "packed", "below_recovered", "available", "feasible", "max_marks",
               "changed_list", "changed_pack", "extra", "incoming", "reader")
    summary = []
    for reason in ("all","pool","shortlist","slots","selection","complete"):
        for mode in MODES:
            batch = [r for r in rows if r["mode"] == mode and reason in ("all", r["reason"])]
            sums = {k:sum(int(r[k]) for r in batch) for k in metrics}
            summary.append(dict(reason=reason, mode=mode, n=len(batch), **sums,
                                mean_lex_ms=round(sum(float(r["lex_ms"]) for r in batch)/len(batch),2),
                                mean_score_ms=round(sum(float(r["score_ms"]) for r in batch)/len(batch),2)))
    export("summary.csv", summary, DEST)


if __name__ == "__main__":
    main()
