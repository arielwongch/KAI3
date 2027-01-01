"""A13 offline pair-of-passages inference. No reference labels used."""
import json
import math
from hashlib import sha256
from itertools import combinations
from time import perf_counter
from experiments.ranking import EncodeCandidates as ce
from experiments.ranking.EncodeCandidates import a5,a6,a10,a11

CACHE = ce.CACHE.parent / "joint_encoder"
DEST = ce.DEST.parent / "joint-encoder"


def shortlist(pool,scores,lexical):
    top = sorted(pool,key=lambda i:-scores[i])[:8]
    if lexical is not None and lexical not in top:
        assert lexical in pool
        top[-1] = lexical
    return top


def split_lengths(x,y,budget):
    """Reserve half per passage, giving unused space to the other."""
    if min(x,y)<1 or budget<2:
        raise ValueError("Both passages need space")
    a = min(x,max(budget//2,budget-y))
    return a,min(y,budget-a)


def prepare(job,tok):
    key,pairs = job[:2]
    docs,q,digest = ce.payload(job)
    raw = a5.read(ce.CACHE/(key+".json"))
    assert digest==raw["digest"]
    scores = {j:raw["scores"][str(j)] for j in docs}
    lexical = a5.read(a10.a8.CACHE/(key+".json"))["chosen"]["lexical"]
    top = shortlist(list(docs),scores,lexical)
    costs = {j:tok.count("\n\n".join(e.text for e in pairs[j]))+1 for j in top}
    eligible = [(x,y) for x,y in combinations(top,2) if costs[x]+costs[y]<=800]
    identity = sha256(json.dumps([digest,top,eligible,"balanced-prefix-v1"]).encode()).hexdigest()
    return docs,q,scores,top,eligible,identity


def paired_inputs(t,q,docs,eligible):
    prefix = [t.cls_token_id]+t.encode(q,add_special_tokens=False)+[t.sep_token_id]
    ids = {i:t.encode(docs[i],add_special_tokens=False,verbose=False)
           for i in dict.fromkeys(j for pair in eligible for j in pair)}
    inputs = []
    clipped = 0
    for x,y in eligible:
        a,b = ids[x],ids[y]
        m,n = split_lengths(len(a),len(b),ce.LIMIT-len(prefix)-2)
        clipped += int(m<len(a) or n<len(b))
        a,b = a[:m]+[t.sep_token_id],b[:n]+[t.sep_token_id]
        inputs.extend([((x,y),prefix+a+b),((y,x),prefix+b+a)])
    return len(prefix),inputs,clipped


def predict(model,prefix,inputs):
    t = model.tokenizer
    torch = model.torch
    scores = {}
    inputs = sorted(inputs,key=lambda item:len(item[1]))
    with torch.inference_mode():
        for start in range(0,len(inputs),16):
            batch = inputs[start:start+16]
            width = len(batch[-1][1])
            assert width<=ce.LIMIT
            tokens = torch.tensor([s+[t.pad_token_id]*(width-len(s)) for _,s in batch],device=model.device)
            mask = (tokens!=t.pad_token_id).long()
            types = torch.zeros_like(tokens)
            types[:,prefix:] = mask[:,prefix:]
            out = model.model(input_ids=tokens,attention_mask=mask,token_type_ids=types)
            for ((x,y),_),v in zip(batch,out.logits.flatten().tolist()):
                assert math.isfinite(v)
                scores[f"{x},{y}"] = v
    assert len(scores)==len(inputs)
    return scores


def main():
    CACHE.mkdir(exist_ok=True)
    model = ce.Encoder()
    model.score("warm up",{0:"a short passage"})
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    for n,job in enumerate(a5.jobs(tok),1):
        path = CACHE/(job[0]+".json")
        docs,q,_,top,eligible,identity = prepare(job,counts)
        if path.exists():
            assert a5.read(path)["identity"]==identity
        else:
            start = perf_counter()
            prefix,inputs,clipped = paired_inputs(model.tokenizer,q,docs,eligible)
            scores = predict(model,prefix,inputs)
            a5.lr.save(path,dict(identity=identity,top=top,scores=scores,clipped=clipped,
                                 seconds=perf_counter()-start,device=model.device))
        if n%10==0:
            print(n,flush=True)
    assert n==250


if __name__=="__main__":
    main()
