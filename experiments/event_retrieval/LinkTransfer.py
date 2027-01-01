"""C3. Transfer fixed C1/C2 same-session adjacency to LongMemEval S."""
from collections import Counter
from experiments.FrozenSources import historical_source
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

from experiments.event_retrieval import LinkedNotes as c1
from experiments.event_retrieval.LinkedNotes import a5, DialogueArchive
from experiments.archive_memory.LongMemEvalPairs import ROOT, DATA, lm, read, save
from Embeddings import MODEL_NAME

DEST = ROOT / "weekly result/2026-12-27/c3"
CACHE = ROOT / "instance/c3"
GROUPS = ("temporal-reasoning", "single-session-user", "knowledge-update")


def normalize(text):
    return " ".join(text.casefold().split())


def signatures(sample):
    for sid, turns in zip(sample["haystack_session_ids"], sample["haystack_sessions"]):
        yield sid, lm.sha([(t["role"], normalize(t["content"])) for t in turns])


def select(samples, excluded, n=12):
    families = {key.split("_abs")[0] for key in excluded}
    prior = [s for s in samples if s["question_id"].split("_abs")[0] in families]
    prior_ids = set()
    prior_text = set()
    questions = set()
    for s in prior:
        questions.add(normalize(s["question"]))
        for sid, sig in signatures(s):
            prior_ids.add(sid)
            prior_text.add(sig)
    # Exclude overlap in either direction between answer sessions and any prior session.
    new_ids, new_text = set(), set()
    ids, texts = set(prior_ids), set(prior_text)
    chosen, overlaps, counts = [], {}, Counter()
    for s in sorted(samples, key=lambda v: lm.sha(["c3-v1", v["question_id"]])):
        key = s["question_id"]
        family = key.split("_abs")[0]
        group = s["question_type"]
        question = normalize(s["question"])
        if (family in families or "_abs" in key or group not in GROUPS or
                counts[group] >= n or question in questions):
            continue
        sigs = list(signatures(s))
        all_ids = {i for i, _ in sigs}
        all_text = {h for _, h in sigs}
        answer_ids = set(s["answer_session_ids"])
        answer_text = {h for i, h in sigs if i in answer_ids}
        if (not answer_ids or not answer_ids <= all_ids or ids & answer_ids or texts & answer_text
                or new_ids & all_ids or new_text & all_text):
            continue
        chosen.append(s)
        overlaps[key] = dict(shared_ids=len(prior_ids & all_ids), shared_text=len(prior_text & all_text))
        counts[group] += 1
        ids.update(all_ids)
        texts.update(all_text)
        new_ids.update(answer_ids)
        new_text.update(answer_text)
        questions.add(question)
        families.add(family)
    if any(counts[g] != n for g in GROUPS):
        raise ValueError(counts)
    return chosen, overlaps


def cohort():
    old = ROOT / "weekly result/2026-12-26"
    a41 = read(old / "joint-transfer/cohort.json")
    a26 = read(old / "fresh-user-transfer/cohort.json")
    excluded = set(a41["excluded"] + sum(a41["selected"].values(), []) +
                   a26["assistant_reserve"] + a26["reserved_abstentions"])
    source = DATA / "longmemeval_s_cleaned.json"
    assert sha256(source.read_bytes()).hexdigest() == a41["source"]
    cases, overlaps = select(read(source), excluded)
    manifest = dict(source=a41["source"], excluded=sorted(excluded), selected=[s["question_id"] for s in cases],
                    groups=list(GROUPS), per_group=12, order="c3-v1", overlap=overlaps,
                    policy=historical_source(Path(c1.__file__))[1],
                    model=MODEL_NAME, cap=c1.CAP, head=c1.HEAD, anchors=c1.HOPS,
                    primary="adjacent vs unlinked on all 36", require="net gain and no group loss")
    DEST.mkdir(exist_ok=True, parents=True)
    path = DEST / "cohort.json"
    if path.exists():
        assert manifest == read(path)
    else:
        save(path, manifest)
    return cases, manifest


