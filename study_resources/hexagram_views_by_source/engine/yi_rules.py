"""易卦传统结构计算。六画均从初爻向上读。Python 3.10+，仅用标准库。"""
from __future__ import annotations

from datetime import datetime, timedelta
import re

# 卦序及上下卦行列是传统规则数据。三位码起首一位为单卦的初爻。
TRIGRAMS = {
    "乾": ("111", "天", "金"), "兑": ("110", "泽", "金"),
    "离": ("101", "火", "火"), "震": ("100", "雷", "木"),
    "巽": ("011", "风", "木"), "坎": ("010", "水", "水"),
    "艮": ("001", "山", "土"), "坤": ("000", "地", "土"),
}
TRIGRAM_BY_BITS = {value[0]: name for name, value in TRIGRAMS.items()}
HEXAGRAM_ROWS = (
    "乾 履 同人 无妄 姤 讼 遁 否", "夬 兑 革 随 大过 困 咸 萃",
    "大有 睽 离 噬嗑 鼎 未济 旅 晋", "大壮 归妹 丰 震 恒 解 小过 豫",
    "小畜 中孚 家人 益 巽 涣 渐 观", "需 节 既济 屯 井 坎 蹇 比",
    "大畜 损 贲 颐 蛊 蒙 艮 剥", "泰 临 明夷 复 升 师 谦 坤",
)
KING_WEN = (
    "乾 坤 屯 蒙 需 讼 师 比 小畜 履 泰 否 同人 大有 谦 豫 "
    "随 蛊 临 观 噬嗑 贲 剥 复 无妄 大畜 颐 大过 坎 离 咸 恒 "
    "遁 大壮 晋 明夷 家人 睽 蹇 解 损 益 夬 姤 萃 升 困 井 革 鼎 "
    "震 艮 渐 归妹 丰 旅 巽 兑 涣 节 中孚 小过 既济 未济"
).split()
NAMES = {
    TRIGRAMS[lower][0] + TRIGRAMS[upper][0]: name
    for upper, row in zip(TRIGRAMS, HEXAGRAM_ROWS)
    for lower, name in zip(TRIGRAMS, row.split())
}
BITS = {name: bits for bits, name in NAMES.items()}
KING_WEN_NUMBER = {name: n for n, name in enumerate(KING_WEN, 1)}
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
GROUND = {1:"坎", 2:"坤", 3:"震", 4:"巽", 6:"乾", 7:"兑", 8:"艮", 9:"离"}
MONTH_STRENGTH = {
    "寅卯": ("春","震巽","坤艮"), "巳午": ("夏","离","乾兑"),
    "申酉": ("秋","乾兑","震巽"), "亥子": ("冬","坎","离"),
    "辰戌丑未": ("四季土月","坤艮","坎"),
}
GENERATES = dict(zip("木火土金水","火土金水木"))
CONTROLS = dict(zip("木土水火金","土水火金木"))
LINE_VALUE = {("0","1"):6, ("1","1"):7, ("0","0"):8, ("1","0"):9}

def hex_bits(value):
    if isinstance(value,str):
        if re.fullmatch(r"[01]{6}",value):
            return value
        if value in BITS:
            return BITS[value]
    raise ValueError("卦须用六位卦画（初爻在左）或本程序所列的简体卦名。")

def hexagram(bits):
    name = NAMES[bits]
    lower, upper = TRIGRAM_BY_BITS[bits[:3]], TRIGRAM_BY_BITS[bits[3:]]
    upper_image, lower_image = TRIGRAMS[upper][1], TRIGRAMS[lower][1]
    full_name = upper+"为"+upper_image if upper==lower else upper_image+lower_image+name
    return {"name":name,"full_name":full_name,"king_wen":KING_WEN_NUMBER[name],
            "upper":upper,"upper_image":upper_image,"lower":lower,"lower_image":lower_image,
            "bits_bottom_up":bits}

def from_line_values(values):
    if not isinstance(values,(list,tuple)) or len(values)!=6 or any(type(i) is not int or i not in (6,7,8,9) for i in values):
        raise ValueError("从初爻至上爻须恰好给六个整数爻值，每项为6、7、8或9。")
    return "".join(str(v%2) for v in values), "".join("1" if v in (6,7) else "0" for v in values)

