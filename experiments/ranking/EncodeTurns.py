"""A16. Score messages separately within A14's frozen mixed pair pools."""
from hashlib import sha256
from time import perf_counter
import json
from experiments.retrieval import SourceAware as a15
from experiments.retrieval.SourceAware import a5,a6,a10,a11,a12,a14,gi,ce

CACHE = a15.CACHE.parent / "turn_scores"
DEST = a15.DEST.parent / "message-packing"


def payload(job):
    key,pairs,_,_,qa,_,_ = job
    index = a5.read(gi.CACHE/(key+".json"))
    pools = index["pools"]
    assert gi.identity(job,pools["original"])==index["identity"]
    pool = pools["mixed"]
    docs = {f"{j}.{k}":a5.clean(e) for j in pool for k,e in enumerate(pairs[j])}
    question = qa["question"]
    digest = sha256(json.dumps([ce.MODEL,ce.REV,ce.LIMIT,ce.OVERLAP,index["identity"],
                                question,list(docs.items())]).encode()).hexdigest()
    return pool,docs,question,digest


def main():
    CACHE.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up",{0:"a short passage"})
    for n,job in enumerate(a5.jobs(a5.get_provider_tokenizer()),1):
        key,pairs = job[:2]
        pool,docs,question,digest = payload(job)
        path = CACHE/(key+".json")
        if path.exists():
            assert a5.read(path)["digest"]==digest
        else:
            # A singleton requires no choice between messages.
            inputs = {k:t for k,t in docs.items() if len(pairs[int(k.split(".")[0])])==2}
            start = perf_counter()
            scores,chunks = model.score(question,inputs) if inputs else ({},0)
            a5.lr.save(path,dict(digest=digest,scores=scores,chunks=chunks,device=model.device,
                                 seconds=perf_counter()-start))
        if n%25==0:
            print(n,flush=True)
    assert n==250


if __name__=="__main__":
    main()
