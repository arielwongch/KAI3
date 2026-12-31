"""Join local lookup requests to the two D1 outcomes; never send labels to the controller."""
import csv
from statistics import mean, median

from experiments.reader.LocalController import archive, CACHE, DEST, d1, digest, first_page, followup


def read(path):
    with path.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def save(name, rows):
    with (DEST/name).open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def prepare():
    tok = archive.get_provider_tokenizer()
    refs = {(f"{r['sid']}-{r['index']}", r["mode"]):r for r in read(DEST.parent/"c2/cases.csv")}
    rows = []
    for job in followup():
        batch = list(d1.evaluate(job, tok))
        for i, mode in ((0, "unlinked"), (2, "d1")):
            ref = refs[job[0],mode]
            assert str(batch[i]["calls"]) == ref["searches"]
            assert all(str(batch[i][k]) == ref[k] for k in ("tokens","required","found","complete"))
        rows.extend(batch)
    assert len(rows) == 800
    save("fresh-controls.csv", rows)


def compare(dataset, key, controls, request):
    baseline = controls[key, "single"]
    always = controls[key, "always"]
    assert int(baseline["first_tokens"]) == request["first"]
    selected = always if request["call"] else baseline
    for mode, r in (("single", baseline), ("always", always),
                    ("selective", controls[key, "selective"]), ("reader", selected)):
        assert r["required"] == baseline["required"]
        assert int(r["tokens"]) <= d1.CAP
        yield dict(dataset=dataset, key=key, mode=mode, calls=int(r["calls"]),
                   required=int(r["required"]), found=int(r["found"]),
                   complete=int(r["complete"]) if r["required"] != "0" else "",
                   tokens=int(r["tokens"]), first=request["first"],
                   prompt=request["prompt"] if mode == "reader" else 0,
                   output=request["output"] if mode == "reader" else 0,
                   reader_ms=request["ms"] if mode == "reader" else 0,
                   search_ms=float(r["search_ms"]))


def summarize(rows):
    for dataset in dict.fromkeys(r["dataset"] for r in rows):
        for mode in ("single", "always", "selective", "reader"):
            batch = [r for r in rows if r["dataset"]==dataset and r["mode"]==mode]
            scores = [r["complete"] for r in batch if r["required"]]
            if mode == "single":
                baseline = scores
            def total(k):
                return sum(r[k] for r in batch)
            diff = archive.paired(scores, baseline)
            assert sum(scores)-sum(baseline) == diff["wins"]-diff["losses"]
            yield dict(dataset=dataset, mode=mode, n=len(batch), annotated=len(scores),
                       complete=sum(scores), calls=total("calls"), found=total("found"),
                       required=total("required"), mean_tokens=round(total("tokens")/len(batch),1),
                       prompt=total("prompt"), output=total("output"),
                       median_reader_ms=round(median(r["reader_ms"] for r in batch),2),
                       mean_reader_ms=round(mean(r["reader_ms"] for r in batch),2),
                       mean_search_ms=round(mean(r["search_ms"] for r in batch),2), **diff)


def main():
    tok = archive.get_provider_tokenizer()
    spec = archive.read(DEST/"freeze.json")
    assert tok.identity == spec["tokenizer"]
    rows = []
    for name, path, jobs in (("original", d1.DEST/"cases.csv", archive.jobs(tok)),
                             ("fresh", DEST/"fresh-controls.csv", followup())):
        controls = {(r["key"], r["mode"]):r for r in read(path)}
        for job in jobs:
            key = job[0]
            request = archive.read(CACHE/name/(key+".json"))
            page = first_page(job, tok)
            assert request["identity"] == digest([spec, key, job[4]["question"], job[3]["ids"], page])
            assert request["first"] == tok.count(page) <= d1.FIRST
            dataset = "LoCoMo-new" if name == "fresh" else controls[key,"single"]["dataset"]
            rows.extend(compare(dataset, key, controls, request))
    assert len(rows) == len({(r["dataset"], r["key"], r["mode"]) for r in rows}) == 1800
    save("cases.csv", rows)
    save("summary.csv", list(summarize(rows)))


if __name__ == "__main__":
    import sys
    if "--prepare" in sys.argv:
        prepare()
    else:
        main()
