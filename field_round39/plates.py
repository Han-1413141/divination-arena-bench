"""Index the independently recorded boards without inferring a clock or a school."""
from datetime import date, timedelta
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
CHOICE_BINDINGS = ("plates.py", "paired.json")
OPEN_BINDINGS = ("../plates.py",)
METHODS = ("daliuren", "qimen")
VIEWS = ("native", "recorded_only", "question_only")
STEM = "甲乙丙丁戊己庚辛壬癸"
BRANCH = "子丑寅卯辰巳午未申酉戌亥"
CYCLE = tuple(STEM[i % 10] + BRANCH[i % 12] for i in range(60))
ELEMENT = "木火土金水"
BY_STEM = dict(zip(STEM, "木木火火土土金金水水"))
BY_BRANCH = dict(zip(BRANCH, "水土木木土火火土金金土水"))
HOUSE = dict(zip(STEM, "寅辰巳未巳未申戌亥丑"))
LORD = dict(zip(BRANCH, ("神后", "大吉", "功曹", "太冲", "天罡", "太乙", "胜光", "小吉",
                              "传送", "从魁", "河魁", "登明")))
GENERAL = dict(zip("贵蛇朱合勾青空虎常玄阴后", ("贵人", "螣蛇", "朱雀", "六合", "勾陈", "青龙",
                               "天空", "白虎", "太常", "玄武", "太阴", "天后")))
RELATIVES = ("兄弟", "子孙", "妻财", "官鬼", "父母")
REL_SHORT = "兄子财官父"
HARMONY = dict(zip(BRANCH, "丑子亥戌酉申未午巳辰卯寅"))
SIX_HARM = dict(zip(BRANCH, "未午巳辰卯寅丑子亥戌酉申"))
TRINES = {"申子辰":"水", "亥卯未":"木", "寅午戌":"火", "巳酉丑":"金"}
HORSE = dict(zip(BRANCH, "寅亥申巳" * 3))
EIGHT = ("坎", "坤", "震", "巽", "中", "乾", "兑", "艮", "离")
DIRECTION = ("北", "西南", "东", "东南", "中", "西北", "西", "东北", "南")
ORIGINS = dict(zip("蓬芮冲辅禽心柱任英", range(1, 10)))
GATE = dict(zip("休死伤杜中开惊生景", range(1, 10)))
PALACE = "水土木木土金金土火"
GROUND = ("子","未申","卯","辰巳","","戌亥","酉","丑寅","午")


