"""Programmatic supplements for the original reading and the matched clock study."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from field_round20 import material as source
from field_round17.exam import assist, trial
from study_resources.single_line_readings import engine
from study_resources.single_line_readings.engine import require

HERE = Path(__file__).resolve().parent
LINE_RULE = "单爻动，取本卦所动之爻的爻辞。"
PAIR_RULE = "本卦定篇，之卦定栏。首栏为本卦，其余按文王序。"


def supplement(base, changed, moving, shared, recorded):
    result = {}
    tag = "用原录梅花卦。" if recorded else "按年月日时取卦。"
    charts = engine.charts(base, changed, moving)
    for name, chart in charts.items():
        rule = LINE_RULE if name == "zhouyi_time_line" else PAIR_RULE
        view = name.replace("_time_", "_recorded_") if recorded else name
        result[view] = dict(chart=chart,reference=dict(shared,取法=tag+rule))
    return result


def one_case(row, meta):
    if row["method"]=="lot_oracle":
        ref = assist(row)
        require(row["chart"]["lots"], "Missing oracle")
        return {"native":dict(chart=row["chart"], reference=ref)}, {"status":"no_cast_time"}
    views, check = source.rebuild(row,meta)
    if row["method"]=="meihua":
        chart = row["chart"]
        base, changed = (source.najia.canonical_name(chart[k]) for k in ("本卦","变卦"))
        shared = source.common(*source.question_clock(row))
        views.update(supplement(base, changed, chart["动爻"], shared, True))
    if "meihua_time" in views:
        plum = views["meihua_time"]["chart"]
        shared = {k:v for k,v in views["meihua_time"]["reference"].items() if k!="依据"}
        views.update(supplement(plum["hexagrams"]["base"]["name"],
                                plum["hexagrams"]["changed"]["name"], plum["moving_line"], shared, False))
    return views, check


def all_cases():
    index = trial.read(HERE / "source_index.json")
    cases, checks = {}, {}
    for row in trial.read(HERE / "cases.json"):
        case = row["case_id"]
        require(case not in cases, "Duplicate event")
        cases[case],checks[case] = one_case(row,index[case])
    return cases,checks
