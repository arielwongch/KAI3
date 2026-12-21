"""Separate second-pass discovery from loss during fixed-budget replacement."""
from collections import defaultdict
import csv
from pathlib import Path

DEST = Path(__file__).resolve().parents[2] / "weekly result/2026-12-21/iterative-retrieval"


def main():
    by_key = defaultdict(dict)
    with (DEST/"cases.csv").open(encoding="utf8") as stream:
        for r in csv.DictReader(stream):
            if int(r["required"]):
                by_key[r["dataset"],r["key"]][r["mode"]] = r
    rows = []
    for dataset in ("LoCoMo","LongMemEval"):
        for mode in ("lexical","neighbors","feedback"):
            results = [r for (d,k),r in by_key.items() if d==dataset]
            def complete(r,m):
                return int(r[m]["complete"])
            misses = [r for r in results if not complete(r,"pairs3200")]
            rescued = [r for r in misses if complete(r,mode)]
            union = [r for r in misses if int(r[mode]["gained"])+int(r["pairs3200"]["found"])
                     == int(r[mode]["required"])]
            rows.append(dict(dataset=dataset,mode=mode,initial_misses=len(misses),
                             any_new=sum(int(r[mode]["gained"])>0 for r in misses),
                             all_missing_retrieved=len(union),rescued=len(rescued),
                             spoiled_by_swap=len(union)-len(rescued),
                             rescued_beyond_6000=sum(not complete(r,"pairs6000") for r in rescued),
                             wins_vs_6000=sum(complete(r,mode) and not complete(r,"pairs6000") for r in results),
                             losses_vs_6000=sum(complete(r,"pairs6000") and not complete(r,mode) for r in results),
                             broken=sum(complete(r,"pairs3200") and not complete(r,mode) for r in results)))
    with (DEST/"discovery.csv").open("w",newline="",encoding="utf8") as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
