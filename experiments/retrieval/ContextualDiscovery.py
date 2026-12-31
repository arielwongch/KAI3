"""A53. Discover new user turns from the relevance of nearby retrieved pairs."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from time import perf_counter
from types import SimpleNamespace
import os

from experiments.retrieval import LexicalDiscovery as a52
from experiments.retrieval.LexicalDiscovery import a39, a5, lp, lm, ce, rank, search, export, read, ceiling

DEST = a52.DEST.parent/"a53"
CACHE = lp.ROOT/"instance/a53"
MODES = ("mixed", "raw", "blend", "anchor")


def proposals(pairs, anchors):
    """Map novel turn ID to best (adjusted logit, source pair, distance)."""
    grouped = defaultdict(list)
    for j in sorted(anchors):
        grouped[pairs[j][0].metadata["session_index"]].append(j)
    result = {}
    for k, pair in enumerate(pairs):
        sources = grouped.get(pair[0].metadata["session_index"])
        if k in anchors or not sources:
            continue
        def score(j):
            return anchors[j] - 0.5*abs(j-k)
        best = max(sources, key=score)
        for e in pair:
            if e.metadata["speaker"] == "user":
                result[search.mp.ident(e)] = score(best), best, abs(best-k)
    return dict(sorted(result.items(), key=lambda item: -item[1][0]))


def slates(scores, keys, raw):
    assert raw.keys() == keys.keys() and not raw.keys() & scores.keys()
    blend = {k:(raw[k]+v)/2 for k,v in keys.items()}
    return {mode:a52.slates(scores, extra, [])["compete"]
            for mode,extra in zip(MODES, ({},raw,blend,keys))}


def encode(model, key, question, docs):
    path = CACHE/(key+".json")
    identity = lm.sha([ce.MODEL, ce.REV, question, list(docs.items())])
    if not path.exists():
        start = perf_counter()
        values = model.score(question,docs)[0] if docs else {}
        lp.save(path, dict(identity=identity, values=list(values.items()),
                           ms=round(1000*(perf_counter()-start),3)))
    saved = lp.read(path)
    assert saved["identity"] == identity
    return dict(saved["values"]), saved["ms"]


def evaluate(item, tok, model, ref):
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
    start = perf_counter()
    all_keys = proposals(pairs,{**priors, **{j:whole[j] for j in data["pool"]}})
    keys = {i:all_keys[i][0] for i in list(all_keys)[:4]}
    assert prior.isdisjoint(keys) and not scores.keys() & keys.keys()
    key_ms = round(1000*(perf_counter()-start),3)
    raw, score_ms = encode(model,key,question,{i:a5.clean(lookup[i]) for i in keys})
    shortlists = slates(scores,keys,raw)
    cached = SimpleNamespace(count=lru_cache(2400)(tok.count))
    packs = {}
    for name, offered in shortlists.items():
        assert len(offered)==8 and prior.isdisjoint(offered)
        options = list(search.choices(entries,pairs,original,offered,priors,question,cached))
        packs[name] = search.choose(options,entries,cached,lambda o:(o["net"],o["victim"] is None))[0], options

    # Read evidence labels after all four selections are final.
    gold = a5.marked_ids(case)
    hidden = gold - prior - scores.keys()
    baseline = packs["mixed"][0]["keep"]
    def positions(ids):
        return " ".join(str(n) for n,i in enumerate(lookup) if i in ids)
    rows = []
    for mode, (winner, options) in packs.items():
        offered = set(shortlists[mode])
        hits = set(keys) if mode != "mixed" else set()
        added, keep, victim = set(winner["added"]), winner["keep"], winner["victim"]
        removed = set() if victim is None else set(map(search.mp.ident,pairs[victim]))
        assert keep-prior == added <= offered and len(added)<=3
        assert prior-keep == removed and victim != original[0]
        assert winner["ids"] == [i for i in lookup if i in keep]
        assert cached.count(search.render(entries,winner["ids"])) == winner["reader"] <= 3200
        assert cached.count("\n\n".join(lookup[i].text for i in winner["ids"])) == winner["tokens"] <= 3200
        assert sum(cached.count(lookup[i].text)+1 for i in added) == winner["incoming"] <= 800
        best = winner if gold <= keep else ceiling(options,entries,cached,gold)
        new = dict(key=key, mode=mode, required=len(gold), found=len(gold & keep), complete=int(gold<=keep),
                   wins=int(gold<=keep and not gold<=baseline), losses=int(gold<=baseline and not gold<=keep),
                   hidden=len(hidden), discovered=len(hidden & hits), admitted=len(hidden & offered),
                   packed=len(hidden & keep), extra=len(hits), extra_admitted=len(hits & offered),
                   extra_packed=len(hits & keep), available=int(gold<=prior|offered),
                   feasible=int(gold<=best["keep"]), max_marks=len(gold & best["keep"]),
                   changed_list=int(offered!=shortlists["mixed"].keys()), changed_pack=int(keep!=baseline),
                   incoming=winner["incoming"], reader=winner["reader"],
                   key_ms=key_ms if hits else 0, score_ms=score_ms if mode in ("raw","blend") else 0,
                   hits=positions(hits), shortlist=positions(offered), added=positions(added),
                   removed=positions(removed), marks=positions(gold), initial=positions(prior),
                   absent=positions(hidden), gained=positions((gold & keep)-baseline),
                   lost=positions((gold & baseline)-keep))
        if mode == "mixed":
            for field in new.keys() & ref.keys():
                assert str(new[field]) == ref[field], (key,field)
        rows.append(new)
    order = list(all_keys)
    depth = []
    for n,i in enumerate(lookup):
        if i in hidden:
            depth.append(dict(key=key, position=n, rank=order.index(i)+1 if i in order else "",
                              distance=all_keys[i][2] if i in order else "",
                              source_pair=all_keys[i][1] if i in order else ""))
    return rows, depth


def main():
    os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    manifest = lp.read(a39.source.DEST/"multi-cohort.json")
    source = lp.DATA/"longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == manifest["source"]
    selected = set(manifest["selected"])
    cases = [s for s in lp.read(source) if s["question_id"] in selected]
    refs = {r["key"]:r for r in read(a52.DEST/"cases.csv") if r["mode"]=="mixed"}
    assert len(cases) == len(refs) == 64
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    model = ce.Encoder()
    assert model.device == "cpu"
    model.torch.set_num_threads(2)
    model.score("warm up",{0:"a short passage"})
    rows, depth = [], []
    for n,item in enumerate(a39.inputs(cases,manifest,tok),1):
        batch, audit = evaluate(item,tok,model,refs.pop(item[0]["question_id"]))
        rows.extend(batch)
        depth.extend(audit)
        if n==1 or n%8==0:
            print(n,flush=True)
    assert len(rows)==256 and len(depth)==13 and not refs
    export("cases.csv",rows,DEST)
    export("depth.csv",depth,DEST)
    summary = []
    for mode in MODES:
        batch = [r for r in rows if r["mode"]==mode]
        totals = {k:sum(r[k] for r in batch) for k,v in rows[0].items() if isinstance(v,int)
                  and k not in ("key_ms","score_ms")}
        summary.append(dict(mode=mode,n=len(batch),**totals,
                            mean_key_ms=round(sum(r["key_ms"] for r in batch)/len(batch),3),
                            mean_score_ms=round(sum(r["score_ms"] for r in batch)/len(batch),3)))
    export("summary.csv",summary,DEST)
    print(summary)


if __name__ == "__main__":
    main()
