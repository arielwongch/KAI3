"""D3. Predict an incomplete visible page, then measure the value of requesting more."""
import csv
from statistics import mean
from time import perf_counter

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from experiments.reader.LookupInputs import CACHE, DEST, FEATURES, archive, read


def incomplete(row):
    assert 0 <= row["first"] <= row["required"] and row["required"]
    return int(row["first"] < row["required"])


def training(rows, heldout):
    return [r for r in rows if r["dataset"] == "LoCoMo" and r["required"] and r["group"] != heldout]


def vector(row):
    return [row["features"][f] for f in FEATURES]


def fit(rows, heldout):
    subset = training(rows, heldout)
    model = make_pipeline(StandardScaler(), LogisticRegression(C=1, class_weight="balanced", max_iter=500))
    model.fit([vector(r) for r in subset], [incomplete(r) for r in subset])
    return model


def outcome(r, ask):
    return r["always" if ask else "single"]


def grade(r, probability, model_ms):
    decisions = dict(single=0, always=1, rule=r["rule"], learned=int(probability >= 0.5))
    required = r["required"]
    if required:
        assert r["first"] <= min(r["single"],r["always"]) <= max(r["single"],r["always"]) <= required
    for mode, ask in decisions.items():
        marks = outcome(r, ask)
        full = int(marks == required) if required else ""
        gap = incomplete(r) if required else ""
        alt = model_ms if mode == "learned" else 0
        yield dict(dataset=r["dataset"], key=r["key"], mode=mode, call=ask, required=required,
                   first=r["first"], gap=gap, found=marks, complete=full,
                   gain=int(bool(required) and full and r["single"] < required),
                   harm=int(bool(required) and not full and r["single"] == required),
                   p_missing=round(probability, 8) if mode == "learned" else "",
                   decision_ms=round(alt, 5), search_ms=ask*r["search_ms"])


def summarize(rows):
    for label in dict.fromkeys(r["dataset"] for r in rows):
        for mode in ("single","always","rule","learned"):
            group = [r for r in rows if r["dataset"] == label and r["mode"] == mode]
            annotated = [r for r in group if r["required"]]
            scores = [r["complete"] for r in annotated]
            gaps = [r["gap"] for r in annotated]
            if mode == "single":
                baseline = scores
            paired = archive.paired(scores, baseline)
            assert paired["wins"] == sum(r["gain"] for r in group)
            assert paired["losses"] == sum(r["harm"] for r in group)
            auc = (round(roc_auc_score(gaps, [r["p_missing"] for r in annotated]), 4)
                   if mode == "learned" and len(set(gaps)) == 2 else "")
            yield dict(dataset=label, mode=mode, n=len(group), annotated=len(scores),
                       calls=sum(r["call"] for r in group), complete=sum(scores),
                       marks=sum(r["found"] for r in group), required=sum(r["required"] for r in group),
                       missing=sum(gaps), detected=sum(r["call"]*r["gap"] for r in annotated),
                       false_alarms=sum(r["call"]*(1-r["gap"]) for r in annotated), auc=auc,
                       gate_ms=round(mean(r["decision_ms"] for r in group),4),
                       lookup_ms=round(mean(r["search_ms"] for r in group),4),
                       **paired)


def main():
    source = archive.read(CACHE/"previous.json") + archive.read(CACHE/"transfer.json")
    assert len(source) == 486
    controls = {r["key"]:r for r in read(DEST.parent/"c3/cases.csv") if r["mode"] == "unlinked"}
    models = {g:fit(source,g) for g in sorted({r["group"] for r in source})}
    assert len(models) == 11
    rows = []
    for r in source:
        if r["dataset"] == "C3":
            control = controls.pop(r["key"])
            assert int(control["found"]) == r["single"] and int(control["required"]) == r["required"]
        start = perf_counter()
        probability = float(models[r["group"]].predict_proba([vector(r)])[0,1])
        duration = 1000*(perf_counter()-start) + r["feature_ms"]
        rows.extend(grade(r, probability, duration))
    assert not controls and len(rows) == 1944
    summary = list(summarize(rows))
    for name, batch in (("cases",rows), ("summary",summary)):
        with (DEST/(name+".csv")).open("w", encoding="utf8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(batch[0]))
            writer.writeheader()
            writer.writerows(batch)
    print("Verified", len(rows), "policy outcomes")


if __name__ == "__main__":
    main()
