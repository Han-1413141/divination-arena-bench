"""Position-level reference for recorded Elder Futhark draws."""
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))

from method_support.world_charts import ELDER, runes
from field_round17.exam import trial

require=trial.require
VIEWS=("native","draw_only","question_only")


@lru_cache(maxsize=1)
def table():
    data=trial.read(ROOT/"field_round29/extensions.json")
    require(set(data)==set(ELDER) and sorted(x["符序"] for x in data.values())==list(range(1,25)),
            "Elder Futhark reference incomplete")
    require(sum(x["区分逆位"] for x in data.values())==15,"Incorrect orientation profile")
    return data


def lookup(name,orientation="unmarked"):
    if name in ("Wyrd","Руна Одина"):
        require(orientation in ("unmarked","not_used"),"Blank mark with a direction")
        return dict(name_as_recorded=name, orientation_as_recorded=orientation,
                    现代占读参考=dict(组序=0, 组内序=None, 符序=None, 符名="空白符",
                                 延伸="未知、待定或信息尚未显现。开放结果不指向肯定或否定。",
                                 方向说明="没有正逆方向。现代附加符，非二十四符的历史字母。"))
    raw=runes("runes",{"draws":[{"name":name,"orientation":orientation}]})["draws"][0]
    gloss=table()[name]
    group,slot=divmod(gloss["符序"]-1,8)
    note="按实录方向列出。"
    if not gloss["区分逆位"]:
        note="该套现代对照表不另立逆位义，受阻联想与方向无关。"
    elif orientation=="reversed":
        note="明确逆位，可查受阻时的联想。"
    elif orientation=="upright":
        note="明确正位，可查通常的延伸义。"
    elif orientation=="unmarked":
        note="未标方向，只列可能的两面。"
    return dict(raw,现代占读参考=dict(gloss,组序=group+1,组内序=slot+1,方向说明=note))


def explain(chart):
    require(chart["system"] in ("elder_futhark","modern_runes_with_blank"),"Different runic tradition")
    details=[]
    original=[]
    groups=Counter()
    for i,(position,marks) in enumerate(zip(chart["positions"],chart["orientation"],strict=True),1):
        caption,*names=position
        require(bool(names) and bool(caption),"Missing position")
        signs=[]
        for j,(name,mark) in enumerate(zip(names,marks,strict=True),1):
            current=lookup(name,mark)
            signs.append(dict(组内位置=j,**current))
            original.append((name,mark))
            groups[current["现代占读参考"]["组序"]]+=1
        details.append(dict(位置编号=i,原位置=caption,逐符对照=signs))
    require(bool(details),"No draw")
    blanks = groups.pop(0,0)
    summary = {"现代附加空白符数": blanks} if blanks else {}
    return dict(**summary,逐位资料=details,方向次数=dict(Counter(mark for name,mark in original)),
                重复符={s:n for s,n in Counter(name for name,mark in original).items() if n>1},
                三组数量=dict(groups),说明="古英语诗节是历史平行材料，现代占读联想另列。未标方向不补为正位。"
                "符序采用 Dagaz 后接 Othala 的一套顺序。原组内位置按当时的抽符次序，不以字母表重排。")


def views(row):
    chart=row["chart"]
    return dict(native=dict(chart=chart,reference=explain(chart)),
                draw_only=dict(chart=chart,reference={}),
                question_only=dict(chart={},reference={}))


def paper(row,view):
    result=dict(case_id=row["case_id"],method=row["method"],question=row["question"])
    material=views(row)[view]
    if material["chart"]:
        result["chart"]=dict(material["chart"])
        if material["reference"]:
            result["chart"]["reference"]=material["reference"]
    return result


def all_cases():
    cases,checks={},{}
    for row in trial.read(HERE/"cases.json"):
        case=row["case_id"]
        require(case not in cases and row["method"]=="runes","Case identifier error")
        cases[case]=views(row)
        checks[case]=dict(draws=sum(len(p)-1 for p in row["chart"]["positions"]),
                          guide_sha256=trial.digest(cases[case]["native"]["reference"]))
    return cases,checks


if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("--orientation",choices=("upright","reversed","not_used","unmarked"),default="unmarked")
    args=p.parse_args()
    print(json.dumps(lookup(args.name,args.orientation),ensure_ascii=False,indent=2))
