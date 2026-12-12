"""Western geomancy and a separate four-mother transfer under a printed raml rule."""
from pathlib import Path
from collections import Counter
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial
from field_round16.geomancy.rebuild_charts import FIGURES, make_chart
from method_support.world_records_next.world_records import raml

require=trial.require
PAIR=ROOT/"geomancy_pairs"
WEST=trial.read(PAIR/"western_figures.json")["figures"]
ARABIC=trial.read(PAIR/"arabic_zanati_1952_by_marks.json")["figures"]
COMPARISON={r["code_4_top_to_bottom"]:r["ar_printed_readings"]
            for r in trial.read(PAIR/"tannery_1920.json")["rows"]}
HOUSES=(
    ("Vita","生命、问事人"),("Lucrum","财富、收益"),("Fratres","兄弟"),
    ("Genitor","父亲"),("Nati","子女"),("Valetudo","健康"),
    ("Uxor","配偶"),("Mors","死亡"),("Itineris","出行"),
    ("Regnum","君王、权位"),("Benefacta","福运"),("Carcer","囚禁"))
PAIRINGS=((1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14),(1,15))


def marks_from_chart(chart):
    return [v["marks"] for v in chart["input"]["four_mothers_in_cast_order"]]


def western(mothers):
    require(len(mothers)==4 and all(v in FIGURES for v in mothers),"Four mother figures required")
    codes=[sum((x=="1")<<i for i,x in enumerate(mark)) for mark in mothers]
    chart=make_chart(codes)
    del chart["input"]["source_mother_encoding"]
    return chart


def parents(slot):
    if slot<=4:
        return {"类别":"母图","序号":slot}
    if slot<=8:
        return {"类别":"四母横读","取第几行":slot-4,"母序":[1,2,3,4]}
    return {"类别":"同行点数相加取奇偶","来源位":list(PAIRINGS[slot-9])}


def traits(mark):
    require(mark in WEST and WEST[mark]["latin_name"].casefold()==FIGURES[mark].casefold(),
            "Conflicting Western figure name")
    detail=WEST[mark]
    return dict(拉丁名=detail["latin_name"],中文名=detail["chinese_name"],
                简义=detail["gloss_zh"],传统配属=detail["attribution_zh"])


def western_guide(chart):
    positions=chart["shield"]
    require(western(marks_from_chart(chart))==chart,"Original Western chart is not reproducible")
    marks=[r["marks"] for r in positions]
    require(sum(map(int,marks[14]))%2==0,"Judge has an odd total")
    figures={v:traits(v) for v in sorted(set(marks))}
    info=[]
    for i,r in enumerate(positions,1):
        value=r["marks"]
        row=dict(位=i,角色=r["role"],点形=value,名称=figures[value]["中文名"],
                 点数=sum(map(int,value)),生成=parents(i),
                 同图位=[n for n,other in enumerate(marks,1) if n!=i and other==value])
        if i<=12:
            name,theme=HOUSES[i-1]
            row["顺排宫位"]=dict(宫=i,宫名=name,题类=theme)
        info.append(row)
    return {"点形读法":"从上到下，1 为一点，2 为两点。取奇偶时奇为一、偶为二。",
            "顺排宫位约定":"西方十二宫按盾盘前十二图顺序对应。宫名沿用中世纪的一种分类。",
            "逐图与来源位":info,"图义与配属":figures,
            "内庭":{r["role"]:dict(位=r["position"],图名=figures[r["marks"]]["中文名"])
                  for r in positions[12:]},
            "调解者":"第十六位为可选位，按第一位与第十五位合成。所有盘统一补列。"}


def arabic(mothers):
    require(len(mothers)==4 and all(v in FIGURES for v in mothers),"Invalid input")
    items=raml(dict(mothers=[list(map(int,v)) for v in mothers]))["figures"]
    catalog={}
    for p in items:
        key="".join(map(str,p["marks"]))
        n=p["position"]
        if 5<=n<=8:
            p["生成"]={"母序":[4,3,2,1],"取第几行":9-n}
        else:
            p["生成"]=parents(n)
        p["marks"]=key
        catalog[key]={"1920刊表":COMPARISON[key],"1952年刊本唯一支持的名称":ARABIC[key]["single_supported_name"],
                      "1952年刊本各读法":[r["name_ar"] for r in ARABIC[key]["candidates"]]}
    require([p["marks"] for p in items[:4]]==mothers,"Mother figures changed")
    require(sum(map(int,items[14]["marks"]))%2==0,"Judge parity error")
    return dict(chart={"tradition":"阿拉伯地占十六图，指定刊例的同母转排",
                       "four_mothers":mothers, "positions":items},
                reference={"图名对照":catalog,
                           "取点":"每图从上到下读。1 指一点，2 指两点。第五至八图从四母底行向顶行，母序四至一。余图按列出的两位同行相加，奇一偶二。",
                           "题类":"宫名按一件地占器的铭文，计算按刊行算例。阿文对照分版本，未能判定唯一名称时留空。"})


def views(row):
    chart=row["chart"]
    return {"native":{"chart":chart,"reference":western_guide(chart)},
            "draw_only":{"chart":chart,"reference":{}},
            "question_only":{"chart":{},"reference":{}},
            "islamic_16":arabic(marks_from_chart(chart))}


def all_cases():
    records,checks={},{}
    library=trial.read(HERE/"mother_index.json")
    for row in trial.read(HERE/"cases.json"):
        i=row["case_id"]
        require(i not in records and row["method"]=="is.raml" and
                set(row)=={"case_id","method","chart","question","options"},"Incorrect event")
        require(library[i]["mothers"]==marks_from_chart(row["chart"]),"Unexpected source input")
        records[i]=views(row)
        first=[x["marks"] for x in row["chart"]["shield"]]
        second=[x["marks"] for x in records[i]["islamic_16"]["chart"]["positions"]]
        checks[i]={"same_mothers":first[:4]==second[:4],"different_after_mothers":sum(
            a!=b for a,b in zip(first[4:],second[4:],strict=True))}
    return records,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--mothers",nargs=4)
    group.add_argument("--case")
    group.add_argument("--figure")
    parser.add_argument("--profile",choices=("western","islamic_16"),default="western")
    args=parser.parse_args()
    if args.figure:
        value=traits(args.figure)
    else:
        mothers=args.mothers or trial.read(HERE/"mother_index.json")[args.case]["mothers"]
        if args.profile=="western":
            chart=western(mothers)
            value=dict(chart=chart,reference=western_guide(chart))
        else:
            value=arabic(mothers)
    print(json.dumps(value,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
