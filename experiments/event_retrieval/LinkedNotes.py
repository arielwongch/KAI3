"""C1. Fixed LoCoMo notes with query-independent links. Offline, no reader calls."""
import csv
import json
from hashlib import sha256
from random import Random
from statistics import mean
from time import perf_counter
from types import SimpleNamespace

from experiments.retrieval import Iterative as a5
from DialogueArchive import DialogueArchive
from experiments.retrieval.QueryRouting import spoken

DEST = a5.ROOT / "weekly result/2026-12-27/c1"
MODES = ("unlinked", "linked", "shuffled", "adjacent")
CAP, HEAD, HOPS, DEGREE = 3200, 10, 4, 4


def links(documents, sessions):
    """Point to the strongest cross-session neighbors. Empty documents have no edges."""
    from sklearn.feature_extraction.text import TfidfVectorizer
    if not any(a5.terms(d) for d in documents):
        return [[] for d in documents]
    matrix = TfidfVectorizer(analyzer=a5.terms, sublinear_tf=True).fit_transform(documents)
    similarities = (matrix @ matrix.T).tocsr()
    graph = []
    for i in range(len(documents)):
        s = slice(similarities.indptr[i], similarities.indptr[i + 1])
        eligible = [(round(w, 10), j) for w, j in zip(similarities.data[s], similarities.indices[s])
                    if sessions[i] != sessions[j] and w > 0]
        graph.append([int(j) for _, j in sorted(eligible, key=lambda v: (-v[0], v[1]))[:DEGREE]])
    return graph


def controls(graph, sessions, sid):
    rng = Random("C1:" + sid)
    shuffled, adjacent = [], []
    for i, edges in enumerate(graph):
        other = [j for j, s in enumerate(sessions) if s != sessions[i]]
        shuffled.append(rng.sample(other, len(edges)))
        adjacent.append([j for d in (1, 2) for j in (i - d, i + d)
                         if 0 <= j < len(sessions) and sessions[i] == sessions[j]])
    return {"unlinked": [[] for _ in graph], "linked": graph,
            "shuffled": shuffled, "adjacent": adjacent}


def promote(ranking, graph):
    """One target per anchor in the original top four. Never traverse promoted notes."""
    first = ranking[:HEAD]
    chosen = []
    for seed in ranking[:HOPS]:
        for target in graph[seed]:
            if target not in first and target not in chosen:
                chosen.append(target)
                break
    tail = [j for j in ranking[HEAD:] if j not in chosen]
    return first + chosen + tail, chosen


def export(name, records):
    with (DEST/name).open("w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, list(records[0]))
        w.writeheader()
        w.writerows(records)


def main():
    plan = a5.read(a5.OUT / "pair_budgets.json")
    tok = a5.get_provider_tokenizer()
    assert tok.identity == plan["tokenizer"]
    controls3200 = {(r["sid"], r["j"]): r for r in plan["rows"] if r["budget"] == CAP}
    cases, costs = [], []
    for sample in a5.read(a5.BASE / "dataset.json"):
        sid = sample["sample_id"]
        pairs = a5.group(a5.conversation_entries(sample["conversation"]), "session")
        lengths = [tok.count("\n\n".join(e.text for e in p)) for p in pairs]
        archive = SimpleNamespace(units=pairs, length=lengths, tokenizer=tok)
        ids = [[e.metadata["dialogue_id"] for e in p] for p in pairs]
        sessions = [p[0].metadata["session"] for p in pairs]
        start = perf_counter()
        graph = links([spoken(p) for p in pairs], sessions)
        build_ms = round((perf_counter()-start)*1000, 2)
        encoded = json.dumps(graph, separators=(",", ":")).encode()
        costs.append(dict(sid=sid, notes=len(graph), edges=sum(map(len, graph)),
                          graph_bytes=len(encoded), graph_sha256=sha256(encoded).hexdigest(),
                          build_ms=build_ms))
        graphs = controls(graph, sessions, sid)
        for r in plan["rankings"]:
            if r["sid"] != sid:
                continue
            ranking = r["ranking"]
            assert sorted(ranking) == list(range(len(pairs)))
            original = controls3200.pop((sid, r["j"]))
            packs = {}
            for mode in MODES:
                start = perf_counter()
                candidates, promoted = promote(ranking, graphs[mode])
                assert len(candidates) == len(set(candidates)) == len(pairs)
                entries, tokens = DialogueArchive.pack(archive, candidates, CAP)
                elapsed = (perf_counter()-start)*1000
                source = [e.metadata["dialogue_id"] for e in entries]
                assert len(set(source)) == len(source) and tokens <= CAP
                if mode == "unlinked":
                    assert source == original["ids"] and tokens == original["tokens"]
                packs[mode] = (set(source), promoted, tokens, elapsed)
            # Only now consult labels.
            qa = sample["qa"][r["j"]]
            assert qa["question"] == r["question"]
            gold = set(" ".join(qa.get("evidence", [])).split()) if qa["category"] != 5 else set()
            base = packs["unlinked"][0]
            for mode, (found, promoted, tokens, elapsed) in packs.items():
                targets = {i for j in promoted for i in ids[j]}
                cases.append(dict(sid=sid, index=r["j"], category=qa["category"], mode=mode,
                                  required=len(gold), found=len(found & gold),
                                  complete=int(gold <= found) if gold else "",
                                  gained=len(gold & (found-base)), lost=len(gold & (base-found)),
                                  changed=int(found != base), promoted=len(promoted),
                                  gained_via_links=len(targets & gold & (found-base)),
                                  tokens=tokens, pack_ms=round(elapsed, 3),
                                  added=" ".join(sorted(found-base)), removed=" ".join(sorted(base-found))))
        print(sid, len(cases), flush=True)
    assert not controls3200 and len(cases) == 800
    summary = []
    for name, subset in (("all", cases), ("multiple", [c for c in cases if c["required"] > 1]),
                         ("single", [c for c in cases if c["required"] == 1])):
        for mode in MODES:
            rows = [c for c in subset if c["mode"] == mode]
            scores = [c["complete"] for c in rows if c["required"]]
            if mode == "unlinked":
                baseline = scores
            totals = {k: sum(r[k] for r in rows) for k in
                      ("found", "required", "gained", "lost", "gained_via_links", "changed", "promoted")}
            summary.append(dict(subset=name, mode=mode, n=len(rows), annotated=len(scores),
                                complete=sum(scores), **totals, **a5.paired(scores, baseline),
                                mean_tokens=round(mean(c["tokens"] for c in rows), 2),
                                mean_pack_ms=round(mean(c["pack_ms"] for c in rows), 3)))
    DEST.mkdir(parents=True, exist_ok=True)
    export("summary.csv", summary)
    export("cases.csv", cases)
    export("graphs.csv", costs)


if __name__ == "__main__":
    main()
