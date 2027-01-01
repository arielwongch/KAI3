"""A9. Route between frozen A8 first-feasible contexts. No network or new labels."""
import csv
import re
from time import perf_counter
from experiments.retrieval import SemanticRetrieval as a8
from experiments.retrieval.SemanticRetrieval import a5,a6

DEST = a8.DEST.parent / "adaptive-routing"
CACHE = a8.CACHE.parent / "routing"
ROUTES = ("lexical","neighbors","semantic")
POLICIES = ("exact","intent","adaptive")
NUMBER = re.compile(r"\b\d+(?:[./:-]\d+)*\b")
PHRASE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
COUNT = re.compile(r"\b(how (many|much|often|long|old)|total|sum|average|combined|difference|"
                   r"more than|less than|altogether|number of|count|earliest|latest|"
                   r"when|before|after|since|between|first|last|most recent|date)\b",re.I)
REPLY = re.compile(r"\b(say|said|tell|told|respond\w*|reaction|react\w*|reply|replied|"
                   r"ask\w*|suggest\w*|advice|advise\w*|recommend\w*|conversation)\b",re.I)


def anchors(text):
    names = re.sub(r"^(?:At|In|On|From|To|Did|Does|Is|Was|Has|Can|Will|When|Where|Who|What|Which|How)\s+","",text)
    values = NUMBER.findall(text)+a6.DATES.findall(text)+a6.NAMES.findall(names)
    values += [left or right for left,right in PHRASE.findall(text)]
    return {v.casefold() for v in values if v.strip()}


def unique_match(question,documents,lexical):
    if lexical is None:
        return False
    for phrase in sorted(anchors(question)):
        pattern = re.compile(r"(?<!\w)"+re.escape(phrase)+r"(?!\w)")
        if [j for j,text in documents.items() if pattern.search(text.casefold())]==[lexical]:
            return True
    return False


def route(question,documents,chosen):
    exact = unique_match(question,documents,chosen["lexical"])
    def decide(policy):
        if policy!="intent" and exact:
            return "lexical","exact"
        if policy!="exact":
            if COUNT.search(question) and chosen["lexical"] is not None:
                return "lexical","quantity_time"
            if REPLY.search(question) and chosen["neighbors"] is not None:
                return "neighbors","dialogue"
        return "semantic","fallback"
    return {p:decide(p) for p in POLICIES}


def spoken(pair):
    # Exclude IDs, speaker labels and session timestamps from exact matching.
    return "\n".join(e.text.partition("] ")[2].partition(": ")[2] for e in pair)


def run(job):
    key,pairs,ranking,base,qa,wide,i = job
    old = a5.read(a8.CACHE/(key+".json"))
    contexts = old["contexts"]
    for label,row in (("pairs3200",base),("pairs6000",wide)):
        assert contexts[label]==dict(ids=row["ids"],tokens=row["tokens"])
    prior = set(base["ids"])
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in prior]
    pool = set(old["lists"]["lexical"]+old["lists"]["neighbors"])
    assert not pool.intersection(original)
    start = perf_counter()
    choices = route(qa["question"],{j:spoken(pairs[j]) for j in pool},old["chosen"])
    elapsed = round(1000*(perf_counter()-start),4)
    a5.lr.save(CACHE/(key+".json"),dict(choices=choices,contexts={
        policy:contexts[arm] for policy,(arm,_) in choices.items()}))
    # Score only after routing. Never pass evidence metadata or IDs to the classifier.
    gold = (set(" ".join(qa.get("evidence",[])).split()) if qa["category"]!=5 else set()) if i is None else (
        set() if "_abs" in qa["question_id"] else a5.marked_ids(qa))
    result = dict(dataset="LoCoMo" if i is None else "LongMemEval",key=key,
                  required=len(gold),route_ms=elapsed)
    for mode in ("pairs3200","pairs6000","rrf",*ROUTES,*POLICIES):
        arm,reason = choices.get(mode,(mode,"control"))
        context = contexts[arm]
        ids = set(context["ids"])
        assert len(ids)==len(context["ids"]) and 0<context["tokens"]<=(6000 if mode=="pairs6000" else 3200)
        yield dict(**result,mode=mode,route=arm,reason=reason,tokens=context["tokens"],
                   found=len(gold & ids),complete=int(gold<=ids) if gold else "",
                   gained=len((ids-prior)&gold),lost=len((prior-ids)&gold))
    if i is None and gold-prior:
        # Separate LoCoMo discovery diagnostic. Do not change the routed candidates.
        extra = [j for j in a5.search(pairs,original[:5],qa["question"],"lexical","session")
                 if j not in original][:24]
        assert extra[:8]==old["lists"]["lexical"]
        nearby = {j for k in original[:5] for j in (k-2,k-1,k+1,k+2)
                  if 0<=j<len(pairs) and j not in original and
                  pairs[j][0].metadata["session"]==pairs[k][0].metadata["session"]}
        def discovery(indices):
            ids = {e.metadata["dialogue_id"] for j in indices for e in pairs[j]}
            return len(ids & (gold-prior))
        expanded = (pool|nearby).union(extra)
        def single(indices):
            return int(any(discovery([j])==len(gold-prior) for j in indices))
        yield dict(key=key,missing=len(gold-prior),single_original=single(pool),
                   single_expanded=single(expanded),original=discovery(pool),
                   lexical24=discovery(pool.union(extra)),radius2=discovery(pool|nearby),
                   expanded=discovery((pool|nearby).union(extra)))


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    DEST.mkdir(exist_ok=True)
    CACHE.mkdir(exist_ok=True)
    rows,discovery = [],[]
    for n,job in enumerate(a5.jobs(a5.get_provider_tokenizer()),1):
        for row in run(job):
            (rows if "mode" in row else discovery).append(row)
        if n%50==0:
            print(n,flush=True)
    assert len(rows)==2250 and len(discovery)==53
    export("cases.csv",rows)
    export("discovery.csv",discovery)


if __name__=="__main__":
    main()
