"""Build Italian named-card, matched-pair, tableau and pyramid reference sheets."""
from collections import Counter, defaultdict
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
CHOICE_BINDINGS = ("plates.py", "reference/guide.json", "reference/sources.json")
OPEN_BINDINGS = tuple("../"+k for k in CHOICE_BINDINGS)
METHODS = ("napoletane", "piacentine")
VIEWS = ("native","recorded_only","question_only")
SUIT = {"圣杯":"C", "钱币":"D", "宝剑":"S", "棍棒":"B"}
RANK = {"王牌":"A", "侍从":"F", "女性牌":"F", "骑士":"N", "国王":"K",
        **{str(j):str(j) for j in range(2,8)}}
ORDER = "A234567FNK"


def read(path):
    return json.loads((HERE / path).read_bytes())


BOOK = read("reference/guide.json")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def lookup(system, symbol):
    name = symbol.strip("<>")
    require(system in METHODS, "Unknown deck")
    if name.startswith("一对"):
        number = int(name[2:])
        require(1 <= number <= 10, "Unknown pair")
        return {"原牌":symbol, "值":number, "花色":"未记", "编码":"P"+str(number)}
    code = RANK[name[2:]] + SUIT[name[:2]]
    face = BOOK["deck"][system][code]
    data = {"原牌":symbol, "编码":code, "花色":name[:2], "值":face["序值"],
            "牌名":face["牌名"], "通常意涵":face["通常意涵"]}
    if "女性牌" in name:
        data["称谓"]="沿用记录中的女性称呼，图示序值按八查表"
    if face["资料名"] != face["牌名"]:
        data["另见名称"] = face["资料名"]
    if code in BOOK["course"]:
        data["另一读法"] = BOOK["course"][code]
    if symbol.startswith("<") or symbol.endswith(">"):
        data["原视线标示"]=("<" if symbol.startswith("<") else "") + (">" if symbol.endswith(">") else "")
    return data


def paired(parts):
    if len(parts)==1:
        require(parts[0]["编码"].startswith("P"), "Pair missing a member")
        family = "*"
    else:
        require(len(parts)==2 and parts[0]["值"]==parts[1]["值"], "Mismatched pair")
        family = "".join(sorted(z["编码"][1] for z in parts))
        require(family[0]!=family[1], "Same physical card twice")
    value = str(parts[0]["值"])
    choices = BOOK["pairs"][value]
    return {"点数":int(value),"同点组合参考": choices.get(family) or choices["*"]}


def matrix(lines):
    tableau = [r for line in lines[:5] for r in line]
    outside = lines[5][0]
    expected = {k+f for k in "A23FNK" for f in "BCDS"} | {"7C","7D"}
    require(len(tableau)==25 and {x["编码"] for x in tableau+[outside]}==expected,
            "The recorded grid is not a complete 26-card spread")
    def names(seq):
        return [tableau[j-1]["原牌"] for j in seq]
    def around(k):
        i,j=divmod(k-1,5)
        slots=[5*(i+di)+j+dj+1 for di,dj in ((-1,0),(0,-1),(0,1),(1,0))
               if 0<=i+di<5 and 0<=j+dj<5]
        return names(slots)
    sample = {"首列所示当下": [1,6,11,16,21], "主对角所示当下":[1,7,13,19,25],
              "一条近程斜线":[3,7,11], "首尾应问":[1,25], "另一角对":[5,21]}
    return {"编号":"仅就图面从左上到右下逐行编号 1 至 25，阵外牌另列。并非发牌时间。",
            "逐列": [names(range(k,26,5)) for k in range(1,6)],
            "对角": [names([1,7,13,19,25]),names([5,9,13,17,21])],
            "中心与阵外":names([13])+[outside["原牌"]],
            "两两对位":[names([j,26-j]) for j in range(1,13)],
            "位置邻接":{tableau[k-1]["原牌"]:around(k) for k in range(1,26)},
            "一种阅读例表":{tag:{"位置":seq,"牌":names(seq)} for tag,seq in sample.items()},
            "边界":"例表按常见五行图式索引，原作者的细则不全。只恢复原方向标记。阵外另与中心对照。"
            }


