"""Rebuild a recorded Spanish deck layout. Preserve unknown and explicit directions separately."""
from __future__ import annotations
from collections import Counter,defaultdict
from pathlib import Path
import argparse
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from field_round17.exam import trial
require=trial.require
VIEWS=("native","draw_only","question_only")
SUITS={"B":"棍棒","S":"宝剑","C":"圣杯","D":"钱币"}
NAMES={"A":"王牌",**{str(n):str(n) for n in range(2,10)},"J":"侍从","N":"骑士","K":"国王"}
RANK="A23456789JNK"
LABELS={rank+suit:face+NAMES[rank] for rank in RANK for suit,face in SUITS.items()}
IDS={v:k for k,v in LABELS.items()}
DIRECTIONS={"unmarked":"原记录未标方向","upright":"明示正位","reversed":"明示逆位"}
GUIDE=trial.read(HERE/"reference/guide.json")
require(GUIDE.keys()==LABELS.keys() and len(GUIDE)==len(IDS)==48,"Bad card vocabulary")
require(all(set(x)=={"theme","direct","reverse","extension"} and x["theme"] and x["direct"]
            for x in GUIDE.values()) and {k for k,v in GUIDE.items() if v["reverse"] is None}=={"6S"},
        "Incomplete reference manual")


def lookup(card,direction="unmarked"):
    ident=IDS.get(card,card.upper())
    require(ident in LABELS and direction in DIRECTIONS,"Unknown card or direction")
    g=GUIDE[ident]
    main=g["direct"]
    rev=g["reverse"]
    item={"原牌":LABELS[ident],"花色":SUITS[ident[-1]],"点数或人物":NAMES[ident[0]],
          "牌面编号":RANK.index(ident[0])+1,"方向":DIRECTIONS[direction],"主题":g["theme"],
          "常规解释":main,"逆位解释":rev or "本书不分正逆"}
    if direction!="unmarked":
        item["按记录方向"]=rev if direction=="reversed" and rev else main
    if g["extension"]:
        item["补充条件"]=g["extension"]
    return item


def tables(chart):
    require(set(chart)=={"system","deck","positions","orientation"} and chart["system"]=="baraja_espanola",
            "Unexpected deck field")
    require(chart["deck"].startswith("西班牙纸牌，"),"Deck version missing")
    entries=[]
    all_cards=[]
    ways=[]
    ranks=defaultdict(list)
    for row,flags in zip(chart["positions"],chart["orientation"],strict=True):
        title,*cards=row
        require(bool(title) and 0<len(cards)==len(flags),"Wrong position count")
        group=[]
        for idx,(card,flag)in enumerate(zip(cards,flags,strict=True),1):
            desc=lookup(card,flag)
            if "40 张版" in chart["deck"]:
                require(desc["牌面编号"] not in (8,9),"8/9 in 40-card layout")
            ranks[desc["点数或人物"]].append([title,idx,card])
            ways.append(desc["方向"])
            all_cards.append(card)
            group.append(desc)
        entries.append({"原位置":title,"牌位表":group})
    require(len(all_cards)>0,"Empty spread")
    return {
        "释义版本":"西班牙纸牌，采用 Torres 的 48 张版释义。保留原帖的牌组和方向。未给方向者不擅定正逆，释义仅供查阅。",
        "逐位资料":entries,
        "花色张数":dict(Counter(SUITS[IDS[x][-1]] for x in all_cards)),
        "方向张数":dict(Counter(ways)),
        "同点或同人物位置":{k:v for k,v in ranks.items()if len(v)>1},
        "出现8或9":any(IDS[x][0] in "89" for x in all_cards),
    }


def material(row):
    chart=row["chart"]
    ref=tables(chart)
    return {"native":dict(chart=chart,reference=ref),"draw_only":dict(chart=chart,reference={}),
            "question_only":dict(chart={},reference={})}


PAIR_VIEW="french_recorded"


def paired_view(pair):
    from field_round30.reference import french29
    require(pair["method"]=="french_cartomancy" and pair["card_count"]==9,"Pair mismatch")
    layout=pair["layout"]
    require(len(layout)==3 and all(len(line)==3 for line in layout),"Not a square")
    cards,details=[],[]
    for i,line in enumerate(layout,1):
        group=[]
        for j,code in enumerate(line,1):
            name=french29.SUITS[code[-1]]+code[:-1]
            group.append(name)
            sources={}
            for book in ("Kapherus","Hedge"):
                topic,other=french29.TABLES[book][code]
                sources[book]={"常见含义":topic,"延伸":other}
            details.append({"行":i,"列":j,"原牌":name,"参照":sources})
        cards.append(group)
    note="原帖另有法式牌阵。原位依行列，方向、全副张数、三行时间含义均未指定。两套表独立供查阅。"
    return dict(chart={"原牌行列":cards},reference={"逐牌":details,"说明":note})


def all_cases():
    forms,checks={},{}
    for r in trial.read(HERE/"cases.json"):
        i=r["case_id"]
        require(r["method"]=="baraja_espanola" and i not in forms,"Method mismatch")
        forms[i]=material(r)
        checks[i]={"cards":sum(len(a) for a in r["chart"]["orientation"]),"views":list(VIEWS),
                   "chart_sha256":trial.digest(r["chart"])}
    pair=trial.read(HERE/"pair.json")
    key=pair["case_id"]
    forms[key][PAIR_VIEW]=paired_view(pair)
    checks[key]["views"].append(PAIR_VIEW)
    checks[key]["paired_sha256"]=trial.digest(pair)
    return forms,checks


def paper(row,view):
    require(view in VIEWS,"Unknown condition")
    q={k:row[k]for k in ("method","question","case_id")}
    if view=="question_only":
        return q
    q["chart"]=row["chart"]
    if view=="native":
        q["chart"]={**q["chart"],"reference":tables(q["chart"])}
    return q


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    source=parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--card")
    source.add_argument("--case")
    parser.add_argument("--direction",choices=tuple(DIRECTIONS),default="unmarked")
    parser.add_argument("--view",choices=VIEWS,default="native")
    args=parser.parse_args()
    if args.card:
        result=lookup(args.card,args.direction)
    else:
        cases=trial.read(HERE/"cases.json")+trial.read(HERE/"open/cases.json")
        row,=(r for r in cases if r["case_id"]==args.case)
        result=paper(row,args.view).get("chart",{})
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    cli()
