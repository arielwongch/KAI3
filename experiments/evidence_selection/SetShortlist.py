"""Audit A13 shortlist survival before selection. Uses only frozen A12 outputs."""
import csv
from experiments.ranking.EncodeSets import a5,a10,a11,ce,DEST,shortlist


def export(name,rows):
    with (DEST/name).open("w",newline="",encoding="utf8") as f:
        w = csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def read(path):
    with path.open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def main():
    DEST.mkdir(exist_ok=True)
    rows = []
    for r in read(ce.DEST/"cases.csv"):
        if r["mode"]!="rank":
            continue
        k = r["key"]
        pool = a5.read(a11.CACHE/(k+".json"))["pool"]
        raw = a5.read(ce.CACHE/(k+".json"))["scores"]
        scores = {i:raw[str(i)] for i in pool}
        lead = a5.read(a10.a8.CACHE/(k+".json"))["chosen"]["lexical"]
        plain = shortlist(pool,scores,None)
        top = shortlist(pool,scores,lead)
        needed = {pool[int(j)-1] for j in r["needed_in_pool"].split()}
        target = bool(r["target_rank"])
        rows.append(dict(dataset=r["dataset"],key=k,forced=int(plain!=top),size=len(top),
                         eligible=int(target),plain=int(target and needed<=set(plain)),
                         retained=int(target and needed<=set(top)),any_retained=int(bool(needed&set(top)))))
    assert len(rows)==250
    export("shortlists.csv",rows)
    for ds in ("LoCoMo","LongMemEval"):
        print(ds,{k:sum(r[k] for r in rows if r["dataset"]==ds)
                  for k in ("eligible","plain","retained","forced","any_retained")})


if __name__=="__main__":
    main()
