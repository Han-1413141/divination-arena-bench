"""Kipper point-in-time records. Read only the layout and the previously published dictionary."""
from collections import Counter
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from field_round32.reference import kipper32

CHOICE_BINDINGS = ("plates.py","../field_round32/reference/kipper32.py","../field_round32/reference/cards.tsv")
OPEN_BINDINGS = tuple("../"+k for k in CHOICE_BINDINGS)
METHODS = ("kipper",)
VIEWS = ("native","recorded_only","question_only")

def read(path):
    return json.loads((HERE / path).read_bytes())



def require(ok, message):
    if not ok:
        raise ValueError(message)


def prepare(chart):
    """Associate orientation with each physical position. A clarifier does not become a fourth card."""
    require(chart["system"]=="kipper" and not chart.get("deck"),"Unrecognized deck mapping")
    rows=chart["rows"]
    require(len(rows) in (1,2) and len(rows[0]) in (3,5) and
            (len(rows)==1 or len(rows[1])==1), "Unknown reading layout")
    require(not chart["qs"] and chart["cut"] is None, "Unexpected extra cards")
    flat=[v for line in rows for v in line]
    require(len(flat)==len(set(flat)) and all(type(x) is int and 1<=x<=36 for x in flat),
            "Unknown or repeated Kipper card")
    require(chart["orientation_reported"] in ("unknown","partial"), "Unexpected orientation")
    reversed_slots=chart.get("reversed_positions", [])
    require((len(reversed_slots)==1) == (chart["orientation_reported"]=="partial"),"Position unresolved")
    orientation=[["unknown"]*len(line) for line in rows]
    for i,j in reversed_slots:
        require(1<=i<=len(rows) and 1<=j<=len(rows[i-1]), "Orientation outside spread")
        orientation[i-1][j-1]="reversed"
    terms=dict(chart,orientation_reported=orientation)
    if chart.get("relative_facing"):
        require(chart["relative_facing"]==[1,1,2,"back_to"] and rows[0][:2]==[2,6],
                "Unsupported relative direction")
        terms["facing"]=[["unknown"]*len(line) for line in rows]
        terms["facing"][0][0]="left"
    if "roles" in chart:
        require(len(chart["roles"])==len(rows[0]), "Missing position role")
        terms["central_position"]="第1行第3张，主题"
    supplement=chart.get("supplement")
    require(bool(supplement)==(len(rows)>1), "Unknown additional draw")
    result=kipper32.assist(terms)
    result["位置表"]=[]
    roles=chart.get("roles",["顺读"]*len(rows[0]))
    for ir,line in enumerate(rows):
        for ic,number in enumerate(line):
            item={"行":ir+1,"列":ic+1,"牌":number,"牌名":kipper32.CARDS[number]["name_zh"],
                  "角色":roles[ic] if ir==0 else supplement["role"],
                  "摆向":"明载逆位" if orientation[ir][ic]=="reversed" else "未记"}
            result["位置表"].append(item)
    if supplement:
        targets=supplement["columns"]
        require(all(1<=col<=len(rows[0]) for col in targets), "Bad clarifier target")
        result["补牌关系"]={"补牌":rows[1][0],"用途":supplement["role"],
                           "原指明的上行牌位":targets,"所指的牌":[rows[0][col-1] for col in targets]}
    if reversed_slots:
        result["摆向说明"]="只标发帖者明说的逆位。其余摆向未知。各张的释义是通用读法，逆位如何取义依原盘判断。"
    return result

def all_cases():
    views={}
    for row in read("cases.json"):
        chart=row["chart"]
        views[row["case_id"]]={"native":{"chart":chart,"reference":prepare(chart)},
                               "recorded_only":{"chart":chart,"reference":{}},
                               "question_only":{"chart":{},"reference":{}}}
    return views, {"deck_size":36,"reversed_positions":3,"methods":list(METHODS)}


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

    require(len(notes["位置表"])==sum(map(len,chart["rows"])), "Missing layout information")
    require(("补牌关系" in notes)==(len(chart["rows"])>1), "Missing clarifier")


def check_catalog(panel,plan):
    require(set(kipper32.CARDS)==set(range(1,37)), "Incomplete deck")
    for card in kipper32.CARDS.values():
        require(all(card.get(k) for k in ("name_de","name_zh","meaning_zh","extension_zh")),
                "Card missing reference text")
    rows=read("cases.json")+read("open/cases.json")
    sources={**panel.sources,**read("open/source_index.json")}
    require(len(rows)==len(sources)==len({x["case_id"] for x in rows})==11,"Repeated reading")
    require(len({s["cluster"] for s in sources.values()})==9,"Owner links differ")
    require(len({s["reader_group"] for s in sources.values()})==4,"Reader links differ")
    require(Counter(s["site"] for s in sources.values())=={"ezoforum":6,"forotarot":5},"Unknown origin")
    require(all(s["question_post"]["posted"]<=s["opening"]["posted"]<s["feedback"]["posted"]
                for s in sources.values()),"Wrong time order")
    refs={r["case_id"]:prepare(r["chart"]) for r in rows}
    require(sum(len(x["位置表"]) for x in refs.values())==42, "Missing cards")
    require(sum(len(line["相邻"]) for x in refs.values() for line in x["逐行"])==28,
            "Wrong consecutive pairs")
    turns=[(key,x["行"],x["列"],x["牌"]) for key,ref in refs.items()
           for x in ref["位置表"] if x["摆向"]=="明载逆位"]
    require(sorted(turns)==[("F42K007",1,1,15),("F42K008",1,2,5),("F42K009",1,1,36)],"Reversal changed")
    require(refs["F42K004"]["补牌关系"]["所指的牌"]==[11,32],"Clarifier attached incorrectly")
    require(refs["F42K004"]["逐行"][0]["人物与朝向"][0]["面向"]=="左","Relative orientation lost")
    require(sum("补牌关系" in r for r in refs.values())==3, "Wrong extra draws")
    require(sum("指定中心及邻牌" in r for r in refs.values())==2,"Lost declared centers")
    for row in read("cases.json"):
        require(set(row["options"].values())=={"是","否"},"Divergent binary options")


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--card",type=int,required=True,choices=range(1,37))
    print(json.dumps(kipper32.CARDS[parser.parse_args().card],ensure_ascii=False,indent=2))
