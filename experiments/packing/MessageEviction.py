"""A51. Cost the messages inside potential eviction victims with a local encoder."""
from collections import defaultdict
from functools import lru_cache
import os
from time import perf_counter
from types import SimpleNamespace

from experiments.packing import EvictionCosts as a50
from experiments.ranking import EncodeCandidates as ce
from experiments.packing.EvictionCosts import a47, a5, export, lm, rank, read, search, shortlist

DEST = a50.DEST.parent / "a51"
MODES = ("mixed", "protected", "peak", "sum")


def charge(pair, individual, mode):
    """All inputs are transformed relevance gains, in the same units as A50."""
    if mode == "mixed":
        return pair
    if mode == "protected":
        return max(pair, *individual)
    if mode == "peak":
        return max(individual)
    if mode == "sum":
        return sum(individual)
    raise ValueError(mode)


def objective(option, penalties):
    j = option["victim"]
    return option["net"] - (penalties[j] if j is not None else 0), j is None


def evaluate(item, tok, ref, encoder):
    group, case, data, entries, pairs, prior, pool, scores = item
    turns = {**data["logits"], **scores}
    whole = {int(k): v for k,v in data["whole"].items()}
    priors = ({int(k): v for k,v in data["prior_scores"].items()} if "prior_scores" in data
              else {j: turns[f"p{j}"] for j in prior})
    offered = shortlist(rank(pairs, pool, whole, turns), "mixed")
    assert len(offered) == 8
    cached = SimpleNamespace(count=lru_cache(2500)(tok.count))
    options = list(search.choices(entries, pairs, prior, offered, priors, case["question"], cached))
    victims = sorted({o["victim"] for o in options if o["victim"] is not None})
    assert prior[0] not in victims
    docs = {(j,i): a5.clean(e) for j in victims for i,e in enumerate(pairs[j])}
    start = perf_counter()
    logits, windows = encoder.score(case["question"], docs) if docs else ({}, 0)
    elapsed = round((perf_counter()-start)*1000, 2)
    values = search.gains(logits)[0]
    costs = search.gains(priors)[0]
    messages = {j:[values[j,i] for i in range(len(pairs[j]))] for j in victims}
    answers = {}
    for mode in MODES:
        penalties = {j:charge(costs[j], messages[j], mode)-costs[j] for j in victims}
        answers[mode] = search.choose(options, entries, cached, lambda o:objective(o, penalties))[0]
    base = answers["mixed"]
    assert lm.sha(base["ids"]) == ref["context"]
    # Only now inspect the annotations.
    gold = a5.marked_ids(case)
    lookup = {search.mp.ident(e): e for e in entries}
    old = {search.mp.ident(e) for j in prior for e in pairs[j]}
    missing = {i for i in gold - old if lookup[i].metadata["speaker"] == "assistant"}
    def positions(wanted):
        return " ".join(str(n) for n, i in enumerate(lookup) if i in wanted)
    rows = []
    for mode, row in answers.items():
        victim = row["victim"]
        removed = set() if victim is None else set(map(search.mp.ident, pairs[victim]))
        ids = [i for i in lookup if i in row["keep"]]
        assert ids == row["ids"] and row["keep"] - old == set(row["added"]) <= offered.keys()
        assert old - row["keep"] == removed and len(row["added"]) <= 3
        assert cached.count("\n\n".join(lookup[i].text for i in ids)) == row["tokens"] <= 3200
        assert cached.count(search.render(entries, ids)) == row["reader"] <= 3200
        assert sum(cached.count(lookup[i].text)+1 for i in row["added"]) == row["incoming"] <= 800
        rows.append(dict(group=group, key=case["question_id"], mode=mode, required=len(gold),
                         found=len(gold & row["keep"]), complete=int(gold <= row["keep"]),
                         wins=int(gold <= row["keep"] and not gold <= base["keep"]),
                         losses=int(gold <= base["keep"] and not gold <= row["keep"]),
                         changed=int(ids != base["ids"]), changed_victim=int(victim != base["victim"]),
                         missing_replies=len(missing), restored=len(missing & row["keep"]),
                         lost_replies=len((missing & base["keep"]) - row["keep"]),
                         evictions=int(victim is not None), evicted_marks=len(removed & gold),
                         recovered=len(gold & set(row["added"])), reader=row["reader"],
                         incoming=row["incoming"], scored=len(docs) if mode!="mixed" else 0,
                         windows=windows if mode!="mixed" else 0, encode_ms=elapsed if mode!="mixed" else 0.,
                         added=positions(row["added"]), removed=positions(removed),
                         gained_marks=positions((gold & row["keep"])-base["keep"]),
                         lost_marks=positions((gold & base["keep"])-row["keep"]),
                         pair_gain=round(costs[victim],5) if removed else "",
                         individual_gains=" ".join(f"{x:.5f}" for x in messages.get(victim, []))))
    return rows


def main():
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    cases, manifest, previous, _ = a47.freeze()
    tok = a5.get_provider_tokenizer()
    encoder = ce.Encoder()
    assert encoder.device == "cpu"
    encoder.torch.set_num_threads(3)
    encoder.score("warm up", {0:"short passage"})
    refs = {(r["group"],r["key"]): r for r in read(a47.DEST/"cases.csv") if r["mode"]=="mixed"}
    details = []
    batches = defaultdict(list)
    for n,item in enumerate(a47.histories(cases, manifest, previous, tok),1):
        rows = evaluate(item, tok, refs.pop((item[0], item[1]["question_id"])), encoder)
        details.extend(rows)
        for row in rows:
            batches[row["group"],row["mode"]].append(row)
        if n==1 or n%20==0:
            print("Checked", n, flush=True)
    assert not refs and len(details) == 206*len(MODES)
    summary = []
    for (group, mode),rows in batches.items():
        sums = {k:sum(r[k] for r in rows) for k in rows[0] if isinstance(rows[0][k],int)}
        summary.append(dict(group=group,mode=mode,n=len(rows),**sums,
                            mean_encode_ms=round(sum(r["encode_ms"] for r in rows)/len(rows),2)))
    export("cases.csv", details, DEST)
    export("summary.csv", summary, DEST)


if __name__ == "__main__":
    main()
