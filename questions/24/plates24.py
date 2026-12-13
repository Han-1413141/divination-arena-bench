"""Compute original four positions, annotated verses and reference names for the recorded draws."""
from pathlib import Path
import sys
from functools import lru_cache

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial
from field_round24 import jinkou24

require=trial.require


@lru_cache(maxsize=1)
def guides():
    return trial.read(HERE/"cardlook.json"), trial.read(HERE/"verse_guide.json")


def lookup(system,name):
    record=guides()[0][system][name]
    require(record["zh"] and record["core"] and record["extension"],"Empty lookup")
    return dict(原名=name,中文=record["zh"],别名=record["alias"],含义=record["core"],
                延伸=record["extension"],依据=record["evidence"])


def assist(row):
    chart,method=row["chart"],row["method"]
    if method=="jinkoujue":
        return jinkou24.assist(row)
    if method=="lot_oracle":
        lot,=chart["lots"]
        lines=guides()[1][row["case_id"]]
        require([x["line"] for x in lines]==[1,2,3,4] and
                [x["verse"] for x in lines]==lot["verse"] and all(x["meaning"] for x in lines),
                "Different text or order")
        return dict(row["reference"],签文逐句=lines)
    if method=="vera_sibilla":
        observed=row["reference"]["observations"]
        require(len(observed)>0,"Empty spread")
        for i,(draw,ref) in enumerate(zip(chart["recorded_draw"],observed,strict=True),1):
            require(draw["order"]==ref["index"]==i and draw["name_as_reported"]==ref["reported_card"]
                    and draw["orientation_reported"]==ref["orientation"],"Unbound draw")
            require(ref["match"]=="edition_ambiguous" or (ref["id"] and ref["common_zh"]),"Missing text")
        return dict(row["reference"],说明="按原答顺序。unknown 是原答未标朝向。参考牌表依牌名对照，版次不明处保留歧义。")
    data=[]
    for position,angles in zip(chart["positions"],chart["orientation"],strict=True):
        title,*names=position
        require(bool(names),"Empty position")
        items=[dict(lookup(chart["system"],name),方向=direction)
               for name,direction in zip(names,angles,strict=True)]
        data.append(dict(位置=title,原序=items))
    require(bool(data),"Absent original reading")
    return dict(row["reference"],逐位资料=data,方向说明="unmarked 表示未标明，按原阵保留。")


def all_cases():
    rows=trial.read(HERE/"cases.json")
    views,checks={},{}
    for row in rows:
        case=row["case_id"]
        require(case not in views,"Repeated item")
        ref=assist(row)
        views[case]={"native":dict(chart=row["chart"],reference=ref)}
        checks[case]=dict(recorded_method=row["method"],reference_sha256=trial.digest(ref))
    return views,checks