def run(s, tok, manifest):
    key = s["question_id"]
    entries = list(lm.history_entries(s))
    for e in entries:
        e.metadata["session"] = e.metadata["session_index"]
    pairs = a5.group(entries, "session_index")
    sessions = [p[0].metadata["session_index"] for p in pairs]
    path = CACHE / f"{key}.json"
    identity = lm.sha([manifest, key, tok.identity])
    if path.exists():
        base = read(path)
        assert base["identity"] == identity
        ranking = base["ranking"]
        index = SimpleNamespace(units=pairs, tokenizer=tok,
                                length=[tok.count("\n\n".join(e.text for e in p)) for p in pairs])
    else:
        index = DialogueArchive(entries, tok, width=2)
        ranking = index.rank(s["question"])[0]["fusion"]
        assert len(pairs) == len(index.units)
    assert sorted(ranking) == list(range(len(pairs)))
    graph = c1.controls([[] for _ in pairs], sessions, key)["adjacent"]
    adjusted, promoted = c1.promote(ranking, graph)
    assert sorted(adjusted) == sorted(ranking) and adjusted[:10] == ranking[:10]
    packs = {}
    def ident(e):
        return e.metadata["dialogue_id"]
    for mode, order in (("unlinked", ranking), ("adjacent", adjusted)):
        docs, tokens = DialogueArchive.pack(index, order, c1.CAP)
        ids = [ident(e) for e in docs]
        chosen = set(ids)
        assert len(ids) == len(chosen) and ids == [ident(e) for e in entries if ident(e) in chosen]
        assert tok.count("\n\n".join(e.text for e in docs)) == tokens <= 3200
        packs[mode] = chosen, tokens
        if mode == "unlinked":
            data = dict(key=key, identity=identity, ranking=ranking, ids=ids, tokens=tokens)
            if path.exists():
                assert data == base
            else:
                save(path, data)
    gold = a5.marked_ids(s)
    assert gold and gold <= set(map(ident,entries))
    original = packs["unlinked"][0]
    linked = {ident(e) for j in promoted for e in pairs[j]}
    for mode, (ids, tokens) in packs.items():
        yield dict(key=key, group=s["question_type"], mode=mode, required=len(gold),
                   complete=int(gold<=ids), found=len(ids&gold), tokens=tokens,
                   promoted=len(promoted) if mode=="adjacent" else 0, changed=int(ids!=original),
                   gained=len(gold & (ids-original)), lost=len(gold & (original-ids)),
                   via_link=len(gold & linked & (ids-original)), **manifest["overlap"][key])


def main():
    import torch
    torch.set_num_threads(4)
    CACHE.mkdir(exist_ok=True)
    cases, manifest = cohort()
    print("Frozen", len(cases), flush=True)
    tok = a5.get_provider_tokenizer()
    rows = []
    for n,s in enumerate(cases,1):
        rows.extend(run(s,tok,manifest))
        print(n,flush=True)
    summary = []
    for group in ("all", *GROUPS):
        for mode in ("unlinked","adjacent"):
            batch = [r for r in rows if r["mode"]==mode and group in ("all",r["group"])]
            scores = [r["complete"] for r in batch]
            if mode=="unlinked":
                baseline=scores
            counts = {k:sum(r[k] for r in batch) for k in ("complete","found","required","gained","lost","via_link","changed","promoted","tokens")}
            summary.append(dict(group=group,mode=mode,n=len(batch),**counts,**a5.paired(scores,baseline)))
    for name, records in (("cases",rows),("summary",summary)):
        with (DEST/f"{name}.csv").open("w",encoding="utf8",newline="") as f:
            writer = a5.csv.DictWriter(f,fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    print(summary[:2])


if __name__ == "__main__":
    main()
