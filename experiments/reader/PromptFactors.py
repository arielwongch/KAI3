"""A local factorial reader comparison on new questions from known LoCoMo histories."""
import argparse
from hashlib import sha256
from statistics import mean

from experiments.reader.ConciseAnswers import (
    SYSTEM, base, assess, sources, tag, read, save, review_item,
)

DEST = sources.d.ROOT / "weekly result/2027-01-01/reader"
CACHE = base.CACHE.parent / "prompt_factors"
INTRO, CHECK, FORMAT, END = SYSTEM.splitlines()
COMMON = "If unsupported output unknown."
PROMPTS = {
    "neutral": INTRO + "\n" + COMMON,
    "check": "\n".join((INTRO, CHECK, COMMON)),
    "value": "\n".join((INTRO, FORMAT, END)),
    "both": SYSTEM,
    "original": base.SYSTEM,
}


def choose(data, previous, excluded):
    seen = set(excluded)
    for sid, indices in previous.items():
        seen.update(base.norm(data[sid]["qa"][j]["question"]) for j in indices)
    return base.select(data, seen, n=2)


def generate(mode, question, text, local=base.local):
    def request(endpoint, payload):
        payload["messages"][0]["content"] = PROMPTS[mode]
        return local(endpoint, payload)
    return base.generate(question, text, request)


def lock(path, value, create):
    if create and not path.exists():
        save(path, value)
    if read(path) != value:
        raise ValueError(f"Changed study input: {path}")


def main(run):
    import torch
    torch.set_num_threads(3)
    old = read(base.DEST/"freeze.json")
    assert sha256(base.SOURCE.read_bytes()).hexdigest() == old["source"]
    assert base.OPTIONS == old["options"] and base.MODEL == old["model"]
    tok = base.archive.get_provider_tokenizer()
    assert tok.identity == old["tokenizer"]
    data = {s["sample_id"]: s for s in read(base.SOURCE)}
    frozen = DEST/"freeze.json"
    if run:
        CACHE.mkdir(parents=True, exist_ok=True)
        assert any(m["name"] == base.MODEL and m["digest"] == old["model_digest"]
                   for m in base.local("tags")["models"])
    if frozen.exists():
        sample = read(frozen)["selected"]
    elif run:
        sample = choose(data, old["selected"], base.excluded(data))
    else:
        raise FileNotFoundError(frozen)
    spec = dict(selected=sample, prompts=PROMPTS, control=tag(old),
                protocol=tag((DEST/"protocol.md").read_text(encoding="utf8")))
    lock(frozen, spec, run)
    print("Frozen", len(sample), "conversations", flush=True)
    records, packet, contexts = [], [], {}
    for sid, indices in sample.items():
        s = data[sid]
        index = base.DialogueArchive(base.archive.conversation_entries(s["conversation"]), tok, width=2)
        for j in indices:
            qa = s["qa"][j]
            q, ref = qa["question"], str(qa["answer"])
            key = f"{sid}-{j}"
            ranking = index.rank(q)[0]["fusion"]
            entries, size = index.pack(ranking, 3200)
            text = "\n\n".join(e.text for e in entries)
            assert 0 < tok.count(text) == size <= 3200
            contexts[q] = text
            answers = []
            shift = len(packet) % len(PROMPTS)
            order = list(PROMPTS)
            for mode in order[shift:] + order[:shift]:
                binding = tag([spec, key, mode, q, text])
                path = CACHE/f"{key}-{mode}.json"
                if run and not path.exists():
                    raw = generate(mode, q, text)
                    save(path, dict(binding=binding, result=raw, checksum=tag(raw)))
                saved = read(path)
                raw = saved["result"]
                assert saved["binding"] == binding and saved["checksum"] == tag(raw)
                answers.append(raw["answer"])
                result = dict(raw, ids=[e.metadata["dialogue_id"] for e in entries], tokens=size)
                records.append(dict(key=key, mode=mode, code=tag([q,ref,raw["answer"]])[:16],
                                    output=raw["output"], binding=binding, **assess(qa, result)))
            packet.append(review_item(q, ref, answers))
        print("Checked",len(records),flush=True)
    assert len(packet) == len(contexts) == 20 and len(records) == 100
    packet.sort(key=lambda v: tag(v["question"]))
    lock(DEST/"answers.json", dict(packet=tag(packet), contexts=tag(contexts), cases=tag(records)), run)
    save(CACHE/"blind.json",packet)
    save(CACHE/"contexts.json",contexts)
    export("cases.csv",records)
    results = []
    for mode in PROMPTS:
        batch = [r for r in records if r["mode"] == mode]
        results.append(dict(mode=mode, n=len(batch), f1=mean(r["f1"] for r in batch),
                            **{k:sum(r[k] for r in batch) for k in
                               ("output","reader_tokens","exact","clipped","complete")}))
    export("summary.csv",results)


def export(name, records):
    import csv
    with (DEST/name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--generate", action="store_true", help="Allow missing local Ollama generations")
    main(parser.parse_args().generate)
