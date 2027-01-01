"""A10. Frozen A9 lead choice plus an optional complementary pair."""
import csv
from functools import lru_cache
from time import perf_counter
from experiments.retrieval import QueryRouting as a9
from experiments.retrieval.QueryRouting import a5,a6,a8

DEST = a9.DEST.parent / "multi-evidence"
CACHE = a9.CACHE.parent / "multi"
ARMS = ("single","next","complement")


def expand(pairs,original,question,old,field):
    lexical = [j for j in a5.search(pairs,original[:5],question,"lexical",field)
               if j not in original][:24]
    assert lexical[:8]==old["lists"]["lexical"]
    neighbors = list(dict.fromkeys(j for d in (1,2) for k in original[:5] for j in (k+d,k-d)
        if 0<=j<len(pairs) and j not in original and
        pairs[j][0].metadata[field]==pairs[k][0].metadata[field]))
    prior = [j for j in a5.search(pairs,original[:5],question,"neighbors",field) if j not in original]
    assert prior[:8]==old["lists"]["neighbors"] and neighbors[:len(prior)]==prior
    return a8.fusion([lexical,neighbors])


def complement(first,other,terms,sessions,query):
    """Require topic overlap and reward extra question words and distinct sessions."""
    a,b = terms[first],terms[other]
    if not b & query:
        return 0
    novel = len((b-a) & query)
    separate = sessions[first]!=sessions[other]
    if not novel and not (separate and len(b & query)>=2 and b-a):
        return 0
    return 2*novel+int(separate)


class Pack:
    def __init__(self,pairs,original,question,tok,field,cap=3200):
        self.pairs,self.original,self.tok,self.cap = pairs,original,tok,cap
        self.query = set(a5.terms(question))
        self.terms = [set(a5.terms(a9.spoken(p))) for p in pairs]
        self.sessions = [p[0].metadata[field] for p in pairs]
        self.known = self.cover(original)
        self.cost = lru_cache(None)(lambda i:tok.count("\n\n".join(e.text for e in pairs[i]))+1)
        self.base = self.render(original)
        self.try_pack = lru_cache(None)(self._try_pack)

    def cover(self,indices):
        return self.query.intersection(set().union(*(self.terms[j] for j in indices)))

    def render(self,indices):
        entries = [e for i in sorted(indices) for e in self.pairs[i]]
        return dict(ids=[e.metadata["dialogue_id"] for e in entries],
                    tokens=self.tok.count("\n\n".join(e.text for e in entries)))

    def _try_pack(self,added):
        if len(added)>2 or len(set(added))!=len(added) or set(added).intersection(self.original):
            raise ValueError("Expected up to two unseen pairs")
        size = sum(map(self.cost,added))
        if size>800:
            return None
        keep = self.original.copy()
        estimate = self.base['tokens'] + size
        for j in [None]+list(reversed(self.original[1:])):
            if j is not None:
                trial = [k for k in keep if k!=j]
                if not self.known<=self.cover(trial+list(added)):
                    continue
                keep = trial
                estimate -= self.cost(j)
            if estimate>self.cap+len(self.original)+3:
                continue
            result = self.render(keep+list(added))
            if result["tokens"]<=self.cap:
                return dict(**result,added=added,incoming=size,evicted=len(self.original)-len(keep))
        return None

    def select(self,pool,lead):
        order = ([lead] if lead is not None else [])+[i for i in pool if i!=lead]
        first = next((i for i in order if self.try_pack((i,)) is not None),None)
        one = self.try_pack(()) if first is None else self.try_pack((first,))
        if first is None:
            return {arm:one for arm in ARMS}
        rest = [i for i in pool if i!=first]
        def choose(indices):
            for i in indices:
                row = self.try_pack((first,i))
                if row is not None:
                    return row
            return one
        scores = {i:complement(first,i,self.terms,self.sessions,self.query) for i in rest}
        ranked = sorted((i for i in rest if scores[i]),key=lambda i:-scores[i])
        return dict(single=one,next=choose(rest),complement=choose(ranked))


def run(job,tok):
    key,pairs,ranking,base,qa,wide,i = job
    old = a5.read(a8.CACHE/(key+".json"))
    router = a5.read(a9.CACHE/(key+".json"))
    route = router["choices"]["adaptive"][0]
    lead = old["chosen"][route]
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    field = "session" if i is None else "session_index"
    start = perf_counter()
    pool = expand(pairs,original,qa["question"],old,field)
    assert lead is None or lead in pool
    pack = Pack(pairs,original,qa["question"],tok,field)
    assert pack.base==dict(ids=base["ids"],tokens=base["tokens"])
    rows = pack.select(pool,lead)
    elapsed = round(1000*(perf_counter()-start),2)
    a5.lr.save(CACHE/(key+".json"),dict(pool=pool,lead=lead,rows=rows))
    # Diagnostic only. Disjoint pairs give a unique set of required additions.
    if i is None:
        gold = set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()
    else:
        gold = set() if "_abs" in qa["question_id"] else a5.marked_ids(qa)
    missing = gold-prior
    needed = tuple(j for j in pool if any(e.metadata["dialogue_id"] in missing for e in pairs[j]))
    seen = {e.metadata["dialogue_id"] for j in needed for e in pairs[j]} & missing
    diagnosis = "covered" if gold else "unmarked"
    if missing:
        if seen!=missing:
            diagnosis = "partial" if seen else "absent"
        elif len(needed)>2:
            diagnosis = "over_two"
        elif sum(map(pack.cost,needed))>800:
            diagnosis = "oversize"
        else:
            trial = pack.try_pack(needed)
            diagnosis = ("protected" if trial is None else "eviction" if not gold<=set(trial["ids"])
                         else "fits_"+str(len(needed)))
    rows.update(pairs3200=base,pairs6000=wide,adaptive=router["contexts"]["adaptive"])
    for mode,row in rows.items():
        ids = set(row["ids"])
        assert len(ids)==len(row["ids"]) and 0<row["tokens"]<=(6000 if mode=="pairs6000" else 3200)
        yield dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,mode=mode,route=route,
                   required=len(gold),found=len(ids & gold),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-prior)&gold),lost=len((prior-ids)&gold),
                   incoming=row.get("incoming",""),added=len(row["added"]) if mode in ARMS else "",
                   evicted=row.get("evicted",""),tokens=row["tokens"],pool=len(pool),
                   missing=len(missing),discovered=len(seen),diagnosis=diagnosis,
                   matches_a9=int(ids==set(rows["adaptive"]["ids"])),replay_ms=elapsed)


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    tok = a5.get_provider_tokenizer()
    counts = a6.Counts(tok)
    rows = []
    for n,job in enumerate(a5.jobs(tok),1):
        rows.extend(run(job,counts))
        if n%25==0:
            print(n,flush=True)
    assert len(rows)==1500 and len({r["key"] for r in rows})==250
    export("cases.csv",rows)


if __name__=="__main__":
    main()
