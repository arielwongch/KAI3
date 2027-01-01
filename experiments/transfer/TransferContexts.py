"""A17 fresh LongMemEval comparison. Offline cohort freeze and context generation."""
from collections import defaultdict
from hashlib import sha256
from time import perf_counter
import json
from experiments.archive_memory import LongMemEvalPairs as lp
from experiments.packing import MessagePacking as mp
from experiments.ranking.EncodeTurns import gi,a5,a6,a10,a14,ce

lm = lp.lm
OUT = lp.ROOT/"instance/answer_transfer"
DEST = lp.ROOT/"weekly result/2026-12-21/answer-transfer"
ARMS = ("pairs3200","pairs6000","whole","first","overlap","single","adaptive")
VERSION = "a17-v1"
PRIMARY = ("single","whole")


def family(s):
    return s.split("_abs")[0]


def select(samples,excluded,manifest):
    by = defaultdict(list)
    seen = set(map(family,excluded))
    for s in samples:
        qid = s["question_id"]
        if family(qid) not in seen:
            by[s["question_type"],"_abs" in qid].append(s)
    selected = set()
    for abstain in (True,False):
        for kind,n in manifest["by_question_type"].items():
            count = manifest["abstention_by_question_type"].get(kind,0)
            quota = count if abstain else n-count
            rows = sorted(by[kind,abstain],key=lambda s:lm.sha([VERSION,s["question_id"]]))
            for s in rows:
                if not quota:
                    break
                key = family(s["question_id"])
                if key in seen:
                    continue
                selected.add(s["question_id"])
                seen.add(key)
                quota -= 1
            assert not quota,(kind,abstain)
    return [s for s in samples if s["question_id"] in selected]


def cohort():
    source = lp.DATA/"longmemeval_s_cleaned.json"
    manifest = lp.read(lp.DATA/"baseline50-manifest.json")
    assert sha256(source.read_bytes()).hexdigest()==manifest["source_file_sha256"]
    excluded = {k for path in lp.DATA.glob("*ids.json") for k in lp.read(path)}
    for path in lp.OLD.glob("*-????-????????????.json"):
        excluded.update(lp.read(path)["manifest"]["selected_ids"])
    cases = select(lp.read(source),excluded,manifest)
    assert len(cases)==50
    return cases,dict(version=VERSION,source=manifest["source_file_sha256"],
        excluded=sorted(excluded),selected=[s["question_id"] for s in cases],
        arms=list(ARMS),primary=list(PRIMARY),system=lm.sha(lm.ANSWER_SYSTEM),
        judge=lm.JUDGE_VERSION,model="deepseek-flash",renderer="ordinal-session-message-v1",
        settings=dict(context_limit=1000000,max_output_tokens=8192))


def render(entries,ids):
    keep = set(ids)
    lines,found = [],[]
    ordinal = defaultdict(int)
    for e in entries:
        session = e.metadata["session_index"]
        ordinal[session]+=1
        if mp.ident(e) in keep:
            found.append(mp.ident(e))
            prefix = f"[session {session+1} | {e.metadata['timestamp']} | message {ordinal[session]}]"
            lines.append(prefix+" "+e.text.partition("] ")[2])
    assert found==ids and len(keep)==len(ids)
    return "\n\n".join(lines)