def from_positions(base, positions):
    bits = hex_bits(base)
    if not isinstance(positions,(list,tuple)) or any(type(i) is not int or not 1<=i<=6 for i in positions) or len(set(positions))!=len(positions):
        raise ValueError("动位须为互不重复的1至6整数。静卦请显式给空数组。")
    return bits, "".join(str(1-int(v)) if i in positions else v for i,v in enumerate(bits,1))

def nuclear(bits):
    return bits[1:4]+bits[2:5]

def small_chart(base, changed):
    placement = {9:(base[3:],"本上"),1:(base[:3],"本下"),3:(changed[3:],"变上"),7:(changed[:3],"变下"),
                 4:(base[2:5],"本上互"),2:(base[1:4],"本下互"),8:(changed[2:5],"变上互"),6:(changed[1:4],"变下互")}
    cells = {str(n):{"ground":ground,"sky":TRIGRAM_BY_BITS[placement[n][0]],"from":placement[n][1]} for n,ground in GROUND.items()}
    destination = {ground:n for n,ground in GROUND.items()}
    paths = {}
    for start in GROUND:
        route = []
        palace = start
        while palace not in route:
            route.append(palace)
            palace = destination[cells[str(palace)]["sky"]]
        paths[str(start)] = {"visited":route,"repeated":palace}
    return {"edition":"霍斐然小成图八宫","grid":[[4,9,2],[3,5,7],[8,1,6]],"center":None,
            "cells":cells,"forward_paths":paths,"base_bottom_to_top":base,"changed_bottom_to_top":changed,
            "moving_lines":[pos for pos,(a,b) in enumerate(zip(base,changed),1) if a!=b]}

def relation(body, other):
    a,b = TRIGRAMS[body][2], TRIGRAMS[other][2]
    if a==b: return "比和"
    if GENERATES[a]==b: return "体生对方"
    if GENERATES[b]==a: return "对方生体"
    return "体克对方" if CONTROLS[a]==b else "对方克体"

def month_qi(branch):
    if branch is None: return None
    if type(branch) is not str or len(branch)!=1 or branch not in BRANCHES:
        raise ValueError("月建须是一个地支。")
    group,vigorous,weak = next(value for members,value in MONTH_STRENGTH.items() if branch in members)
    return {"month_branch":branch,"group":group,"vigorous":list(vigorous),"weak":list(weak)}

def compact_description(bits):
    source=hexagram(bits)
    return {k:source[k] for k in ("name","full_name","bits_bottom_up","upper","lower")}

def single_moving(base, changed, positions, month_branch):
    if len(positions)!=1:
        return None
    position = positions[0]
    body_half,use_half = ("upper","lower") if position<=3 else ("lower","upper")
    original,target = compact_description(base),compact_description(changed)
    use_changed = base in ("000000","111111")
    mutual = compact_description(nuclear(changed if use_changed else base))
    body = original[body_half]
    roles = {}
    for key,half,board in (("body",body_half,original),("use",use_half,original),("body_mutual",body_half,mutual),
                           ("use_mutual",use_half,mutual),("changed_use",use_half,target)):
        trigram = board[half]
        roles[key]={"half":half,"trigram":trigram,"element":TRIGRAMS[trigram][2],"relation_to_body":relation(body,trigram)}
    return {"base":original,"changed":target,"moving_position":position,"mutual":mutual,
            "mutual_basis":"变卦" if use_changed else "本卦","mutual_lower_positions":[2,3,4],
            "mutual_upper_positions":[3,4,5],"roles":roles,"month_qi":month_qi(month_branch)}

def rebuild(base, changed, month_branch=None):
    before,after = hex_bits(base),hex_bits(changed)
    if month_branch is not None: month_qi(month_branch)
    values = [LINE_VALUE[pair] for pair in zip(before,after)]
    moving = [i for i, n in enumerate(values,1) if n in (6,9)]
    chapter,target=KING_WEN_NUMBER[NAMES[before]],KING_WEN_NUMBER[NAMES[after]]
    # 本篇同卦居首；其余之卦依文王序排列。
    column=1 if chapter==target else target+int(target<chapter)
    return {"yilin_location":{"source_chapter":chapter,"chapter_row":column},"line_values":values,"moving_positions":moving,"base":hexagram(before),"changed":hexagram(after),
            "nuclear":hexagram(nuclear(before)),"complement":hexagram(before.translate(str.maketrans("01","10"))),
            "reversed":hexagram(before[::-1]),"yilin_pair":[chapter,target],
            "xiaochengtu":small_chart(before,after),"meihua_single":single_moving(before,after,moving,month_branch)}