def prepare(chart):
    deck = chart["system"]
    ordered = []
    by_rank = defaultdict(list)
    suits = Counter()
    pairs = []
    seen = set()
    for draw, sides in zip(chart["positions"],chart["orientation"],strict=True):
        label,*names=draw
        cards=[]
        for symbol,side in zip(names,sides,strict=True):
            card=lookup(deck,symbol)
            code=card["编码"]
            card["方向"]={"unmarked":"未记","not_applicable":"不适用","reversed":"明示逆位",
                         "upright":"明示正位"}[side]
            if code.startswith("P"):
                require(side=="not_applicable" and label.endswith("对"),"Unsupported pair convention")
            else:
                require(code not in seen, "Repeated card identity")
                seen.add(code)
                by_rank[card["值"]].append(symbol)
                suits[card["花色"]]+=1
            if side=="reversed":
                require(code=="5C" and deck=="napoletane","Reverse reading unavailable")
                card["原帖列出的逆义"]="远离的人重新靠近，或中断的感情恢复往来"
            cards.append(card)
        if label.endswith("对"):
            pairs.append({"原位":label,**paired(cards)})
        ordered.append({"原位":label,"资料":cards})
    out={"逐位索引":ordered, "同值牌":{str(k):v for k,v in by_rank.items() if len(v)>1},
         "明示花色计数":dict(suits),
         "说明":"通常意涵与另一读法分列，供参考。方向未记不默认正位。只列实际记录的牌。"}
    if pairs:
        require(len(pairs)==len(ordered), "Mixed pair convention")
        out["依次出现的同点对"]=pairs
        out["组合说明"]="按同点配对表顺序查阅。只记点数的牌对不推断花色。"
    layout=[r["资料"] for r in ordered]
    shape=[len(x) for x in layout]
    if shape == [5,5,5,5,5,1]:
        out["二十六张方阵"]=matrix(layout)
    if shape == [1,2,3]:
        require(deck=="piacentine","Unexpected pyramid")
        out["金字塔相邻层"] = [{"上":card["原牌"], "左下":layout[i+1][j]["原牌"],
                                "右下":layout[i+1][j+1]["原牌"]}
                              for i,line in enumerate(layout[:2]) for j,card in enumerate(line)]
    return out


def all_cases():
    views={}
    for row in read("cases.json"):
        chart=row["chart"]
        views[row["case_id"]]={"native":{"chart":chart,"reference":prepare(chart)},
                               "recorded_only":{"chart":chart,"reference":{}},
                               "question_only":{"chart":{},"reference":{}}}
    return views, {"archive":"Italian regional decks", "named_decks":2, "preserve_orientation":True}


def paper(row, view):
    require(view in VIEWS,"Unknown input condition")
    if view=="question_only":
        return {k:v for k,v in row.items() if k!="chart"}
    if view=="recorded_only":
        return row
    return dict(row, chart={**row["chart"],"reference":prepare(row["chart"])})


def check_open(packet, original):
    chart=packet["chart"]
    require({k:v for k,v in chart.items() if k!="reference"}==original["chart"], "Different source")
    notes=chart["reference"]
    if chart["system"]=="piacentine":
        require(len(notes["金字塔相邻层"])==3 and sum(notes["明示花色计数"].values())==6, "Pyramid incomplete")
    else:
        require(len(notes["同值牌"]["8"])==4 and sum(notes["明示花色计数"].values())==5,
                "Four named figures missing")


def check_catalog(panel, plan):
    for name in METHODS:
        guide=BOOK["deck"][name]
        require(len(guide)==40,"Wrong deck size")
        for k,e in guide.items():
            require(lookup(name,e["中文"])["编码"]==k and ORDER.index(k[0])+1==e["序值"] and e["通常意涵"],
                    "Card value mismatch")
    rows=read("cases.json")+read("open/cases.json")+read("piacentine/cases.json")
    require(len({r["case_id"]for r in rows})==8, "Repeated case")
    require(Counter(r["method"] for r in rows)=={"napoletane":7,"piacentine":1}, "Wrong attribution")
    refs=[prepare(r["chart"]) for r in rows]
    require(sum(sum(z["明示花色计数"].values())for z in refs)==88, "Named card count differs")
    require(sum(len(z.get("依次出现的同点对",[]))for z in refs)==13, "Paired groups omitted")
    require(sum("二十六张方阵" in z for z in refs)==2, "Wrong number of 26-card grids")
    for case,source in panel.sources.items():
        require(set(panel.packets[case]["baseline"]["options"].values())=={"是","否"} and
                source["opening"]["posted"] < source["feedback"]["posted"],"Unlike yes/no or invalid chronology")
    require(len({r["cluster"] for r in panel.sources.values()})==6, "Unexpected repeated owner")


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("--deck",choices=METHODS,required=True)
    cli.add_argument("--card",required=True)
    args=cli.parse_args()
    print(json.dumps(lookup(args.deck,args.card),ensure_ascii=False,indent=2))
