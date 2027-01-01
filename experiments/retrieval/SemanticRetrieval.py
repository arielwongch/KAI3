"""A8. Rerank the frozen A7 unseen candidates, keeping first-feasible packing."""
from time import perf_counter
from experiments.retrieval import VariableBudget as a7
from experiments.retrieval.VariableBudget import a5, a6
from Embeddings import LocalEmbeddings, embed_checked, similarity, MODEL_NAME

DEST = a7.DEST.parent / "semantic-reranking"
CACHE = a7.CACHE.parent / "semantic"
SOURCES = ("lexical","neighbors")


def fusion(lists):
    scores = {}
    for source in lists:
        for rank,j in enumerate(dict.fromkeys(source),1):
            scores[j] = scores.get(j,0) + 1/(60+rank)
    return sorted(scores,key=lambda j:-scores[j])


def semantic_scores(embedder, question, documents):
    texts = [question]
    boundaries = {}
    for j,text in documents.items():
        start = len(texts)
        chunks = embedder.chunks(text)
        if not chunks:
            raise ValueError("Empty candidate")
        texts.extend(chunks)
        boundaries[j] = (start,len(texts))
    vectors = embed_checked(embedder,texts)
    return {j:max(similarity(vectors[0],v) for v in vectors[start:end])
            for j,(start,end) in boundaries.items()}


def orders(sources,scores):
    fused = fusion([sources[k] for k in SOURCES])
    assert set(fused)==set(scores)
    def rerank(indices):
        return sorted(indices,key=lambda j:-scores[j])[:8]
    return dict(**sources,rrf=fused[:8],semantic8=rerank(fused[:8]),semantic=rerank(fused))


def run(job,tok,embedder):
    key,pairs,ranking,base,qa,wide,i = job
    old = a5.read(a7.CACHE/(key+".json"))
    original_ids = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in original_ids]
    sources = {}
    feasible = set()
    for source in SOURCES:
        trace = old["traces"][source]
        sources[source] = [r["pair"] for r in trace]
        assert len(trace)<=8 and not set(sources[source]).intersection(original)
        feasible.update(r["pair"] for r in trace if r["reason"] not in ("oversize","protected"))
    pool = fusion(sources.values())
    start = perf_counter()
    scores = semantic_scores(embedder,qa["question"],
                             {j:"\n".join(map(a5.clean,pairs[j])) for j in pool})
    elapsed = round(1000*(perf_counter()-start),3)
    lists = orders(sources,scores)
    contexts,selected,replayed = {},{},{}
    for mode,indices in lists.items():
        # A7 eligibility is independent of other candidates. Replay each chosen
        # pair once and verify the original source contexts exactly.
        chosen = next((j for j in indices if j in feasible),None)
        selected[mode] = chosen
        if chosen not in replayed:
            choices,_ = a7.propose(pairs,original,[] if chosen is None else [chosen],qa["question"],tok)
            row,info = choices["protected800"]
            assert info["pair"]==(-1 if chosen is None else chosen)
            replayed[chosen] = row
        contexts[mode] = replayed[chosen]
        if mode in SOURCES:
            assert contexts[mode]==old["contexts"][mode+"_protected800"]
    for mode,row in (("pairs3200",base),("pairs6000",wide)):
        contexts[mode] = dict(ids=row["ids"],tokens=row["tokens"])
        assert contexts[mode]==old["contexts"][mode]
    a5.lr.save(CACHE/(key+".json"),dict(model=MODEL_NAME,scores=scores,lists=lists,
                                        chosen=selected,contexts=contexts))
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    useful = {j for j in pool if any(e.metadata["dialogue_id"] in gold-original_ids for e in pairs[j])}
    for mode,r in contexts.items():
        ids = set(r["ids"])
        assert len(ids)==len(r["ids"]) and 0<r["tokens"]<=(6000 if mode=="pairs6000" else 3200)
        indices = lists.get(mode,[])
        chosen = selected.get(mode)
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,
                   tokens=r["tokens"],changed=int(ids!=original_ids),required=len(gold),
                   found=len(ids & gold),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-original_ids)&gold),lost=len((original_ids-ids)&gold),
                   pool_size=len(pool),pool_hit=int(bool(useful)),shortlist=len(indices),
                   shortlist_hit=int(bool(useful.intersection(indices))),
                   first_hit=int(bool(indices) and indices[0] in useful),
                   feasible_hit=int(bool(useful.intersection(indices,feasible))),
                   chosen_hit=int(chosen in useful),chosen=chosen,
                   embed_ms=elapsed if mode=="semantic" else "")


def main():
    import torch
    torch.set_num_threads(5)
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    embedder = LocalEmbeddings()
    embedder.embed(["warmup"])
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        rows.extend(run(job,counts,embedder))
        if n%25==0:
            print(n,flush=True)
    assert len({r["key"] for r in rows})==250 and len(rows)==1750
    export("cases.csv",rows)


def export(name,rows):
    import csv
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__=="__main__":
    main()