def read(name):
    return json.loads((HERE / name).read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def cycle_pair(gz):
    offset = CYCLE.index(gz) // 10 * 10
    return {"旬首": CYCLE[offset],
            "旬空": BRANCH[(offset+10) % 12] + BRANCH[(offset+11) % 12],
            "干五行": BY_STEM[gz[0]], "支五行": BY_BRANCH[gz[1]], "驿马": HORSE[gz[1]]}


def timing(chart):
    clock = chart["公历钟时"]
    year, month, day, hour = chart["四柱"]
    index = (date.fromisoformat(clock[:10]) - date(2000, 1, 7)).days % 60
    z = (int(clock[11:13]) + 1) // 2 % 12
    require(day == CYCLE[index] and hour == STEM[(2 * index + z) % 10] + BRANCH[z],
            "Clock differs from the recorded day or hour")
    return {k: {"干支": v, **cycle_pair(v)} for k,v in zip("年月日时", chart["四柱"])}


def related(lower, upper):
    diff = (ELEMENT.index(upper) - ELEMENT.index(lower)) % 5
    return ("比和","下生上","下克上","上克下","上生下")[diff]


def liuren(chart):
    clock = timing(chart)
    day = clock["日"]["干支"]
    head = CYCLE.index(clock["日"]["旬首"])
    void = clock["日"]["旬空"]
    hour, month = chart["占支"], chart["月将"]
    shift = (BRANCH.index(month) - BRANCH.index(hour)) % 12
    sky = {b: BRANCH[(i + shift) % 12] for i, b in enumerate(BRANCH)}
    board = chart["天地将"]
    require([sky[z] for z in BRANCH] == [v[0] for v in board] and chart["日空"] == void,
            "Earth-sky alignment differs")
    generals = {b[0]: b[1] for b in board}
    require(set(generals.values()) == set(GENERAL), "Missing celestial general")
    noble = next(k for k,v in generals.items() if v == "贵")
    seat = next(k for k,v in sky.items() if v == noble)
    direction = -1 if seat in "巳午未申酉戌" else 1
    require(all(generals[BRANCH[(BRANCH.index(noble) + direction*i) % 12]] == g
                for i,g in enumerate(GENERAL)), "General sequence differs")
    lower = day[0] + sky[HOUSE[day[0]]] + day[1] + sky[day[1]]
    upper = "".join(sky[HOUSE.get(k, k)] for k in lower)
    require(chart["四课"] == [a+b+generals[b] for a,b in zip(lower, upper)], "Four lessons differ")

    def branch(b):
        gz = (BRANCH.index(b) - head) % 12
        stem = "空" if gz >= 10 else STEM[gz]
        rel = (ELEMENT.index(BY_BRANCH[b]) - ELEMENT.index(BY_STEM[day[0]])) % 5
        trine = next(g for g in TRINES if b in g)
        return {"天支": b, "五行": BY_BRANCH[b], "阴阳": "阳阴"[BRANCH.index(b) % 2],
                "月将名": LORD[b], "天将": GENERAL[generals[b]], "日旬遁干": stem,
                "日旬空": b in void, "对日干六亲": RELATIVES[rel],
                "六合": HARMONY[b], "相冲": BRANCH[(BRANCH.index(b)+6) % 12],
                "相害": SIX_HARM[b], "三合": trine + TRINES[trine]}

    lessons = []
    for i,(a,b) in enumerate(zip(lower,upper), 1):
        lo = BY_STEM[a] if a in STEM else BY_BRANCH[a]
        lessons.append({"序": i, "下": a, "上": b, "五行关系": related(lo, BY_BRANCH[b]),
                        "天将": GENERAL[generals[b]], "上神日空": b in void})
    transmissions = []
    for stage, (short, stem, b, g) in zip(("初","中","末"), chart["三传"]):
        data = branch(b)
        require(data["对日干六亲"] == RELATIVES[REL_SHORT.index(short)] and stem == data["日旬遁干"]
                and generals[b] == g, "Recorded transmission differs")
        transmissions.append({"传": stage, "支": b, "将": data["天将"], "六亲": data["对日干六亲"],
                              "旬遁干": stem, "五行": BY_BRANCH[b], "旬空": b in void})
    require(len(transmissions) == len(chart["三传"]) == 3, "Expected three transmissions")
    info = {"四柱资料": clock, "取时": {"时支": hour, "月将": month, "月将名": LORD[month],
                 "日干寄宫": HOUSE[day[0]], "贵人所乘": noble, "贵人所临": seat,
                 "布将": "顺" if direction == 1 else "逆", "是否另列占时": chart["另列占时"]},
            "天地盘": [{"地支": z, **branch(sky[z])} for z in BRANCH], "四课": lessons, "三传": transmissions,
            "盘式": "伏吟" if shift == 0 else "返吟" if shift == 6 else "天地异位",
            "注": "六亲取日干为我。日空列与天空将分开。另列的占支用于布盘，时柱沿用钟时。"}
    if "所问日历起点" in chart:
        origin = date.fromisoformat(chart["所问日历起点"])
        info["日支查表"] = {str(origin + timedelta(days=k)): CYCLE[((origin-date(2000,1,7)).days+k)%60]
                              for k in range(12)}
    return info



def qimen(chart):
    clock = timing(chart)
    require([v["旬空"] for v in clock.values()] == chart["四柱旬空"], "Qimen pillar voids differ")
    require(chart["旬首"][:2] == clock["时"]["旬首"] and
            chart["旬首"][2] == "戊己庚辛壬癸"[CYCLE.index(clock["时"]["旬首"]) // 10], "Incorrect hour head")
    palaces = []
    stars, gates = [], []
    for i, row in enumerate(chart["宫表"], 1):
        god, star, sky, gate, earth, marks = row
        item = {"宫": i, "卦": EIGHT[i-1], "方向": DIRECTION[i-1], "宫五行": PALACE[i-1],
                "宫支": GROUND[i-1], "原盘符号": marks, "地盘干": earth}
        if i != 5:
            item.update(神=god, 天盘干=sky, 星=[{"星":"天"+s, "本宫":ORIGINS[s],
                    "五行":PALACE[ORIGINS[s]-1]} for s in star],
                    门=gate+"门", 门本宫=GATE[gate], 门五行=PALACE[GATE[gate]-1],
                    宫门关系=related(PALACE[i-1], PALACE[GATE[gate]-1]).replace("下","宫").replace("上","门"),
                    时空支="".join(z for z in GROUND[i-1] if z in clock["时"]["旬空"]),
                    日空支="".join(z for z in GROUND[i-1] if z in clock["日"]["旬空"]),
                    时马=clock["时"]["驿马"] in GROUND[i-1])
            stars.extend(star)
            gates.append(gate)
        palaces.append(item)
    require(sorted(stars) == sorted(ORIGINS) and sorted(gates) == sorted(set(GATE)-{"中"}),
            "Missing stars or gates")
    require(len(palaces) == 9 and sorted(r["地盘干"][0] for r in palaces) == sorted(STEM[1:]),
            "Missing palaces or stems")
    return {"四柱资料": clock, "九宫": palaces, "注": "宫号按洛书一到九。原注与图示分列。芮禽表示两星同宫，原符号按刊载位置保留。"}


def validated(chart):
    return {"daliuren":liuren, "qimen":qimen}[chart["system"]](chart)


def paper(row, view):
    require(view in VIEWS, "Unknown input condition")
    if view == "question_only":
        return {k:v for k,v in row.items() if k != "chart"}
    if view == "recorded_only":
        return row
    return dict(row, chart={**row["chart"], "reference":validated(row["chart"])})


def all_cases():
    paired = read("paired.json")
    result = {}
    for row in read("cases.json"):
        case = row["case_id"]
        chart = row["chart"]
        result[case] = {"native":{"chart":chart, "reference":validated(chart)},
                        "recorded_only":{"chart":chart, "reference":{}},
                        "question_only":{"chart":{}, "reference":{}}}
        if case in paired:
            other = paired[case]["chart"]
            require(other["system"] == "qimen", "Comparison method differs")
            result[case]["qimen_recorded"] = {"chart":other, "method":"qimen", "reference":validated(other)}
    return result, {"primary":"daliuren", "same_fact_alternatives":len(paired), "origin":"observed"}


def exact(fact, text):
    if fact["case_id"] == "F39EC007":
        require(len(fact["fact"]) == 1 and fact["fact"] in BRANCH, "Invalid date key")
        return text.strip() == fact["fact"]
    return None


def check_open(packet, original):
    info = packet["chart"]["reference"]
    require({k:v for k,v in packet["chart"].items() if k != "reference"} == original["chart"],
            "Reference replaced source readings")
    require(len(info["天地盘"]) == 12 and len(info["四课"]) == 4 and len(info["三传"]) == 3,
            "Incomplete lessons")
    require(("日支查表" in info) == ("所问日历起点" in original["chart"]), "Missing civil conversion")
    if "日支查表" in info:
        require({gz[1] for gz in info["日支查表"].values()} == set(BRANCH), "Incomplete day conversion")


def check_catalog(panel, plan):
    from datetime import datetime
    paired = read("paired.json")
    require(set(paired) == {"F39EC005","F39EC010"}, "Missing duplicate links")
    open_meta = read("open/source_index.json")
    rows = {**open_meta, **panel.sources}
    require(len(rows) == len({r["event_id"] for r in rows.values()}) == 10, "Event counted twice")
    require(len({r["cluster"] for r in rows.values()}) == 2, "Unexpected questioner count")
    require(len({r["respondent"] for r in rows.values()}) == 7, "Unexpected human reference count")
    for case, meta in rows.items():
        times = [datetime.fromisoformat(meta[k]["posted"]) for k in ("opening", "response", "feedback")]
        require(times == sorted(set(times)), "Response or feedback out of sequence")
        if case in paired:
            pair = paired[case]
            mapped = pair["qimen_to_daliuren"]
            require(set(mapped.keys()) == set(mapped.values()) == set("ABCDE"), "Option content mismatch")
            require([meta["method"],*meta["additional_original_methods"]] == ["daliuren","qimen"],
                    "Missing second original chart")
            same_times = [datetime.fromisoformat(pair[k]["posted"]) for k in ("opening","response","feedback")]
            require(max(same_times[0], times[0]) < min(times[1], same_times[1]) and
                    max(times[1], same_times[1]) < min(times[2], same_times[2]), "Late historical reply")
            require(same_times[0] > times[0], "Unexpected source chronology")
    for k, record in panel.cases.items():
        packet = panel.paper(record, "baseline")
        if record["view"] == "native":
            require(len(packet["reference"]["天地盘"]) == 12, "Missing branch records")
        if record["view"] == "qimen_recorded":
            require(len(packet["reference"]["九宫"]) == 9, "Missing original palace")
    require(sorted(len(v["options"]) for v in read("cases.json")) == [4,5,5,5,6,7], "Original options lost")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Show one precomputed part of a single event.")
    parser.add_argument("case")
    parser.add_argument("--method", choices=METHODS, default="daliuren")
    parser.add_argument("--part")
    args = parser.parse_args()
    if args.method == "qimen":
        raw = read("paired.json")[args.case]["chart"]
    else:
        raw, = (row["chart"] for row in read("cases.json")+read("open/cases.json") if row["case_id"] == args.case)
    detail = validated(raw)
    print(json.dumps(detail[args.part] if args.part else detail, ensure_ascii=False, indent=2))
