"""C2. Query-filtered one-hop expansion on LoCoMo questions outside A3/C1."""
import csv
from hashlib import sha256
import json
from statistics import mean

from experiments.event_retrieval import LinkedNotes as c1
from experiments.reader import ActiveLookup as d1
from experiments.event_retrieval.LinkedNotes import a5, DialogueArchive, spoken

DEST = c1.DEST.parent / "c2"
MODES = ("unlinked", "linked", "adjacent", "selective", "d1")


def normalize(text):
    return " ".join(text.casefold().split())


def sample_ids(sid, questions, excluded, n=20):
    seen = set(excluded)
    selected = []
    order = sorted(range(len(questions)), key=lambda j: sha256(f"C2:{sid}:{j}".encode()).digest())
    for j in order:
        key = normalize(questions[j])
        if key not in seen:
            selected.append(j)
            seen.add(key)
            if len(selected) == n:
                return selected
    raise ValueError("Insufficient distinct questions")


def selective(ranking, graph, terms, query):
    eligible = [[] for _ in graph]
    for i in ranking[:c1.HOPS]:
        eligible[i] = [j for j in graph[i]
                       if (query & terms[j] & terms[i]) and ((query & terms[j]) - terms[i])]
    return c1.promote(ranking, eligible)


def lookup(pairs, ranking, base, question, tok):
    original = [j for j in ranking if pairs[j][0].metadata["dialogue_id"] in base]
    def cost(j):
        return tok.count(d1.render(pairs, [j])[1])+1
    head, used = [], 0
    for j in original:
        if used + cost(j) > d1.FIRST + 1:
            break
        head.append(j)
        used += cost(j)
    while head and tok.count(d1.render(pairs, head)[1]) > d1.FIRST:
        head.pop()
    visible = " ".join(a5.clean(e) for j in head for e in pairs[j])
    if not d1.decide(question, visible):
        return original, 0
    hits = a5.search(pairs, head, question, "lexical", "session")
    chosen = d1.fill(head, hits, original[len(head):], cost, c1.CAP)
    while tok.count(d1.render(pairs, chosen)[1]) > c1.CAP:
        assert len(chosen) > len(head)
        chosen.pop()
    return chosen, 1


def run(sample, heldout, tok, cache):
    sid = sample["sample_id"]
    archive = DialogueArchive(a5.conversation_entries(sample["conversation"]), tok, width=2)
    pairs = archive.units
    sessions = [p[0].metadata["session"] for p in pairs]
    docs = [spoken(p) for p in pairs]
    terms = [set(a5.terms(d)) for d in docs]
    graph = c1.links(docs, sessions)
    controls = c1.controls(graph, sessions, sid)
    all_ids = [e.metadata["dialogue_id"] for p in pairs for e in p]
    assert len(all_ids) == len(set(all_ids))
    for j in heldout:
        qa = sample["qa"][j]
        query = qa["question"]
        ranking = archive.rank(query)[0]["fusion"]
        packs = {}
        for mode in MODES:
            promoted, calls = [], 0
            if mode == "d1":
                chosen, calls = lookup(pairs, ranking, packs["unlinked"][0], query, tok)
                ids, text = d1.render(pairs, chosen)
                tokens = tok.count(text)
            else:
                if mode == "selective":
                    order, promoted = selective(ranking, graph, terms, set(a5.terms(query)))
                else:
                    order, promoted = c1.promote(ranking, controls[mode])
                assert sorted(order) == list(range(len(pairs)))
                entries, tokens = archive.pack(order, c1.CAP)
                ids = [e.metadata["dialogue_id"] for e in entries]
            selected = set(ids)
            assert 0 < tokens <= c1.CAP and len(ids) == len(selected)
            assert ids == [i for i in all_ids if i in selected]
            if mode == "unlinked":
                cache.append(dict(sid=sid, index=j, ranking=ranking, ids=ids, tokens=tokens))
            packs[mode] = selected, promoted, tokens, calls
        # Score only once the five contexts have been fixed.
        gold = set(" ".join(qa.get("evidence", [])).split()) if qa["category"] != 5 else set()
        base = packs["unlinked"][0]
        for mode, (selected, promoted, tokens, calls) in packs.items():
            targets = {e.metadata["dialogue_id"] for k in promoted for e in pairs[k]}
            yield dict(sid=sid, index=j, mode=mode, category=qa["category"], required=len(gold),
                       absent=len(gold.difference(all_ids)), found=len(selected & gold),
                       complete=int(gold <= selected) if gold else "", changed=int(base != selected),
                       gained=len((selected-base) & gold), lost=len((base-selected) & gold),
                       via_link=len((selected-base) & gold & targets), promoted=len(promoted),
                       searches=calls, tokens=tokens, added=" ".join(sorted(selected-base)),
                       removed=" ".join(sorted(base-selected)))


def summarize(rows):
    for label, subset in (("all", rows), ("multiple", [r for r in rows if r["required"] > 1]),
                          ("single", [r for r in rows if r["required"] == 1])):
        for mode in MODES:
            batch = [r for r in subset if r["mode"] == mode]
            scores = [r["complete"] for r in batch if r["required"]]
            if mode == "unlinked":
                baseline = scores
            paired = a5.paired(scores, baseline)
            assert sum(scores)-sum(baseline) == paired["wins"]-paired["losses"]
            totals = {k:sum(r[k] for r in batch) for k in
                      ("found","required","absent","changed","gained","lost","via_link","promoted","searches")}
            yield dict(subset=label, mode=mode, n=len(batch), annotated=len(scores), complete=sum(scores),
                       **paired, **totals, mean_tokens=round(mean(r["tokens"] for r in batch), 2))


def main():
    tok = a5.get_provider_tokenizer()
    assert tok.identity == a5.read(a5.OUT / "pair_budgets.json")["tokenizer"]
    prior = a5.read(a5.BASE / "dataset.json")
    source = a5.read(a5.ROOT / "data/locomo/locomo10.json")
    excluded = {normalize(q["question"]) for s in prior for q in s["qa"]}
    old = {s["sample_id"]:s for s in prior}
    rows, cache = [], []
    for sample in source:
        sid = sample["sample_id"]
        assert sample["conversation"] == old[sid]["conversation"]
        questions = [q["question"] for q in sample["qa"]]
        selected = sample_ids(sid, questions, excluded)
        assert not {normalize(questions[j]) for j in selected} & excluded
        rows.extend(run(sample, selected, tok, cache))
        print(sid, len(rows), flush=True)
    assert len(rows) == 1000 and len(cache) == 200
    DEST.mkdir(parents=True, exist_ok=True)
    local = a5.ROOT / "instance/c2"
    local.mkdir(parents=True, exist_ok=True)
    (local/"rankings.json").write_text(json.dumps(cache, separators=(",", ":"))+"\n", encoding="utf8")
    for name, results in (("cases", rows), ("summary", list(summarize(rows)))):
        with (DEST/f"{name}.csv").open("w", newline="", encoding="utf8") as f:
            writer = csv.DictWriter(f, fieldnames=list(results[0]))
            writer.writeheader()
            writer.writerows(results)


if __name__ == "__main__":
    main()
