"""Offline index calculator for the reproducible nineteen_lut_v1 software convention."""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

EDITION = "nineteen_lut_v1@a557e1e1e3a9ec790f9e0893c0608a7ed163be9e"
STEMS, BRANCHES = "甲乙丙丁戊己庚辛壬癸", "子丑寅卯辰巳午未申酉戌亥"
CYCLE = tuple(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
ZODIACS = "鼠牛虎兔龙蛇马羊猴鸡狗猪"
STEM_VALUE = (9,8,7,6,5,9,8,7,6,5)
BRANCH_VALUE = (9,8,7,6,5,4,9,8,7,6,5,4)
NAMES = ("乾","兑","离","震","巽","坎","艮","坤")
# Each tuple reads from the bottom line to the top.
LINES = ((1,1,1),(1,1,0),(1,0,1),(1,0,0),(0,1,1),(0,1,0),(0,0,1),(0,0,0))
REQUIRED_KIN = ("father_zodiac", "mother_zodiac", "brothers", "spouse_zodiac")
SECTIONS = ("总述","父母","婚姻","子女","功名财帛","健康")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def ordered_trigram(pillar):
    require(pillar in CYCLE, "柱不属于六十甲子")
    total = STEM_VALUE[STEMS.index(pillar[0])] + BRANCH_VALUE[BRANCHES.index(pillar[1])]
    return total, total % 8 or 8

def month_compatible(year, month):
    first_month_stem = (2 * (STEMS.index(year[0]) % 5) + 2) % 10
    offset = (BRANCHES.index(month[1]) - 2) % 12
    return STEMS[(first_month_stem + offset) % 10] == month[0]

def hour_compatible(day, hour):
    expected = (2 * (STEMS.index(day[0]) % 5) + BRANCHES.index(hour[1])) % 10
    return STEMS[expected] == hour[0]

def calculate(year, month, kin):
    require(set(kin) <= set(REQUIRED_KIN), "未知的考刻字段")
    if "brothers" in kin:
        require(type(kin["brothers"]) is int and 0 <= kin["brothers"] <= 5, "兄弟人数须为 0–5，不含本人")
    for key in ("father_zodiac","mother_zodiac","spouse_zodiac"):
        if key in kin:
            require(isinstance(kin[key],str) and kin[key] in list(ZODIACS), "生肖须为十二生肖单字")
    year_sum, lower = ordered_trigram(year)
    month_sum, upper = ordered_trigram(month)
    lines = LINES[lower-1] + LINES[upper-1]
    inner_lower, inner_upper = LINES.index(lines[1:4])+1, LINES.index(lines[2:5])+1
    thousands = upper if upper+6 == 10 else (upper+6) % 10
    base = 1000*thousands + 100*upper + 10*inner_upper + inner_lower
    numbers = [1001+(base+1327*k-1001)%12000 for k in range(8)]
    selectors = [[numbers[(k+j)%8] for j in range(6)] for k in range(8)]
    selected = None
    if set(kin) == set(REQUIRED_KIN):
        selected = (ZODIACS.index(kin["father_zodiac"]) + 3*ZODIACS.index(kin["mother_zodiac"])
                    + 5*kin["brothers"] + 7*ZODIACS.index(kin["spouse_zodiac"])) % 8
    return {"edition":EDITION, "year_month_sums":[year_sum,month_sum],
            "gua":NAMES[upper-1]+"上"+NAMES[lower-1]+"下",
            "inner_upper_lower":[NAMES[inner_upper-1],NAMES[inner_lower-1]],"base":base,
            "ke_ids":numbers, "required_kin_missing":[k for k in REQUIRED_KIN if k not in kin],
            "section_order":list(SECTIONS),"conditional_section_ids":selectors,
            "selected_index_zero_based":selected, "selected_section_ids":None if selected is None else selectors[selected],
            "verse_text_available":False,"scored_facts":0}

def instant(text):
    require(isinstance(text,str),"资料时间须为 ISO 8601")
    result = datetime.fromisoformat(text.replace("Z","+00:00"))
    require(result.utcoffset() is not None,"资料时间须含时区")
    return result

def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj,"重复字段 " + key)
        obj[key] = value
    return obj

def build(packet):
    require(set(packet)=={"edition","case_id","cutoff","observations"} and packet["edition"]==EDITION,
            "输入须标明案号、截止、版本和观测，不接收答案或目标")
    require(type(packet["case_id"]) is str and packet["case_id"].strip(),"缺少案号")
    cutoff = instant(packet["cutoff"])
    observations = packet["observations"]
    require(type(observations) is list,"观测应为列表")
    values = {}
    for row in observations:
        require(type(row) is dict and set(row)=={"field","value","available_at","source_id"},"观测字段不符")
        require(row["field"] in ("birth_pillars",*REQUIRED_KIN) and row["field"] not in values,"无效或重复观测")
        require(type(row["source_id"]) is str and row["source_id"].strip(),"缺少原始来源编号")
        require(instant(row["available_at"]) <= cutoff, "截止后才有的观测不得入盘")
        values[row["field"]] = row["value"]
    pillars = values.pop("birth_pillars", None)
    require(isinstance(pillars,list) and len(pillars) in (2,4) and all(p in CYCLE for p in pillars),"需原载年月二柱或四柱")
    require(month_compatible(*pillars[:2]),"年柱与月柱不符五虎遁")
    if len(pillars) == 4:
        require(hour_compatible(*pillars[2:]),"日柱与时柱不符五鼠遁")
    chart = calculate(*pillars[:2],values)
    return {"case_id":packet["case_id"],"chart":chart}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",help="UTF-8 JSON file or - for stdin")
    args = ap.parse_args()
    try:
        raw=sys.stdin.buffer.read() if args.input=="-" else Path(args.input).read_bytes()
        print(json.dumps(build(json.loads(raw,object_pairs_hook=unique_pairs)),ensure_ascii=False,indent=2))
    except (ValueError, TypeError, OSError, KeyError) as exc:
        ap.exit(2,str(exc)+"\n")
