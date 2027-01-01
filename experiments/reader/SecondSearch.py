"""D5. Paired lexical lookup, holding D4's local prompt, generation and initial ranking fixed."""
from functools import lru_cache
from hashlib import sha256
from time import perf_counter

from experiments.reader import ContextBudgets as d4
from experiments.reader.ContextBudgets import archive, d1, digest, generate

DEST = d4.DEST.parent/"d5"
CACHE = d4.CACHE.parent/"d5"
ARMS = ("small","wide","lookup")


def inputs():
    old = archive.read(d4.DEST/"freeze.json")
    assert old["source"] == sha256(d4.SOURCE.read_bytes()).hexdigest()
    assert old["system"] == d4.SYSTEM and old["options"] == d4.OPTIONS and old["model"] == d4.MODEL
    data = {s["sample_id"]:s for s in archive.read(d4.SOURCE)}
    for sid, indexes in old["selected"].items():
        sample = data[sid]
        pairs = archive.group(archive.conversation_entries(sample["conversation"]), "session")
        for j in indexes:
            key = f"{sid}-{j}"
            prior = archive.read(d4.CACHE/(key+".json"))
            assert prior["key"] == [sid,j]
            yield key, sid, sample["qa"][j], pairs, prior


def lookup(pairs, ranking, base, question, tok):
    start = perf_counter()
    keep = set(base["ids"])
    original = [i for i in ranking if pairs[i][0].metadata["dialogue_id"] in keep]
    assert d1.render(pairs,original)[0] == base["ids"]

    @lru_cache(None)
    def cost(i):
        return tok.count(d1.render(pairs,[i])[1])+1

    head, used = [], 0
    for i in original:
        if used+cost(i) > d1.FIRST+1:
            break
        used += cost(i)
        head.append(i)
    while head and tok.count(d1.render(pairs, head)[1]) > d1.FIRST:
        head.pop()
    first = tok.count(d1.render(pairs,head)[1])
    ready = perf_counter()
    visible = " ".join(archive.clean(e) for i in head for e in pairs[i])
    request = bool(d1.decide(question,visible))
    search_start = perf_counter()
    hits = archive.search(pairs,head,question,"lexical","session")
    pack_start = perf_counter()
    selected = d1.fill(head,hits,original[len(head):],cost,d1.CAP)
    while True:
        ids, text = d1.render(pairs,selected)
        n = tok.count(text)
        if n <= d1.CAP:
            break
        assert len(selected) > len(head)
        selected.pop()
    assert set(head) <= set(selected) and len(ids) == len(set(ids))
    elapsed = perf_counter()
    return dict(ids=ids,tokens=n,text=text,first=first,request=request,
                prefix_ms=round(1000*(ready-start),3),decision_ms=round(1000*(search_start-ready),3),
                search_ms=round(1000*(pack_start-search_start),3),pack_ms=round(1000*(elapsed-pack_start),3))


def main():
    tok = archive.get_provider_tokenizer()
    old = d4.freeze({s["sample_id"]:s for s in archive.read(d4.SOURCE)},tok)
    CACHE.mkdir(exist_ok=True,parents=True)
    spec = dict(d4=digest(old), first=d1.FIRST, cap=d1.CAP, mode="full lexical question",
                protocol=sha256((DEST/"protocol.md").read_bytes()).hexdigest())
    path = DEST/"freeze.json"
    if path.exists():
        assert archive.read(path) == spec
    else:
        archive.lp.save(path,spec)
    for n,(key,_,qa,pairs,prior) in enumerate(inputs(),1):
        path = CACHE/(key+".json")
        binding = digest([spec,key,prior])
        if path.exists():
            assert archive.read(path)["binding"] == binding
            continue
        base = prior["contexts"]["3200"]
        r = lookup(pairs,prior["ranking"],base,qa["question"],tok)
        text = r.pop("text")
        assert r["first"] == prior["decision"]["first"] and r["request"] == prior["decision"]["rule"]
        r.update(binding=binding, input_hash=digest([old,qa["question"],text]))
        identical = r["input_hash"] == base["input_hash"]
        if identical:
            r.update({k:base[k] for k in ("prompt","output","answer","stop","ms")})
        else:
            r.update(generate(qa["question"],text))
        archive.lp.save(path, dict(r,reused=identical))
        if n%10 == 0:
            print(n,flush=True)
    assert n == 80


if __name__ == "__main__":
    main()
