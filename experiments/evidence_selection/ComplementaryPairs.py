"""A54. Reward one complementary incoming pair on A53's fixed shortlists."""
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
from types import SimpleNamespace

from experiments.retrieval import ContextualDiscovery as a53
from experiments.retrieval.ContextualDiscovery import a39, a5, lp, rank, search, export, read, ceiling

DEST = a53.DEST.parents[1] / "2026-12-29/a54"
SLATES = ("raw", "mixed")
MODES = ("control", "novel", "distinct")


def pair_bonus(added, gains, sessions, initial):
    eligible = [i for i in added if sessions[i] not in initial]
    return max((min(gains[i], gains[j])/4 for i, j in combinations(eligible, 2)
                if sessions[i] != sessions[j]), default=0.)


def select(options, entries, tok, scores, sessions, initial):
    gains = search.gains(scores)[0]
    decisions = {}
    for mode in MODES:
        @lru_cache(None)
        def bonus(added):
            if mode == "control":
                return 0.
            return pair_bonus(added, gains, sessions, initial if mode == "novel" else set())

        def objective(option):
            net = option["net"]
            return net + bonus(option["added"]), net, option["victim"] is None

        winner = search.choose(options, entries, tok, objective)[0]
        decisions[mode] = dict(winner, bonus=bonus(winner["added"]))
    return decisions


def evaluate(item, tok, refs):
    case, data, entries, pairs, _, digest = item
    key, question = case["question_id"], case["question"]
    lookup = {search.mp.ident(e):e for e in entries}
    sessions = {i:e.metadata["session_index"] for i,e in lookup.items()}
    original = data["original"]
    prior = {search.mp.ident(e) for j in original for e in pairs[j]}
    initial = {sessions[i] for i in prior}
    costs = lp.read(a39.OUT/(key+".json"))
    assert costs["identity"] == digest
    priors = {int(k):v for k,v in costs["scores"].items()}
    whole = {int(k):v for k,v in data["whole"].items()}
    scores = {i:v for i,_,v in rank(pairs,data["pool"],whole,data["logits"])}
    all_keys = a53.proposals(pairs,{**priors, **{j:whole[j] for j in data["pool"]}})
    keys = {i:all_keys[i][0] for i in list(all_keys)[:4]}
    assert (a53.CACHE/(key+".json")).is_file()
    raw, _ = a53.encode(None,key,question,{i:a5.clean(lookup[i]) for i in keys})
    shortlists = a53.slates(scores,keys,raw)
    cached = SimpleNamespace(count=lru_cache(3200)(tok.count))
    packs = {}
    for name in SLATES:
        offered = shortlists[name]
        assert len(offered)==8 and prior.isdisjoint(offered)
        options = list(search.choices(entries,pairs,original,offered,priors,question,cached))
        packs[name] = select(options,entries,cached,offered,sessions,initial), options

    # Score labels only after all six choices for this history have been made.
    gold = a5.marked_ids(case)

    def positions(ids):
        return " ".join(str(n) for n,i in enumerate(lookup) if i in ids)

    rows = []
    for name, (decisions, options) in packs.items():
        offered = set(shortlists[name])
        base = decisions["control"]
        baseline = base["keep"]
        best = base if gold <= baseline else ceiling(options,entries,cached,gold)
        ref = refs[name,key]
        for mode, winner in decisions.items():
            added, keep, victim = set(winner["added"]), winner["keep"], winner["victim"]
            removed = set() if victim is None else set(map(search.mp.ident,pairs[victim]))
            assert keep-prior == added <= offered and len(added)<=3
            assert prior-keep == removed and victim != original[0]
            assert winner["ids"] == [i for i in lookup if i in keep]
            assert cached.count(search.render(entries,winner["ids"])) == winner["reader"] <= 3200
            assert cached.count("\n\n".join(lookup[i].text for i in winner["ids"])) == winner["tokens"] <= 3200
            assert sum(cached.count(lookup[i].text)+1 for i in added) == winner["incoming"] <= 800
            active = {sessions[i] for i in added}
            row = dict(slate=name,mode=mode,key=key,required=len(gold),found=len(gold & keep),
                       complete=int(gold<=keep),wins=int(gold<=keep and not gold<=baseline),
                       losses=int(gold<=baseline and not gold<=keep),changed=int(keep!=baseline),
                       gains=len((gold & keep)-baseline),drops=len((gold & baseline)-keep),
                       available=int(gold<=prior|offered),feasible=int(gold<=best["keep"]),
                       max_marks=len(gold & best["keep"]),distinct_pair=int(len(active)>=2),
                       novel_pair=int(len(active-initial)>=2),incoming=winner["incoming"],
                       raw=winner["tokens"],reader=winner["reader"],net=round(winner["net"],6),
                       bonus=round(winner["bonus"],6),initial=positions(prior),marks=positions(gold),
                       shortlist=positions(offered),added=positions(added),removed=positions(removed),
                       gained=positions((gold & keep)-baseline),lost=positions((gold & baseline)-keep),
                       best_added=positions(best["added"]),best_removed=positions(prior-best["keep"]),
                       initial_sessions=" ".join(map(str,sorted(initial))),
                       shortlist_sessions=" ".join(str(sessions[i]) for i in lookup if i in offered))
            if mode == "control":
                for field in ("required","found","complete","available","feasible","max_marks",
                              "incoming","reader","initial","marks","shortlist","added","removed"):
                    assert str(row[field]) == ref[field], (key, name, field)
            rows.append(row)
    return rows


def main():
    manifest = lp.read(a39.source.DEST/"multi-cohort.json")
    source = lp.DATA/"longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == manifest["source"]
    selected = set(manifest["selected"])
    cases = [s for s in lp.read(source) if s["question_id"] in selected]
    refs = {(r["mode"],r["key"]):r for r in read(a53.DEST/"cases.csv") if r["mode"] in SLATES}
    assert len(cases) == 64 and len(refs)==128
    tok = a5.get_provider_tokenizer()
    rows = []
    for n,item in enumerate(a39.inputs(cases,manifest,tok),1):
        rows.extend(evaluate(item,tok,refs))
        if n==1 or n%8==0:
            print(n,flush=True)
    assert len(rows)==384
    export("cases.csv",rows,DEST)
    summary = []
    for slate in SLATES:
        for mode in MODES:
            batch = [r for r in rows if (r["slate"],r["mode"])==(slate,mode)]
            totals = {k:sum(r[k] for r in batch) for k,v in rows[0].items() if isinstance(v,int)}
            summary.append(dict(slate=slate,mode=mode,n=len(batch),**totals))
    export("summary.csv",summary,DEST)
    print(summary)


if __name__ == "__main__":
    main()