def native_board(document):
    if not isinstance(document,dict) or document.get("method")!="liuyao":
        raise ValueError("须提供原六爻案例 JSON。")
    chart = document.get("chart")
    if isinstance(chart,list) and len(chart)==1 and isinstance(chart[0],dict):
        chart=chart[0].get("chart")
    if not isinstance(chart,dict):
        raise ValueError("原卷须包含一张六爻盘。")
    return chart

def rebuild_native(document):
    chart=native_board(document)
    base,changed = chart["base"]["bits_bottom_up"],chart["changed"]["bits_bottom_up"]
    result=rebuild(base,changed,chart.get("calendar",{}).get("month_branch"))
    if not isinstance(chart.get("moving_positions"),list) or any(type(i) is not int for i in chart["moving_positions"]) or chart["moving_positions"]!=result["moving_positions"]:
        raise ValueError("原盘所标动位与本、变卦画不一致。")
    lines=chart["lines"]
    if len(lines)!=6:
        raise ValueError("原始爻行数量不等于六。")
    for pos,line in enumerate(lines,1):
        polarity=lambda x:"阳" if x=="1" else "阴"
        if (type(line["position"]) is not int or line["position"]!=pos or line["polarity"]!=polarity(base[pos-1])
            or line["changed"]["polarity"]!=polarity(changed[pos-1]) or line["moving"] is not (pos in result["moving_positions"])):
            raise ValueError(f"第{pos}爻的阴阳或动静与卦画冲突。")
    return result

def lunar_time(year_branch, lunar_month, lunar_day, hour_branch, leap=False):
    if type(lunar_month) is not int or not 1<=lunar_month<=12 or type(lunar_day) is not int or not 1<=lunar_day<=30:
        raise ValueError("农历月数限1至12，日数限1至30。")
    if type(leap) is not bool or any(type(b) is not str or len(b)!=1 or b not in BRANCHES for b in (year_branch,hour_branch)):
        raise ValueError("请输入农历年支、时支及有效的闰月标记。")
    year_count=BRANCHES.index(year_branch)+1
    hour_count=BRANCHES.index(hour_branch)+1
    upper_sum=year_count+lunar_month+lunar_day
    lower_sum=upper_sum+hour_count
    trigram_order=list(TRIGRAMS)
    upper=trigram_order[(upper_sum-1)%8]
    lower=trigram_order[(lower_sum-1)%8]
    moving=(lower_sum-1)%6+1
    before,after=from_positions(TRIGRAMS[lower][0]+TRIGRAMS[upper][0],[moving])
    six=("大安","留连","速喜","赤口","小吉","空亡")
    month_index=(lunar_month-1)%6
    day_index=(month_index+lunar_day-1)%6
    return {"inputs":{"lunar_year_branch":year_branch,"lunar_month":lunar_month,"lunar_day":lunar_day,"hour_branch":hour_branch,"is_leap_month":leap},
            "meihua_time":{"upper_sum":upper_sum,"lower_sum":lower_sum,"moving_line":moving,
                           "structural_chart":single_moving(before,after,[moving],None)},
            "xiaoliuren":{"hour_branch":hour_branch,"palaces":list(six),"month_palace":six[month_index],
                          "day_palace":six[day_index],"hour_palace":six[(day_index+hour_count-1)%6]}}

def civil_time(value):
    """公历转农历使用可选包；固定为东八区既定时间，不依地点换真太阳时。"""
    stamp=datetime.fromisoformat(value)
    if stamp.tzinfo is None or stamp.utcoffset()!=timedelta(hours=8):
        raise ValueError("时刻必须带 +08:00 时区。")
    try:
        from lunar_python import Solar
        from importlib.metadata import version
    except ImportError as exc:
        raise ValueError("公历转换需要安装 lunar_python==1.4.8，亦可直接使用 lunar 命令。") from exc
    if version("lunar_python")!="1.4.8":
        raise ValueError("本版公历入口按 lunar_python==1.4.8 核验。")
    lunar=Solar.fromYmdHms(stamp.year,stamp.month,stamp.day,stamp.hour,stamp.minute,stamp.second).getLunar()
    return lunar_time(lunar.getYearZhi(),abs(lunar.getMonth()),lunar.getDay(),lunar.getTimeZhi(),lunar.getMonth()<0)
