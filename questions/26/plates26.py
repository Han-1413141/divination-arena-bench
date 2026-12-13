"""Reproduce all recorded primary and additional characters."""
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial
from field_round26.characters import annotate

require=trial.require


def all_cases():
    rows=trial.read(HERE/"cases.json")
    views,checks={},{}
    for row in rows:
        case=row["case_id"]
        require(case not in views and row["method"]=="wordtell","Unexpected case")
        ref=annotate(row)
        views[case]={"native":dict(chart=row["chart"],reference=ref)}
        checks[case]=dict(recorded_method=row["method"],reference_sha256=trial.digest(ref))
    return views,checks
