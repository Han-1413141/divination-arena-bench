"""Read native facts without changing schools. Derive only separately labeled comparisons."""
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from chart_plugins import qimen, liuren as lr, najia
from community_cases.engine.meihua_zhouyi import LINE_TEXTS
from field_round16.exam import liuren_help
from field_round17.exam import assist as qimen_index
from study_resources.clock_replay.plates import build
from study_resources.hexagram_views_by_source.engine import yi_rules
from study_resources.timed_hexagrams.exam import boards, require

RULES = json.loads((ROOT / "field_round16/time/validation.json").read_bytes())["rule_versions"]
TITLES = {"najia": "纳甲六爻，保留本卦和动爻，按月建与日柱装卦。",
          "xiaochengtu": "小成图，本卦、变卦和各自互卦入八宫，附正推路径。"}
PALACES = "坎坤震巽中乾兑艮离"
ELEMENTS = "水土木木土金金土火"
DIRECTIONS = ("北","西南","东","东南","中","西北","西","东北","南")
STARS = dict(zip("蓬芮冲辅禽心柱任英", range(1, 10)))
DOORS = dict(zip("休死伤杜中开惊生景", range(1, 10)))


def question_clock(row):
    chart = row["chart"]
    if "公历时刻" in chart:
        wall = chart["公历时刻"]
        pillars = [chart["四柱"][k] for k in "年月日时"]
    else:
        wall = row["reference"]["cast_local_time"]
        stated = row["reference"].get("recorded_clock_pillars", chart["pillars"])
        pillars = [stated[k] for k in ("year", "month", "day", "hour")]
    moment = datetime.fromisoformat(wall)
    require(moment.tzinfo is None and all(p in lr.DAYS for p in pillars), "Invalid source timestamp")
    return moment, pillars


def common(moment, pillars):
    day = pillars[2]
    void = {name: lr.dayfacts(value)[1] for name, value in zip("年月日时", pillars)}
    return {"原载钟时":moment.isoformat(timespec="seconds"), "钟时四柱按年月日时":pillars,
            "钟时四柱旬空":void,
            "次日起十二日": [
                {"日期":str(moment.date() + timedelta(days=k)),
                 "日柱":lr.DAYS[(lr.DAYS.index(day) + k) % 60]} for k in range(1, 13)]}


def interaction(label, original, here):
    element = ELEMENTS[original - 1]
    return dict(标记=label, 本宫=original, 五行=element, 本宫与落宫相同=original == here,
                本宫与落宫相对=original != 5 and original + here == 10,
                与落宫关系=najia.relation_text(label, element, "宫", ELEMENTS[here-1]))


def enrich_qimen(chart, pillars):
    rows = {}
    void = lr.dayfacts(pillars[3])[1]
    for p in chart["九宫"]:
        n = p["宫数"]
        require(PALACES[n-1] == p["宫"] and n not in rows, "Bad palace")
        branches = [b for b in lr.BRANCHES if qimen.PALACE[b] == n]
        door = (p["门"] or "").removesuffix("门")
        stars = (p["星"] or "").replace("天","")
        if p.get("天禽寄宫") and "禽" not in stars:
            stars += "禽"
        rows[n] = dict(宫名=p["宫"], 方位=DIRECTIONS[n-1], 宫五行=ELEMENTS[n-1],
                       地支=branches, 时空所涉支=[b for b in branches if b in void],
                       九星=[interaction("天"+s, STARS[s], n) for s in stars],
                       八门=interaction(door+"门", DOORS[door], n) if door else None)
    for key,value in chart["旬空"].items():
        require(set(value)==set(lr.dayfacts(chart["四柱"][key])[1]), "Unmatched void")
    return rows


def enrich_liuren(row):
    chart = row["chart"]
    ref = liuren_help(dict(native_chart=chart, method=row["method"], chart_lookup=row["reference"]))
    ref["time_zone_basis"] = row["reference"]["time_zone_basis"]
    day = chart["pillars"]["day"]
    hidden, empty = lr.dayfacts(day)
    require(set(empty)==set(chart["void_branches"]), "Void differs")
    if row["method"] == "daliuren":
        ref["天地盘细目"] = [
            dict(地盘=b, 天盘=h, 天将=v["deity"], 天盘五行=lr.ELEMENTS[h], 六亲=lr.element_relation(day[0],h),
                 旬遁=hidden.get(h), 旬空=h in empty, 六合支=najia.UNION[h], 六冲支=najia.CLASH[h])
            for b,v in chart["heaven_plate_by_earth_branch"].items() for h in [v["branch"]]]
    return ref


