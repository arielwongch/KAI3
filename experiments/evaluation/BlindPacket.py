"""D5 method-blind packet. Only the manifest and ratings belong in version control."""
import csv
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT/"weekly result/2026-12-28/d5"
CACHE = ROOT/"instance/d5"
MODES = ("small","wide","lookup")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def tag(obj):
    return sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def sample(choices):
    ranked = sorted(choices, key=lambda k:tag(["D5-blind", k]))
    special = next((k for k in ranked if choices[k] in (1,2)), ranked[0])
    return special, next(k for k in ranked if k != special)


def prepare():
    data = {s["sample_id"]:s for s in read(ROOT/"data/locomo/locomo10.json")}
    selected = read(DEST.parent/"d4/freeze.json")["selected"]
    prompts, mapping = [], []
    for sid, indices in selected.items():
        qa = data[sid]["qa"]
        for j in sample({idx:qa[idx]["category"] for idx in indices}):
            key = f"{sid}-{j}"
            base = read(ROOT/f"instance/d4/{key}.json")["contexts"]
            lookup = read(CACHE/(key+".json"))
            rows = dict(zip(MODES,[base["3200"], base["6000"],lookup]))
            question = qa[j]["question"]
            ref = str(qa[j]["answer"])
            options = sorted({r["answer"] for r in rows.values()},key=lambda a:tag([key,a]))
            choices = {tag([question,ref,a])[:12]:a for a in options}
            assert len(choices) == len(options)
            prompts.append(dict(question=question, reference=ref, answers=choices))
            for mode, r in rows.items():
                label = tag([question,ref,r["answer"]])[:12]
                mapping.append(dict(key=key,mode=mode,code=label,
                                    binding=tag([question,ref,r["input_hash"],r["ids"],r["answer"]])))
    assert len(prompts) == 20 and len(mapping) == 60
    return prompts, mapping


def save_packet():
    prompts, mapping = prepare()
    path = CACHE/"blind.json"
    path.write_text(json.dumps(prompts,indent=2,ensure_ascii=False),encoding="utf8")
    with (CACHE/"blank.csv").open("w",newline="",encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["code","grade","note"])
        for prompt in prompts:
            for code in prompt["answers"]:
                writer.writerow([code,"",""])
    print("Questions",len(prompts),"unique answers",len(set(r["code"] for r in mapping)))


if __name__ == "__main__":
    save_packet()
