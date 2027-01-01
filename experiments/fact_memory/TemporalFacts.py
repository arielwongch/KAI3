"""B1 offline synthetic observation-time probes. See the frozen protocol."""
import csv
from dataclasses import asdict
import json
from pathlib import Path
from time import perf_counter

from DialogueArchive import DialogueArchive
from Embeddings import LocalEmbeddings
from FactStore import FactStore
from MemoryContext import get_benchmark_tokenizer
from MemoryEntry import MemoryEntry
from Reranker import LocalReranker
from TemporalFactStore import TemporalFactStore

OUT = Path(__file__).resolve().parents[2] / "weekly result/2026-12-27/b1"
FIELDS = {
    "home city": ("Leeds", "York", "Bath"),
    "office location": ("Paris", "Lyon", "Nice"),
    "preferred drink": ("tea", "coffee", "water"),
    "usual commute": ("train", "bus", "bicycle"),
    "favourite sport": ("cricket", "tennis", "golf"),
    "meeting day": ("Monday", "Tuesday", "Friday"),
    "lunch venue": ("Pine", "Oak", "Elm"),
    "phone brand": ("Apple", "Nokia", "Samsung"),
}
KINDS = ("change", "correction", "retraction", "unchanged", "unknown")
MODES = ("pairs", "current", "versions", "view")
CHANGED = KINDS[:3]


def timeline(field, values, kind):
    a, b, c = values
    yield ("add", field, a) if kind != "unknown" else ("noop", field, None)
    yield "add", "travel city", "Durham"
    yield ("supersede", field, b) if kind in CHANGED else ("noop", field, None)
    yield "add", "preferred snack", "fruit"
    final = {"change": ("supersede", c), "correction": ("correct", c),
             "retraction": ("retract", None)}
    op, value = final.get(kind, ("noop", None))
    yield op, field, value
    yield "add", "workshop day", "Thursday"


def pair(day, op, field, value):
    phrase = {"add": "My", "correct": "Correction, my", "supersede": "From today my"}
    if op == "noop":
        text = f"Could we discuss my {field} later?"
    elif op == "retract":
        text = f"I withdraw my claim about my {field}."
    else:
        text = f"{phrase[op]} {field} is {value}."
    for role, line in (("user", text), ("assistant", "Understood.")):
        yield MemoryEntry(f"[{role}] {line}", dict(
            speaker=role, dialogue_id=f"{role}-{day}", timestamp=f"2026-01-{day:02d}", session=day))


def scripted(event, temporal):
    op, field, value = event

    def extract(_, payload):
        data = json.loads(payload)
        ops = []
        if op != "noop":
            records = data["versions" if temporal else "current_facts"]
            action = op if temporal else {"add": "add", "retract": "remove"}.get(op, "replace")
            update = dict(op=action)
            if op != "add":
                active = [r["id"] for r in records if r["text"].startswith(field + " = ")
                          and r.get("metadata", {}).get("status", "current") == "current"]
                update["id"], = active
            if value is not None:
                update["text"] = f"{field} = {value}"
                if temporal:
                    update["supporting_version_ids"] = []
            if temporal:
                update["source_ids"] = [data["turn"]["metadata"]["dialogue_id"]]
            ops.append(update)
        return json.dumps({"operations": ops}), None, None
    return extract


def active(m, day):
    stop = m["observed_until"]
    return m["observed_from"]["session"] <= day and (not stop or day < stop["session"])


def read(sources, field, cutoff):
    # Dialogue statements have a controlled grammar. No expected answer enters the reader.
    for e in sorted(sources, key=lambda s: -s.metadata["session"]):
        if e.metadata["speaker"] != "user" or e.metadata["session"] > cutoff:
            continue
        if e.text.endswith(f"withdraw my claim about my {field}."):
            return None, e.metadata["dialogue_id"]
        marker = f" {field} is "
        if marker in e.text:
            return e.text.split(marker)[1].rstrip("."), e.metadata["dialogue_id"]
    return None, None


def ingest(events, embedder, reranker, tok):
    current = FactStore(embedder=embedder, reranker=reranker, candidate_k=8)
    versions = TemporalFactStore(embedder=embedder, reranker=reranker, candidate_k=8)
    turns = []
    elapsed = dict(current=0., versions=0.)
    snapshots = {}
    for day, event in enumerate(events, 1):
        user, assistant = pair(day, *event)
        turns.extend([user, assistant])
        for label, store in (("current", current), ("versions", versions)):
            store.extractor = scripted(event, label == "versions")
            start = perf_counter()
            store.write(user)
            elapsed[label] += perf_counter()-start
        snapshots[day] = {r["text"] for r in current.inspect()["entries"]}
    start = perf_counter()
    archive = DialogueArchive(turns, tok, width=2, embedder=embedder)
    elapsed["pairs"] = perf_counter()-start
    elapsed["view"] = elapsed["versions"]
    records = versions.inspect()["entries"]
    for day, expected in snapshots.items():
        assert expected == {r["text"] for r in records if active(r["metadata"], day)}
    by_id = {e.metadata["dialogue_id"]: e for e in turns}
    facts = current.inspect()["entries"]
    for r in records + facts:
        m = r["metadata"]
        source = by_id[m["source"]["dialogue_id"]]
        assert m["source_text"] == source.text and " " + r["text"].replace(" = ", " is ") + "." in source.text
        if "source_ids" in m:
            assert m["source_ids"] == [m["source"]["dialogue_id"]]
    payload = dict(pairs=[asdict(e) for e in turns], current=facts, versions=records, view=records)
    sizes = {k: len(json.dumps(v, separators=(",", ":")).encode()) for k, v in payload.items()}
    return archive, current, versions, by_id, elapsed, sizes


