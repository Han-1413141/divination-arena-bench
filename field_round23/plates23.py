"""Reconstruct the actual inputs, keeping geographic and civil-clock transfers separate."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from field_round21.plates21 import one_case as plum, trial, require
from field_round23.symbols import spread
from study_resources.kp_numbered.exam import convert
from method_support import indic_charts, world_charts

HERE = Path(__file__).resolve().parent
LOCATION = ("jyotish_prashna","western_horary")


def stable(value):
    if isinstance(value,dict):
        return {k:stable(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):
        return [stable(v) for v in value]
    if isinstance(value,float):
        return round(value,6)
    return value


def india(row):
    chart=row["chart"]
    b=chart["basis"]
    kp,checks=convert(row)
    kp["basis"]["ayanamsa"]=b["zodiac"]
    description=("按文内列出的岁差。" if b["zodiac"]=="Krishnamurti_as_printed"
                 else "岁差为按当时历元复算的 Krishnamurti 值，取整至角秒。")
    inputs=dict(time_role="question",datetime=b["local_time"],latitude=b["latitude"],longitude=b["longitude"])
    west=world_charts.astrology("western_horary",dict(inputs,house_system="Regiomontanus"))
    indian=indic_charts.build("jyotish_prashna",dict(inputs,mode="computed_from_time_place"))["chart"]
    require(len(kp["cusps"])==12 and len(kp["grahas"])==9 and len(kp["significators_by_house"])==12
            and len(west["house_cusps"])==12 and len(west["aspect_pairs"])==21
            and len(indian["grahas"])==9 and len(indian["D9_house_signs"])==12,"Incomplete astrological chart")
    shared=dict(原载制盘时刻=b["local_time"],纬度=b["latitude"],经度=b["longitude"],
                取点="城市代表点" if row["case_id"]=="P23C51A" else "按原列经纬度")
    alternate=dict(shared,方法="使用原答制盘地点与时间重新排问盘。上升点按当时地平线计算，不用报数推得的上升。")
    views={
        "native":dict(chart=kp,reference=dict(shared,岁差依据=description,取法="按所报编号所在分段的起点确定上升，以 Placidus 分宫。实际问时的上升单列。")),
        "western_horary":dict(chart=west,reference=dict(alternate,分宫="Regiomontanus，热带黄道，七曜，主要相位统一六度容许度。")),
        "jyotish_prashna":dict(chart=indian,reference=dict(alternate,分宫="Lahiri 恒星黄道、整宫、平均交点，D1 和 D9 另列。")),
    }
    return stable(views),dict(status="documented_chart_site",**checks)


def one_case(row,meta):
    if row["method"]=="meihua":
        return plum(row,meta)
    if row["method"]=="kp_prashna":
        return india(row)
    chart=row["chart"]
    reference=spread(chart)
    return {"native":dict(chart=chart,reference=reference)},dict(
        status="recorded_spread",positions=len(chart["positions"]),
        objects=sum(len(part)-1 for part in chart["positions"]))


def all_cases():
    index=trial.read(HERE/"source_index.json")
    cases,checks={},{}
    for row in trial.read(HERE/"cases.json"):
        case=row["case_id"]
        require(case not in cases,"Duplicate event")
        cases[case],checks[case]=one_case(row,index[case])
    return cases,checks
