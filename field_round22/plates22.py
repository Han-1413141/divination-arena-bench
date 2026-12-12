"""Programmatic supplements for the original reading and the matched clock study."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from field_round21.plates21 import one_case as previous_case, trial, require
from field_round22.cards import notes

HERE = Path(__file__).resolve().parent


def one_case(row,meta):
    if row["method"] in {"tarot","petit_lenormand"}:
        positions = row["chart"]["positions"]
        require([p[0] for p in positions]==list(row["options"].values()), "Location and labels disagree")
        reference = notes(row["chart"],row["method"])
        return {"native":dict(chart=row["chart"],reference=reference)}, {"status":"physical_spread"}
    return previous_case(row,meta)


def all_cases():
    index = trial.read(HERE / "source_index.json")
    cases, checks = {}, {}
    for row in trial.read(HERE / "cases.json"):
        case = row["case_id"]
        require(case not in cases, "Duplicate event")
        cases[case],checks[case] = one_case(row,index[case])
    return cases,checks
