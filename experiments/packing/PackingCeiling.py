"""A48. Label-aware diagnostic for A47's fixed mixed shortlist, never a serving policy."""
from collections import defaultdict
from functools import lru_cache
from types import SimpleNamespace

from experiments.evidence_selection import SoftShortlistAudit as a47
from experiments.evidence_selection import ShortlistSearch as search
from experiments.speaker_routing.SpeakerShortlists import rank, shortlist
from experiments.evidence_selection.SoftShortlistAudit import a5, export, lm, read

DEST = a47.DEST.parent / "packing-ceiling"


def ceiling(options, entries, tok, gold):
    # Search all admissible options, breaking coverage ties exactly as A47 does.
    def objective(o):
        return len(o["keep"] & gold), o["net"], o["victim"] is None
    return search.choose(options, entries, tok, objective)[0]


def repair(options, entries, tok, gold, base, best):
    if not gold <= best["keep"]:
        return "infeasible"
    # Both restricted searches include the feasible baseline as a fallback.
    same_drop = [o for o in options if o["victim"] == base["victim"]]
    same_add = [o for o in options if o["added"] == base["added"]]
    change_add = gold <= ceiling(same_drop, entries, tok, gold)["keep"]
    change_drop = gold <= ceiling(same_add, entries, tok, gold)["keep"]
    if change_add and change_drop:
        return "either"
    if change_add:
        return "incoming"
    if change_drop:
        return "eviction"
    return "joint"


def diagnose(item, tok, ref):
    group, case, data, entries, pairs, prior, pool, scores = item
    turns = {**data["logits"], **scores}
    whole = {int(k): v for k, v in data["whole"].items()}
    priors = ({int(k): v for k, v in data["prior_scores"].items()} if "prior_scores" in data
              else {j: turns[f"p{j}"] for j in prior})
    ranked = rank(pairs, pool, whole, turns)
    offered = shortlist(ranked, "mixed")
    assert len(offered) == 8
    cached = SimpleNamespace(count=lru_cache(2500)(tok.count))
    options = list(search.choices(entries, pairs, prior, offered, priors, case["question"], cached))
    base = search.choose(options, entries, cached, lambda o: (o["net"], o["victim"] is None))[0]
    assert lm.sha(base["ids"]) == ref["context"]
    gold = a5.marked_ids(case)
    assert len(gold & base["keep"]) == int(ref["found"]) < len(gold) == int(ref["required"])
    best = ceiling(options, entries, cached, gold)
    route = repair(options, entries, cached, gold, base, best)
    lookup = {search.mp.ident(e): e for e in entries}
    old = {search.mp.ident(e) for j in prior for e in pairs[j]}
    need = gold - old
    size = sum(cached.count(lookup[i].text) + 1 for i in need)
    absent = need - {i for i, _, _ in ranked}
    below = need - offered.keys() - absent
    if route != "infeasible":
        assert not absent and not below and size <= 800 and len(need) <= 3
        reason = "selection"
    elif absent:
        reason = "pool"
    elif below:
        reason = "shortlist"
    elif len(need) > 3:
        reason = "slots"
    elif size > 800:
        reason = "incoming_budget"
    else:
        reason = "other_constraints"

    def positions(ids):
        return " ".join(str(n) for n, i in enumerate(lookup) if i in ids)

    ids = [i for i in lookup if i in best["keep"]]
    assert ids == best["ids"] and best["keep"] - old == set(best["added"]) <= offered.keys()
    assert len(best["added"]) <= 3 and best["victim"] != prior[0]
    dropped = set() if best["victim"] is None else set(map(search.mp.ident, pairs[best["victim"]]))
    assert old - best["keep"] == dropped
    assert tok.count("\n\n".join(lookup[i].text for i in ids)) == best["tokens"] <= 3200
    assert tok.count(search.render(entries, ids)) == best["reader"] <= 3200
    assert sum(tok.count(lookup[i].text)+1 for i in best["added"]) == best["incoming"] <= 800
    assert len(gold & best["keep"]) >= int(ref["found"])
    return dict(group=group, key=case["question_id"], reason=reason, repair=route,
                required=len(gold), found=int(ref["found"]), ceiling=len(gold & best["keep"]),
                missing_prior=len(need), needed_tokens=size, outside_pool=len(absent),
                below_cutoff=len(below), evicted=int(ref["evicted"]), required_positions=positions(gold),
                base_added=positions(base["added"]), base_removed=positions(old - base["keep"]),
                best_added=positions(best["added"]), best_removed=positions(dropped),
                best_positions=positions(best["keep"]), incoming=best["incoming"],
                raw=best["tokens"], reader=best["reader"])


def main():
    cases, manifest, previous, _ = a47.freeze()
    tok = a5.get_provider_tokenizer()
    groups = defaultdict(list)
    refs = {}
    for r in read(a47.DEST / "cases.csv"):
        if r["mode"] == "mixed":
            groups[r["group"]].append(r)
            refs[r["group"], r["key"]] = r
    assert len(refs) == 206
    misses = []
    for item in a47.histories(cases, manifest, previous, tok):
        ref = refs.pop((item[0], item[1]["question_id"]))
        if not int(ref["complete"]):
            misses.append(diagnose(item, tok, ref))
            if len(misses) % 5 == 0:
                print("Checked", len(misses), flush=True)
    assert not refs and len(misses) == 32
    summary = []
    for group, rows in groups.items():
        failures = [m for m in misses if m["group"] == group]
        complete = sum(int(r["complete"]) for r in rows)
        found = sum(int(r["found"]) for r in rows)
        counts = {k: sum(m["repair"] == k for m in failures)
                  for k in ("incoming", "eviction", "either", "joint", "infeasible")}
        assert complete + sum(counts.values()) == len(rows)
        summary.append(dict(group=group, n=len(rows), complete=complete,
                            ceiling=len(rows)-counts["infeasible"], **counts,
                            found=found, max_marks=found+sum(m["ceiling"]-m["found"] for m in failures),
                            required=sum(int(r["required"]) for r in rows)))
    DEST.mkdir(exist_ok=True)
    export("misses.csv", misses, DEST)
    export("summary.csv", summary, DEST)
    print("Wrote", DEST)


if __name__ == "__main__":
    main()
