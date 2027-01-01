"""A55. Split four independent scores between nearby and whole-history discovery."""
from functools import lru_cache
from hashlib import sha256
from time import perf_counter
from types import SimpleNamespace

from experiments.retrieval import ContextualDiscovery as a53
from experiments.retrieval.ContextualDiscovery import a39, a5, lp, lm, ce, rank, search, export, read, ceiling

DEST = a53.DEST.parents[1] / "2026-12-29/a55"
CACHE = DEST / "scores.json"


def merge(near, hits):
    near = list(dict.fromkeys(near))
    return list(dict.fromkeys(near[:2] + list(hits) + near[2:]))[:4]


def discover(pairs, question, prior, blocked):
    missing = set(a5.terms(question))
    for pair in pairs:
        for e in pair:
            if search.mp.ident(e) in prior:
                missing.difference_update(a5.terms(a5.clean(e)))
    if not missing:
        return []
    weights = [len(missing.intersection(t for e in pair for t in a5.terms(a5.clean(e))))
               for pair in pairs]
    scores = {}
    for j, pair in enumerate(pairs):
        session = pair[0].metadata["session_index"]
        best = max(weights[k] / (1 + abs(k-j))
                   for k in range(max(0, j-2), min(len(pairs), j+3))
                   if pairs[k][0].metadata["session_index"] == session)
        for e in pair:
            i = search.mp.ident(e)
            if best and i not in blocked and e.metadata["speaker"] == "user":
                scores[i] = best
    return sorted(scores, key=scores.get, reverse=True)


def encode(cache, question, docs, model):
    digest = lm.sha([ce.MODEL, ce.REV, question, list(docs.items())])
    if digest not in cache:
        start = perf_counter()
        scores = model().score(question, docs)[0]
        cache[digest] = dict(values=[scores[i] for i in docs],
                             ms=round(1000*(perf_counter()-start), 3))
        lp.save(CACHE, cache)
    record = cache[digest]
    return dict(zip(docs, record["values"], strict=True)), record["ms"]


@lru_cache(None)
def encoder():
    model = ce.Encoder()
    assert model.device == "cpu"
    model.torch.set_num_threads(2)
    model.score("warm up", {0:"a short passage"})
    return model


def evaluate(item, tok, ref, cache):
    case, data, entries, pairs, _, digest = item
    key, question = case["question_id"], case["question"]
    lookup = {search.mp.ident(e):e for e in entries}
    original = data["original"]
    prior = {search.mp.ident(e) for j in original for e in pairs[j]}
    costs = lp.read(a39.OUT/(key+".json"))
    assert costs["identity"] == digest
    priors = {int(k):v for k,v in costs["scores"].items()}
    whole = {int(k):v for k,v in data["whole"].items()}
    scores = {i:v for i,_,v in rank(pairs,data["pool"],whole,data["logits"])}
    near = list(a53.proposals(pairs,{**priors, **{j:whole[j] for j in data["pool"]}}))[:4]
    start = perf_counter()
    split = merge(near, discover(pairs, question, prior, prior | scores.keys()))
    elapsed = round(1000*(perf_counter()-start), 3)
    cached = SimpleNamespace(count=lru_cache(3200)(tok.count))
    packs = {}
    for mode, ids in (("near", near), ("split", split)):
        assert len(set(ids)) == len(ids) == 4 and prior.isdisjoint(ids)
        docs = {i:a5.clean(lookup[i]) for i in ids}
        if mode == "near":
            assert (a53.CACHE/(key+".json")).exists()
            raw, ms = a53.encode(None, key, question, docs)
        else:
            raw, ms = encode(cache, question, docs, encoder)
        offered = a53.a52.slates(scores, raw, [])["compete"]
        assert len(offered)==8 and prior.isdisjoint(offered)
        options = list(search.choices(entries,pairs,original,offered,priors,question,cached))
        winner = search.choose(options,entries,cached,lambda o:(o["net"],o["victim"] is None))[0]
        packs[mode] = winner, options, set(offered), ids, ms

    # Neither proposal generation nor packing has access to evidence labels.
    gold = a5.marked_ids(case)
    base = packs["near"][0]["keep"]
    pos = {i:n for n,i in enumerate(lookup)}

    def positions(ids):
        return " ".join(map(str, sorted(pos[i] for i in ids)))

    rows, clues = [], []
    for mode, (winner, options, offered, ids, ms) in packs.items():
        keep = winner["keep"]
        assert keep-prior == set(winner["added"]) <= offered
        assert winner["victim"] != original[0] and winner["incoming"] <= 800
        assert winner["reader"] <= 3200 and winner["tokens"] <= 3200
        best = winner if gold <= keep else ceiling(options,entries,cached,gold)
        available = prior | offered
        row = dict(key=key, mode=mode, required=len(gold), found=len(gold & keep),
                   complete=int(gold<=keep), wins=int(gold<=keep and not gold<=base),
                   losses=int(gold<=base and not gold<=keep), available=int(gold<=available),
                   feasible=int(gold<=best["keep"]), changed=int(keep!=base),
                   new_scores=len(ids), reader=winner["reader"], raw=winner["tokens"],
                   incoming=winner["incoming"], search_ms=elapsed if mode=="split" else 0.,
                   score_ms=ms, proposals=" ".join(str(pos[i]) for i in ids),
                   shortlist=positions(offered), initial=positions(prior), marks=positions(gold),
                   added=positions(keep-prior), removed=positions(prior-keep),
                   gained=positions(gold & (keep-base)), lost=positions(gold & (base-keep)))
        if mode=="near":
            for field in ("initial","shortlist","marks","added","removed","reader","feasible"):
                assert str(row[field]) == ref[field], (key, field)
        rows.append(row)
        for i in sorted(gold-prior, key=pos.get):
            feasible = i in best["keep"] or (i in offered and
                       i in ceiling(options,entries,cached,{i})["keep"])
            clues.append(dict(key=key, mode=mode, position=pos[i], in_pool=int(i in scores),
                              proposed=int(i in ids), shortlisted=int(i in offered),
                              feasible=int(feasible), packed=int(i in keep)))
    return rows, clues


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    cache = lp.read(CACHE) if CACHE.exists() else {}
    manifest = lp.read(a39.source.DEST/"multi-cohort.json")
    source = lp.DATA/"longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == manifest["source"]
    cases = [s for s in lp.read(source) if s["question_id"] in manifest["selected"]]
    refs = {r["key"]:r for r in read(a53.DEST/"cases.csv") if r["mode"]=="raw"}
    assert len(cases)==len(refs)==64
    tok = a5.get_provider_tokenizer()
    rows, clues = [], []
    for n,item in enumerate(a39.inputs(cases,manifest,tok),1):
        batch, audit = evaluate(item,tok,refs.pop(item[0]["question_id"]),cache)
        rows.extend(batch)
        clues.extend(audit)
        if n==1 or n%8==0:
            print(n,flush=True)
    assert not refs
    export("cases.csv",rows,DEST)
    export("clues.csv",clues,DEST)
    summary = []
    for mode in ("near","split"):
        batch = [r for r in rows if r["mode"]==mode]
        totals = {k:sum(r[k] for r in batch) for k,v in rows[0].items() if isinstance(v,int)}
        means = {"mean_"+k:round(sum(r[k] for r in batch)/len(batch),3)
                 for k in ("search_ms","score_ms")}
        summary.append(dict(mode=mode,n=len(batch),**totals,**means))
    export("summary.csv",summary,DEST)
    print(summary)


if __name__ == "__main__":
    main()
