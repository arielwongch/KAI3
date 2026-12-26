"""Paired retrieval on the exact LongMemEval S-cleaned baseline50 cohort."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import LongMemEval as lm
from Compaction import get_provider_tokenizer
from DialogueArchive import DialogueArchive

DATA = ROOT / "data/longmemeval"
OLD = ROOT / "instance/longmemeval"
OUT = ROOT / "instance/longmem_pairs"
CAPS = (3200, 6000)


def read(path):
    with path.open(encoding="utf8") as f:
        return json.load(f)


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, ensure_ascii=False), encoding="utf8")
    tmp.replace(path)


def cohort():
    ref = read(next(OLD.glob("8777f76c-*-????????????.json")))
    m = ref["manifest"]
    assert ref["status"] == "completed" and m["options"]["modules"] == ["full_context"]
    assert m["answer_prompt_sha256"] == lm.sha(lm.ANSWER_SYSTEM)
    assert m["renderer"] == lm.RENDERER and m["judge_version"] == lm.JUDGE_VERSION
    assert m["reader_model"] == m["judge_model"] == "deepseek-flash"
    assert m["reader_settings"] == dict(thinking="enabled", reasoning_effort="low",
                                        max_tokens=8192, max_transport_attempts=5)
    assert m["judge_settings"] == dict(thinking="disabled", reasoning_effort="low",
        temperature=0, max_tokens=32, max_transport_attempts=5)
    path = DATA / "longmemeval_s_cleaned.json"
    assert sha256(path.read_bytes()).hexdigest() == m["source_file_sha256"]
    ids = set(read(DATA / "baseline50-ids.json"))
    samples = [s for s in read(path) if s["question_id"] in ids]
    assert len(samples) == len(ids) == 50 and [s["question_id"] for s in samples] == m["selected_ids"]
    for s, c in zip(samples, ref["cases"]):
        assert s["question_id"] == c["question_id"]
        assert lm.sha([vars(e) for e in lm.history_entries(s)]) == c["history_sha256"]
    return samples, ref


def build(sample, ref, tok, pos):
    source = ref["cases"][pos]
    path = OUT / f"history-{pos:02d}.json"
    identity = lm.sha([source["history_sha256"], sample["question"], CAPS, tok.identity])
    if path.exists():
        frozen = read(path)
        assert frozen["identity"] == identity
        return frozen
    start = perf_counter()
    entries = list(lm.history_entries(sample))
    # Use session occurrence for grouping, retaining the original display text.
    for e in entries:
        e.metadata["session"] = e.metadata["session_index"]
    index = DialogueArchive(entries, tok, 2)
    assert all(len({e.metadata["session_index"] for e in u}) == 1 for u in index.units)
    build_seconds = perf_counter()-start
    ranking, timing = index.rank(sample["question"])
    order = ranking["fusion"]
    result = dict(identity=identity, qid=sample["question_id"], history=source["history_sha256"],
                  index_seconds=build_seconds, vector_bytes=index.vectors.nbytes,
                  text_bytes=sum(len(e.text.encode()) for e in entries), pairs=len(index.units),
                  rank_seconds=sum(timing), ranking=order, rows=[])
    for cap in CAPS:
        start = perf_counter()
        packed, tokens = index.pack(order, cap)
        seconds = perf_counter()-start
        ids = [e.metadata["dialogue_id"] for e in packed]
        assert len(ids)==len(set(ids)) and 0 < tokens <= cap
        result["rows"].append(dict(cap=cap, ids=ids, tokens=tokens, pack_seconds=seconds,
                                   text="\n\n".join(e.text for e in packed)))
    save(path, result)
    return result


def validate(sample, row, tokenizer=None):
    by_id = {e.metadata["dialogue_id"]:e for e in lm.history_entries(sample)}
    ids = set(row["ids"])
    records = [vars(e) for k,e in by_id.items() if k in ids]
    assert [r["metadata"]["dialogue_id"] for r in records] == row["ids"]
    assert "\n\n".join(r["text"] for r in records) == row["text"]
    assert 0 < row["tokens"] <= row["cap"]
    if tokenizer:
        assert tokenizer.count(row["text"]) == row["tokens"]
    return records


def evaluate(job):
    i, sample, row, tok, manifest = job
    path = OUT / f"qa-{i:02d}-{row['cap']}.json"
    identity = lm.sha([manifest["answer_prompt_sha256"],lm.JUDGE_VERSION,sample,row["text"]])
    result = read(path) if path.exists() else dict(identity=identity, qid=sample["question_id"], requests=[])
    if result["identity"] != identity:
        raise ValueError("Mismatched evaluation cache")
    if "prediction" not in result:
        diag = {"memory_state_artifact":None}
        start = perf_counter()
        result["prediction"] = lm.direct_answer(None, sample["question"], diag,
            conversation_text=row["text"], tokenizer=tok, answer_system=lm.ANSWER_SYSTEM,
            question_date=sample["question_date"], context_limit=manifest["options"]["context_limit"],
            max_output_tokens=manifest["options"]["max_output_tokens"])
        result["answer_seconds"] = perf_counter()-start
        result["requests"].extend(diag["provider_requests"])
        save(path, result)
    if "judgment" not in result:
        for attempt in range(3):
            diag = {}
            try:
                result["judgment"] = lm.judge_answer(sample,result["prediction"],diag)
            except ValueError:
                if attempt == 2:
                    raise
            finally:
                result["requests"].extend(diag.get("provider_requests", []))
                save(path,result)
            if "judgment" in result:
                break
    return result["judgment"]["correct"]


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--evaluate", action="store_true", help="Use the paid reader and judge")
    args = cli.parse_args()
    import torch
    torch.set_num_threads(6)
    samples, ref = cohort()
    OUT.mkdir(exist_ok=True)
    tok = get_provider_tokenizer()
    assert tok.identity == ref["tokenizer"]
    jobs = []
    for i, sample in enumerate(samples):
        frozen = build(sample, ref, tok, i)
        assert [r["cap"] for r in frozen["rows"]] == list(CAPS)
        for row in frozen["rows"]:
            validate(sample,row,tok)
            jobs.append((i,sample,row,tok,ref["manifest"]))
        if i % 5 == 4 or i == 0:
            print("Frozen",i+1,"histories",flush=True)
    if args.evaluate:
        with ThreadPoolExecutor(max_workers=8) as pool:
            for i in range(0,len(jobs),20):
                list(pool.map(evaluate,jobs[i:i+20]))
                print("Judged",i+20,flush=True)


if __name__ == "__main__":
    main()