def prepare(case,encoder,tok,model,limit):
    """Only dates, roles, conversation text and the query affect selection."""
    start = perf_counter()
    entries = list(lm.history_entries(case))
    for e in entries:
        e.metadata["session"] = e.metadata["session_index"]
    q = case["question"]
    model.max_seq_length = limit
    archive = lp.DialogueArchive(entries,tok,2)
    pairs = archive.units
    pair_build = perf_counter()-start
    start = perf_counter()
    ranks,_ = archive.rank(q)
    ranking = ranks["fusion"]
    rank_s = perf_counter()-start
    rows = {}
    for cap in (3200,6000):
        t = perf_counter()
        packed,count = archive.pack(ranking,cap)
        rows["pairs"+str(cap)] = dict(ids=[mp.ident(e) for e in packed],tokens=count,
                                       lookup=rank_s+perf_counter()-t)
    base = rows["pairs3200"]
    prior = set(base["ids"])
    original = [j for j in ranking if mp.ident(pairs[j][0]) in prior]
    field = "session_index"
    model.max_seq_length = gi.LIMIT
    index = gi.Index(pairs,field,model)
    t = perf_counter()
    turn,session,_ = index.retrieve(q,set(original))
    lead_pool = [j for j in ranking if j not in original]
    lex = [j for j in a5.search(pairs,original[:5],q,"lexical",field) if j not in original][:24]
    near = {j for k in original[:5] for j in (k-2,k-1,k+1,k+2)
            if 0<=j<len(pairs) and j not in original and pairs[j][0].metadata[field]==pairs[k][0].metadata[field]}
    k = len(near.union(lex))
    pool = gi.interleave([lead_pool[:k],turn[:k],session[:k]])[:k]
    assert k==len(pool) and not prior.intersection(mp.ident(e) for j in pool for e in pairs[j])
    docs = {j:"\n".join(map(a5.clean,pairs[j])) for j in pool}
    scores,_ = encoder.score(q,docs)
    shared = base["lookup"]+perf_counter()-t
    t = perf_counter()
    full = a10.Pack(pairs,original,q,tok,field)
    full_build = perf_counter()-t
    def pick(name,pack,since,extra=0):
        # Lead affects only legacy tie-breaking, not the A12 rank objective.
        row = a14.rerank(pack,pool,scores,None)
        rows[name] = dict(row,lookup=shared+extra+perf_counter()-since)
    pick("whole",full,perf_counter(),full_build)
    terms = set(a5.terms(q))
    def wordscore(e):
        return len(terms & set(a5.terms(a10.a9.spoken([e]))))
    for name,choose in (("first",lambda p:p[0]),("overlap",lambda p:max(p,key=wordscore))):
        t = perf_counter()
        view = list(pairs)
        for j in pool:
            view[j] = [choose(pairs[j])]
        pick(name,a10.Pack(view,original,q,tok,field),t)
    t = perf_counter()
    turns = {f"{j}.{i}":a5.clean(e) for j in pool if len(pairs[j])==2 for i,e in enumerate(pairs[j])}
    logits,_ = encoder.score(q,turns) if turns else ({},0)
    short = a10.Pack(mp.compact(pairs,pool,logits),original,q,tok,field)
    pick("single",short,t)
    t = perf_counter()
    restored = mp.restore(full,short,rows["single"],logits)
    rows["adaptive"] = dict(restored,lookup=rows["single"]["lookup"]+full_build+perf_counter()-t)
    for mode,r in rows.items():
        r["text"] = render(entries,r["ids"])
        r["reader_tokens"] = tok.count(r["text"])
        r["build"] = pair_build+(0 if mode.startswith("pairs") else index.stats["build_s"])
        assert 0<r["reader_tokens"]<=r["tokens"]<=(6000 if mode=="pairs6000" else 3200)
    return dict(rows=rows,qid=case["question_id"],pool=pool,limit=limit)


def main():
    OUT.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    cases,manifest = cohort()
    path = OUT/"manifest.json"
    if path.exists():
        assert lp.read(path)==manifest
    else:
        lp.save(path,manifest)
    lp.save(DEST/"cohort.json",manifest)
    tok = a5.get_provider_tokenizer()
    model = gi._load_model()
    limit = model.max_seq_length
    encoder = ce.Encoder()
    encoder.score("warm up",{0:"a short passage"})
    gi.encode(model,["warm up"])
    print("Frozen",len(cases),"limit",limit,flush=True)
    for n,case in enumerate(cases):
        path = OUT/f"context-{n:02d}.json"
        if path.exists():
            assert lp.read(path)["qid"]==case["question_id"]
            continue
        start = perf_counter()
        result = prepare(case,encoder,tok,model,limit)
        lp.save(path,result)
        print(n+1,round(perf_counter()-start,2),flush=True)


if __name__=="__main__":
    main()
