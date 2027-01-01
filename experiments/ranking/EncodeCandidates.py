"""A12 local, pinned cross-encoder. Cache raw logits before scoring any labels."""
from time import perf_counter
from hashlib import sha256
import json
import math
from experiments.evidence_selection import JointSelection as a11
from experiments.evidence_selection.JointSelection import a5,a6,a10

MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"
REV = "233902d25c440f23af6f7d6e94d2946bac0bee0a"
CACHE = a11.CACHE.parent / "cross_encoder"
DEST = a11.DEST.parent / "learned-relevance"
LIMIT,OVERLAP = 512,64


def windows(ids,width):
    if width<=OVERLAP or not ids:
        raise ValueError("Invalid passage or query length")
    for start in range(0,len(ids),width-OVERLAP):
        yield ids[start:start+width]
        if start+width>=len(ids):
            break


class Encoder:
    def __init__(self):
        import torch
        from transformers import AutoTokenizer,AutoModelForSequenceClassification
        self.torch = torch
        torch.set_num_threads(5)
        kwargs = dict(revision=REV,local_files_only=True)
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL,**kwargs)
        self.model = AutoModelForSequenceClassification.from_pretrained(MODEL,**kwargs).eval()
        assert self.model.config.num_labels==1 and self.model.config.model_type=="bert"
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)

    def score(self,question,docs):
        t = self.tokenizer
        q = t.encode(question,add_special_tokens=False,verbose=False)
        prefix = [t.cls_token_id]+q+[t.sep_token_id]
        inputs = []
        passages = t(list(docs.values()),add_special_tokens=False,verbose=False)["input_ids"]
        for index,ids in zip(docs,passages):
            for chunk in windows(ids,LIMIT-len(prefix)-1):
                inputs.append((index,prefix+chunk+[t.sep_token_id]))
        inputs.sort(key=lambda x:len(x[1]))
        logits = {}
        with self.torch.inference_mode():
            for start in range(0,len(inputs),24):
                batch = inputs[start:start+24]
                width = len(batch[-1][1])
                tokens = self.torch.tensor([ids+[t.pad_token_id]*(width-len(ids)) for _,ids in batch],
                                           device=self.device)
                mask = (tokens!=t.pad_token_id).long()
                types = self.torch.zeros_like(tokens)
                types[:,len(prefix):] = mask[:,len(prefix):]
                values = self.model(input_ids=tokens,attention_mask=mask,
                                    token_type_ids=types).logits.flatten().tolist()
                for (j,_),v in zip(batch,values):
                    assert math.isfinite(v)
                    logits[j] = max(logits.get(j,-math.inf),v)
        assert logits.keys()==docs.keys()
        return logits,len(inputs)


def payload(job):
    key,pairs,_,_,qa,_,_ = job
    pool = a5.read(a11.CACHE/(key+".json"))["pool"]
    docs = {i:"\n".join(map(a5.clean,pairs[i])) for i in pool}
    question = qa["question"]
    digest = sha256(json.dumps([MODEL,REV,LIMIT,OVERLAP,question,list(docs.items())]).encode()).hexdigest()
    return docs,question,digest


def main():
    CACHE.mkdir(exist_ok=True)
    model = Encoder()
    model.score("warm up",{0:"a short passage"})
    print(model.device,flush=True)
    for n,job in enumerate(a5.jobs(a5.get_provider_tokenizer()),1):
        path = CACHE/(job[0]+".json")
        docs,q,digest = payload(job)
        if path.exists():
            assert a5.read(path)["digest"]==digest
        else:
            start = perf_counter()
            scores,count = model.score(q,docs)
            a5.lr.save(path,dict(digest=digest,model=MODEL,revision=REV,device=model.device,
                                 scores=scores,chunks=count,seconds=perf_counter()-start))
        if n%25==0:
            print(n,flush=True)
    assert n==250


if __name__=="__main__":
    main()