def lookup(state, mode, question, day, reranker, tok):
    archive, current, versions, by_id, _, _ = state
    if mode == "pairs":
        pool = archive.rank(question)[0]["fusion"][:8]
        scores = reranker.score(question, [archive.text[i] for i in pool])
        ranked = sorted(zip(pool, scores), key=lambda p: -p[1])
        docs, count = archive.pack([i for i, _ in ranked[:2]], 3200)
        return docs, count
    store = current if mode == "current" else versions
    candidates = store.retrieve(question, k=8)
    if mode == "view":
        candidates = [e for e in candidates if active(e.metadata, day)]
    docs = []
    for entry in candidates[:2]:
        m = entry.metadata
        # A withdrawn assertion's status includes the transition source ID.
        if m.get("status") == "retracted" and m["observed_until"]["session"] <= day:
            docs.append(by_id[m["transition_source_ids"][0]])
        else:
            docs.append(MemoryEntry(m["source_text"], m["source"]))
    count = tok.count("\n\n".join(e.text for e in docs))
    assert count <= 3200
    return docs, count


def evaluate(field, values, kind, embedder, reranker, tok):
    state = ingest(timeline(field, values, kind), embedder, reranker, tok)
    for when, day in (("historical", 2), ("now", 6)):
        label = "as reported by January 2" if day == 2 else "now"
        question = f"What is my {field} {label}?"
        expected = values[0] if kind != "unknown" else None
        if day == 6 and kind in CHANGED:
            expected = None if kind == "retraction" else values[2]
        source = None if expected is None else ("user-5" if day == 6 and kind in CHANGED else "user-1")
        for mode in MODES:
            start = perf_counter()
            docs, count = lookup(state, mode, question, day, reranker, tok)
            answer, cited = read(docs, field, day)
            ms = (perf_counter()-start)*1000
            if cited:
                assert state[3][cited].metadata["session"] <= day
            if mode == "view":
                assert all(e.metadata["session"] <= day for e in docs)
            yield dict(field=field, kind=kind, when=when, mode=mode, expected=expected,
                       answer=answer, source=source, cited=cited, correct=int(expected == answer),
                       unsupported=int(expected is None and answer is not None),
                       stale=int(day == 6 and kind in CHANGED and answer in values[:2]),
                       wrong_source=int(answer == expected and answer is not None and cited != source),
                       tokens=count, read_ms=round(ms, 3), build_ms=round(1000*state[4][mode], 3),
                       payload_bytes=state[5][mode], retrieved=" ".join(e.metadata["dialogue_id"] for e in docs))


def summary(rows, mode):
    group = [r for r in rows if r["mode"] == mode]
    current = [r for r in group if r["when"] == "now"]
    historical = [r for r in group if r["when"] == "historical"]
    assert len(current) == len(historical) == 40
    def mean(key):
        return round(sum(r[key] for r in group)/len(group), 2)
    return dict(mode=mode, now=sum(r["correct"] for r in current),
                historical=sum(r["correct"] for r in historical),
                stale=sum(r["stale"] for r in current),
                abstain=sum(r["answer"] is None and r["expected"] is None for r in group),
                false_claim=sum(r["unsupported"] for r in group),
                wrong_source=sum(r["wrong_source"] for r in group),
                supported_correct=sum(r["correct"] for r in group if r["expected"] is not None),
                wordpieces=mean("tokens"), build_ms=mean("build_ms"), read_ms=mean("read_ms"),
                bytes=mean("payload_bytes"))


def passes(view, baseline):
    return (baseline["stale"] - view["stale"] >= 3 and
            view["historical"] >= baseline["historical"] - 2 and
            view["false_claim"] <= baseline["false_claim"] and not view["wrong_source"])


def main():
    tok, emb, ranker = get_benchmark_tokenizer(), LocalEmbeddings(), LocalReranker()
    emb.embed(["warmup"])
    ranker.score("warmup", ["warmup"])
    rows = [r for field, values in FIELDS.items() for kind in KINDS
            for r in evaluate(field, values, kind, emb, ranker, tok)]
    stats = [summary(rows, mode) for mode in MODES]
    for name, records in (("cases", rows), ("summary", stats)):
        with (OUT / (name + ".csv")).open("w", newline="", encoding="utf8") as handle:
            writer = csv.DictWriter(handle, fieldnames=records[0], lineterminator="\n")
            writer.writeheader()
            writer.writerows(records)
    print(stats)
    print("Pass", all(passes(stats[-1], stats[i]) for i in (0, 2)))


if __name__ == "__main__":
    main()
