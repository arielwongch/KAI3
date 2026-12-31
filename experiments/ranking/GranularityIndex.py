"""A14. Frozen, equal-count pools retrieved from turns, pairs and sessions."""
from collections import Counter,defaultdict
from hashlib import sha256
from itertools import zip_longest
import json
import math
from time import perf_counter
import numpy as np
from experiments.ranking import EncodeCandidates as ce
from experiments.ranking.EncodeCandidates import a5,a11
from DialogueArchive import words,fuse,order
from Embeddings import _load_model,MODEL_NAME

CACHE = ce.CACHE.parent / "granularity"
DEST = ce.DEST.parent / "granularity"
LIMIT = 96
MODES = ("original","pair","turn","session","mixed")


def interleave(lists):
    return list(dict.fromkeys(j for row in zip_longest(*lists) for j in row if j is not None))


class Lexical:
    def __init__(self,texts):
        self.docs = [Counter(words(s)) for s in texts]
        n = len(texts)
        df = Counter(w for d in self.docs for w in d)
        self.idf = {w:math.log((n+1)/(count+.5)) for w,count in df.items()}
        avg = max(1,sum(d.total() for d in self.docs)/n)
        self.norm = [.3+.9*d.total()/avg for d in self.docs]

    def search(self,q):
        terms = sorted(set(words(q)) & self.idf.keys())
        return [sum(self.idf[w]*d[w]*2.2/(norm+d[w]) for w in terms if w in d)
                for norm,d in zip(self.norm,self.docs)]


def grouped_order(turn_order,owners,sessions,session_order,exclude):
    turn = list(dict.fromkeys(owners[i] for i in turn_order if owners[i] not in exclude))
    groups = defaultdict(list)
    for j in turn:
        groups[sessions[j]].append(j)
    return turn,interleave([groups[s] for s in session_order])


def encode(model,texts):
    return model.encode(texts,batch_size=48,normalize_embeddings=True,
                        show_progress_bar=False,convert_to_numpy=True)


class Index:
    def __init__(self,pairs,field,model):
        start = perf_counter()
        self.model = model
        self.owners = [j for j,p in enumerate(pairs) for _ in p]
        texts = [a5.clean(e) for p in pairs for e in p]
        self.sessions = [p[0].metadata[field] for p in pairs]
        groups = defaultdict(list)
        for k,j in enumerate(self.owners):
            groups[self.sessions[j]].append(k)
        self.keys = list(groups)
        self.lex = Lexical(texts)
        self.session_lex = Lexical(["\n".join(texts[k] for k in ids) for ids in groups.values()])
        lengths = model.tokenizer(texts,add_special_tokens=True,verbose=False,return_length=True)["length"]
        self.vec = encode(model,texts)
        matrix = np.stack([self.vec[ids].mean(axis=0) for ids in groups.values()])
        self.centers = matrix/np.maximum(np.linalg.norm(matrix,axis=1,keepdims=True),1e-8)
        self.stats = dict(turns=len(texts),sessions=len(groups),truncated=sum(int(n>LIMIT) for n in lengths),
              text_bytes=sum(len(t.encode()) for t in texts),turn_bytes=self.vec.nbytes,
              session_bytes=self.centers.nbytes,build_s=perf_counter()-start)

    def retrieve(self,q,excluded):
        start = perf_counter()
        vec = encode(self.model,[q])[0]
        turns = order(fuse(self.vec@vec,self.lex.search(q)))
        sessions = order(fuse(self.centers@vec,self.session_lex.search(q)))
        a,b = grouped_order(turns,self.owners,self.sessions,[self.keys[s] for s in sessions],excluded)
        return a,b,perf_counter()-start


def identity(job,original):
    key,pairs,ranking,base,qa,_,i = job
    data = [MODEL_NAME,LIMIT,key,qa["question"],base["ids"],ranking,original,
            [[e.text for e in pair] for pair in pairs]]
    return sha256(json.dumps(data).encode()).hexdigest()


def main():
    import torch
    torch.set_num_threads(5)
    CACHE.mkdir(exist_ok=True)
    model = _load_model()
    model.max_seq_length = LIMIT
    encode(model,["warm up"])
    previous = None
    for n,job in enumerate(a5.jobs(a5.get_provider_tokenizer()),1):
        key,pairs,ranking,base,qa,_,i = job
        original = a5.read(a11.CACHE/(key+".json"))["pool"]
        path = CACHE/(key+".json")
        digest = identity(job,original)
        if path.exists():
            assert a5.read(path)["identity"]==digest
            continue
        history = key.rsplit("-",1)[0] if i is None else key
        if history!=previous:
            index = Index(pairs,"session" if i is None else "session_index",model)
            previous = history
        ids = set(base["ids"])
        excluded = {j for j,p in enumerate(pairs) if p[0].metadata["dialogue_id"] in ids}
        turn,session,seconds = index.retrieve(qa["question"],excluded)
        pair = [j for j in ranking if j not in excluded]
        k = len(original)
        mixed = interleave([pair,turn,session])
        pools = dict(original=original,pair=pair[:k],turn=turn[:k],session=session[:k],mixed=mixed[:k])
        assert all(len(p)==len(set(p))==k and not excluded.intersection(p) for p in pools.values())
        a5.lr.save(path,dict(history=history,identity=digest,stats=index.stats,lookup_s=seconds,pools=pools))
        if n%20==0 or i is not None:
            print(n,history,round(index.stats["build_s"],2),flush=True)
    assert n==250


if __name__=="__main__":
    main()
