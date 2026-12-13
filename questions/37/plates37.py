"""Convert anonymized race charts into exact-look-up and unassisted controls."""
from __future__ import annotations
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from field_round17.exam import trial
from method_support import astrology_dice as dice

require=trial.require
VIEWS=("native","draw_only","question_only")
QUESTION="这场赛马中，官方赛果中哪一匹马名列第一？请选一项。"


def views(row):
    chart=row["chart"]
    require(set(chart)=={"赛前公共骰面","各参赛者骰面"} and row["question"]==QUESTION,
            "Unexpected question or chart")
    profiles=chart["赛前公共骰面"]
    runners=chart["各参赛者骰面"]
    require(set(profiles) in (set(),{"赛况","重点参赛者特征"}),"Incomplete profile")
    require(set(runners)==set(row["options"].values()) and len(runners)==len(row["options"])
            and 6<=len(runners)<=18,"Field differs from options")
    require(all(re.fullmatch(r"马匹 [0-9A-F]{6}",r) for r in runners),"Non-anonymous runner")
    guide=dice.guide([*profiles.values(),*runners.values()])
    if profiles:
        guide["逐匹共同特征"]={
            r:{k:dice.shared(throw,ref) for k,ref in profiles.items()} for r,throw in runners.items()}
        guide["说明"]="两组公共骰面也来自赛前记录。同一星座已包含同元素和同模式。表内只列共同特征，没有加权或排序。"
    else:
        guide["说明"]="原表只给出了逐匹骰面。"
    return {
        "native":dict(chart=chart,reference=guide),
        "draw_only":dict(chart=chart,reference={}),
        "question_only":dict(chart={},reference={}),
    }


def all_cases():
    cases,checks={},{}
    seen=set()
    for row in trial.read(HERE/"cases.json"):
        i=row["case_id"]
        require(row["method"]=="astrology_dice" and i not in cases,"Unexpected method or duplicate")
        cases[i]=views(row)
        chart=row["chart"]
        runners=chart["各参赛者骰面"]
        bag=trial.digest(sorted(runners.values()))
        require(bag not in seen,"Repeated runner dice collection")
        seen.add(bag)
        checks[i]=dict(views=list(VIEWS),count=len(runners),profiles=len(chart["赛前公共骰面"]),
                       same_face_pairs=sum(n*(n-1)//2 for n in Counter(map(tuple,runners.values())).values()),
                       chart_sha256=trial.digest(chart))
    return cases,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",required=True)
    parser.add_argument("--runner")
    parser.add_argument("--view",choices=VIEWS,default="native")
    args=parser.parse_args()
    row,=(r for r in trial.read(HERE/"cases.json") if r["case_id"]==args.case)
    item=views(row)[args.view]
    if args.runner:
        require(args.view=="native","Individual lookup belongs to native material")
        code="马匹 "+args.runner.upper().removeprefix("马匹 ")
        faces=row["chart"]["各参赛者骰面"][code]
        item={"代号":code,"骰面":faces,"释义":dice.guide([faces]),
              "与公共骰面对照":item["reference"].get("逐匹共同特征",{}).get(code,{})}
    print(json.dumps(item,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
