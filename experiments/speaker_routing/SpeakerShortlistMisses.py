"""Check whether missed assistant replies could fit under the existing packing constraints."""
from experiments.speaker_routing.SpeakerShortlistAudit import (freeze, histories, a5, OUT, DEST, read, mp, lp,
                                     policy, export, missing, search)


def main():
    frozen = freeze()
    tok = a5.get_provider_tokenizer()
    misses = {r["key"]: r for r in read(DEST / "marks.csv") if r["group"] == "stress"
              and r["mode"] == "original_mixed" and r["speaker"] == "assistant"
              and r["prior"] == "0" and r["selected"] == "0"}
    results = []
    for item in histories(frozen, tok):
        group, case, data, entries, pairs, original, variants, _ = item
        if group != "stress":
            break
        key = case["question_id"]
        if key not in misses:
            continue
        r = misses[key]
        saved = lp.read(OUT / (key+".json"))
        assert saved["identity"] == missing(item)[1]
        turns = {**data["logits"], **saved["scores"]}
        priors = {j: turns[f"p{j}"] for j in original}
        target = entries[int(r["position"])]
        i = mp.ident(target)
        ranked = policy.rank(pairs, variants["original"], {int(j): v for j,v in data["whole"].items()}, turns)
        offered = policy.shortlist(ranked, "mixed")
        originally_offered = i in offered
        if not originally_offered:
            offered.pop(next(reversed(offered)))
            offered[i] = next(v for k, _, v in ranked if k == i)
        options = list(search.choices(entries, pairs, original, offered, priors, case["question"], tok))
        best, _ = search.choose(options, entries, tok, lambda o: (i in o["keep"], o["net"]))
        winner, _ = search.choose(options, entries, tok, lambda o: (o["net"], o["victim"] is None))
        results.append(dict(key=key, rank=r["rank"], position=r["position"], offered=int(originally_offered),
                            tokens=tok.count(target.text)+1, fits=int(i in best["keep"]),
                            selected_if_offered=int(i in winner["keep"]), winning_score=winner["net"],
                            best_with_target=best["net"] if i in best["keep"] else ""))
    export("misses.csv", results, DEST)


if __name__ == "__main__":
    main()
