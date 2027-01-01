"""Exploratory follow-up to DateTransfer. Withhold invalid dates without spending review credits."""
import csv
from dataclasses import replace
import re

from experiments.fact_memory.DateTransfer import DEST, b8, conditions

DATED = re.compile(r"^(?:as of|on|since|from|for)\s+day\s+\d+", re.I)
DAY = re.compile(r"\bday\s+(\d+)\b", re.I)


def withhold(turn, fields):
    plan = b8.corrected(turn, fields)
    text = turn.text.strip()
    if turn.role != "user" or not DATED.match(text):
        return plan
    dates = DAY.findall(text)
    if len(dates) != 1 or not 1 <= int(dates[0]) <= turn.day:
        return replace(plan, writes=(), flag=False, reason="needs date clarification")
    return plan


def scenarios():
    yield from conditions()
    for family, factory in (("b7", b8.histories), ("b8", b8.probes)):
        for i, (fields, rows) in enumerate(factory()):
            yield f"{family}_{i}", fields, rows


def evaluate():
    for name, fields, rows in scenarios():
        for mode in ("auto","fifo","imperfect"):
            def measure(writer):
                return b8.measure(fields, rows, writer, "auto" if mode=="auto" else "fifo", mode=="imperfect")
            before, now, past = measure(b8.corrected)
            after, current, history = measure(withhold)
            yield dict(history=name, mode=mode, n=len(fields)*len(rows),
                       current=len(now), revised=len(current), gains=len(current-now), losses=len(now-current),
                       historical=len(past), historical_revised=len(history),
                       past_gains=len(history-past), past_losses=len(past-history),
                       reviews=len(before["service"]), revised_reviews=len(after["service"]),
                       withheld=sum(withhold(b8.Turn(i,"user",row[0]), fields).reason=="needs date clarification"
                                    for i,row in enumerate(rows,1)))


if __name__ == "__main__":
    records = list(evaluate())
    with (DEST/"withhold.csv").open("w", encoding="utf8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
