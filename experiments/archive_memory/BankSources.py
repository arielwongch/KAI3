"""Count source-ID coverage before and after packing. No semantic retention claim."""
from collections import defaultdict
import re

from experiments.archive_memory.AnalyzeResults import table
from experiments.archive_memory.PrepareHistories import BASE, OUT, read
from experiments.archive_memory.ObservationBanks import CACHE, FILE, ARMS, KINDS
import json


def main():
    raw = defaultdict(set)
    packed = {}
    for path in CACHE.glob("conv-*.json"):
        sid = path.stem.rsplit("-", 1)[0]
        notes = json.loads(read(path)["attempts"][-1]["text"])
        for arm in KINDS:
            ids = {ref for ref, _ in notes[arm]}
            raw[sid, arm].update(ids)
            raw[sid, "mixed"].update(ids)
    for row in read(OUT / FILE)["rows"]:
        ids = {re.match(r"\[(D\d+:\d+) \|", t).group(1) for t in row["texts"]}
        key = row["sid"], row["arm"]
        assert ids <= raw[key] and ids == packed.setdefault(key, ids)
    rows = []
    for s in read(BASE / "dataset.json"):
        sid = s["sample_id"]
        for j, q in enumerate(s["qa"]):
            gold = set(" ".join(q["evidence"]).split())
            if not gold or q["category"] == 5:
                continue
            for a in ARMS:
                rows.append([sid, j, a, len(gold), len(gold & raw[sid, a]),
                             len(gold & packed[sid, a])])
    table("bank-sources.csv", ["history", "derived_index", "arm", "sources", "written", "shown"], rows)
    for a in ARMS:
        subset = [r for r in rows if r[2] == a]
        print(a, len(subset), "all IDs written and shown respectively",
              sum(r[3] == r[4] for r in subset), sum(r[3] == r[5] for r in subset))


if __name__ == "__main__":
    main()
