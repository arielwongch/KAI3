"""Compile immutable persona and event banks from raw histories before QA."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from experiments.archive_memory.PrepareHistories import BASE, OUT, read, conversation_entries, get_provider_tokenizer
from API import call_api
from Diagnostics import memory_request_options, memory_response
from ObservationBanks import PROMPT, KINDS, validate, render
from experiments.archive_memory.RunBenchmark import save

FILE = "banks.json"
ARMS = (*KINDS, "mixed")
CACHE = OUT / "observations"


def extract(task):
    sid, i, turns = task
    source = "\n\n".join(t.text for t in turns)
    identity = sha256((PROMPT + source).encode()).hexdigest()
    path = CACHE / f"{sid}-{i}.json"
    record = read(path) if path.exists() else dict(identity=identity, attempts=[])
    if identity != record["identity"]:
        raise ValueError("Changed history or prompt")
    if "valid" in record:
        return validate(json.loads(record["attempts"][-1]["text"]), turns)
    token = memory_request_options.set({"max_tokens": 32768, "response_format": {"type": "json_object"}})
    try:
        for _ in range(3):
            text, seconds, usage = call_api(PROMPT, source)
            meta = memory_response.get()
            attempt = dict(max_tokens=32768, text=text, seconds=seconds, tokens=usage, finish=meta["finish_reason"])
            record["attempts"].append(attempt)
            try:
                if attempt["finish"] != "stop":
                    raise ValueError("Incomplete response")
                notes = validate(json.loads(text), turns)
            except (ValueError, TypeError) as error:
                attempt["error"] = str(error)
                save(path, record)
                if attempt["finish"] == "length":
                    raise RuntimeError("Generation limit reached. Review block size before retrying.") from error
                continue
            record["valid"] = True
            save(path, record)
            print(sid, i, len(notes["profiles"]), len(notes["episodes"]), flush=True)
            return notes
        raise ValueError(f"Invalid extraction {sid} {i}")
    finally:
        memory_request_options.reset(token)


def build():
    CACHE.mkdir(exist_ok=True)
    original = read(OUT / "plan.json")
    caps = {}
    for r in original["rows"]:
        assert caps.setdefault(r["sid"], r["budget"]) == r["budget"]
    tasks = []
    for sample in read(BASE / "dataset.json"):
        turns = list(conversation_entries(sample["conversation"]))
        # Even blocks of at most 100 turns avoid a very short final block.
        n = (len(turns) + 99) // 100
        for i in range(n):
            tasks.append((sample["sample_id"], i, turns[i*len(turns)//n:(i+1)*len(turns)//n]))
    groups = {sid: [] for sid in caps}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for (sid, _, _), bank in zip(tasks, pool.map(extract, tasks)):
            groups[sid].append(bank)
    tok = get_provider_tokenizer()
    assert tok.identity == original["tokenizer"]
    rows = []
    for sid, blocks in groups.items():
        for arm in ARMS:
            texts, count = render(blocks, arm, caps[sid], tok)
            for j in range(20):
                rows.append(dict(sid=sid, j=j, arm=arm, texts=texts, tokens=count, budget=caps[sid]))
    rows.sort(key=lambda r: (r["sid"], r["j"], r["arm"]))
    save(OUT / FILE, dict(rows=rows, source=original["source"], tokenizer=tok.identity,
                          blocks=len(tasks), prompt=PROMPT))


if __name__ == "__main__":
    build()