def rebuild(row, source):
    case = row["case_id"]
    moment, pillars = question_clock(row)
    chart, method = row["chart"], row["method"]
    shared = common(moment, pillars)
    if "subject_year_pillar" in row["reference"]:
        shared["原录年命"] = row["reference"]["subject_year_pillar"]
    views = {}
    check = dict(status=source["clock_status"])
    if method == "qimen":
        extra = dict(qimen_index(row), 宫位生克=enrich_qimen(chart, pillars))
    elif method == "meihua":
        a, b = [najia.canonical_name(chart[k]) for k in ("本卦","变卦")]
        structure = yi_rules.rebuild(a,b,pillars[1][1])
        single = structure["meihua_single"]
        require(structure["moving_positions"] == [chart["动爻"]] and
                chart["互卦"] == single["mutual"]["full_name"], "Hexagram mismatch: "+case)
        for tag,k in (("体卦","body"),("用卦","use")):
            require(chart[tag] == single["roles"][k]["trigram"], "Body/use differs: "+case)
        for tag,k in (("错卦","complement"),("综卦","reversed")):
            require(chart.get(tag) in (None,structure[k]["full_name"]), "Reversal differs")
        extra = dict(row["reference"], 体用互变=single, 错卦复算=structure["complement"],
                     综卦复算=structure["reversed"], 本卦六爻辞自下而上=LINE_TEXTS[a])
        native_pair = boards(a,b,chart["动爻"],pillars)
        for name,plate in native_pair.items():
            short = name.split("_")[0]
            views[short+"_recorded_hexagram"] = dict(chart=plate,reference=dict(
                shared, 依据="以原始梅花卦的本卦与单一动爻换盘。"+TITLES[short]))
    else:
        extra = enrich_liuren(row)
    views["native"] = dict(chart=chart,reference={**shared,**extra})
    if source["clock_status"] != "utc08_assumed":
        return views, check
    earth = chart.get("earth_branch")
    result = build(moment.isoformat(timespec="seconds")+"+08:00",earth,chart["month_general"] if earth else None)
    require(pillars == result["pillars"], "Different clock pillars: "+case)
    plates = result["charts"]
    check.update(pillars_match=True, taiyi=result["taiyi_check"])
    if method == "qimen":
        check["same_ju"] = chart["局数"] == plates["qimen_time"]["ju"]
    if method == "daliuren":
        check["same_transmission_branches"] = (
            [t["branch"] for t in plates["daliuren"]["transmissions"]] ==
            [t["pillar_or_branch"][-1] for t in chart["three_transmissions"]])
    if method == "jinkoujue":
        jk = plates.pop("jinkoujue")
        h,n,g,e = jk["four_positions"]
        require(h["value"] == chart["human_stem"] and e["value"] == earth and
                jk["used_position"] == chart["use_line"] and jk["xunkong"] == chart["void_branches"],
                "Jinkou positions differ")
        for pos,key in ((n,"noble_spirit"),(g,"general_spirit")):
            require(chart[key] == dict(pillar=pos["stem"]+pos["value"],name=pos["name"]), "Jinkou name differs")
        views["native"]["reference"]["四位复算"] = jk
    plum = plates["meihua_time"]
    base = plum["hexagrams"]["base"]["name"]
    change = plum["hexagrams"]["changed"]["name"]
    if method == "meihua":
        check["same_hexagram_pair"] = (a,b) == (base,change)
    time_pair = boards(base,change,plum["moving_line"],pillars)
    for name,plate in {**plates,**time_pair}.items():
        if name in time_pair:
            rule = "时间梅花起卦，"+TITLES[name.split("_")[0]]
            basis = {"本卦":base,"变卦":change,"动爻":plum["moving_line"]}
        else:
            rule = RULES[name]
            basis = {}
        views[name] = dict(chart=plate,reference=dict(shared, **basis, 依据=rule,
                            时区="按东八区标准时试排，原始时区未明示。"))
    return views, check


def all_cases():
    rows = json.loads((HERE/"cases.json").read_bytes())
    sources = json.loads((HERE/"source_index.json").read_bytes())
    packets, records = {}, {}
    for row in rows:
        case = row["case_id"]
        packets[case], records[case] = rebuild(row, sources[case])
    return packets,records


if __name__ == "__main__":
    views, checks = all_cases()
    print(Counter(view for item in views.values() for view in item))
    print([k for k,v in checks.items() if v.get("same_ju") is False])
    print([k for k,v in checks.items() if v.get("same_hexagram_pair") is True])
