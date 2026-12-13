"""有版别的实物占、民俗历占与堪舆。只使用标准库和随包公开的规则资料。"""
from __future__ import annotations

import math
import re
from copy import deepcopy
from datetime import date, datetime, timezone, timedelta
from math import atan2, degrees, hypot, isfinite


def fields(obj, required, optional=()):
    if type(obj) is not dict or set(required)-obj.keys() or obj.keys()-set(required)-set(optional):
        raise ValueError("字段缺失或包含未定义的字段")
    return obj

def array(value, minimum=1, maximum=100):
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise ValueError(f"须有 {minimum} 至 {maximum} 个条目")
    return value

def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"整数越界（{low}..{high}）")
    return value

def one(value, options):
    if not isinstance(value, str) or value not in options:
        raise ValueError("类别或枚举值不在所选版本中")
    return value

def snippet(value, maximum=120):
    if type(value) is not str or not value.strip() or len(value)>maximum or not value.isprintable():
        raise ValueError("须给出经过脱敏的单行原始记录")
    return value

def digest(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{64}",value):
        raise ValueError("所需图像或文档摘要必须为SHA-256")
    return value

def fraction(value):
    if type(value) not in (int,float) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("坐标须在0至1之间")
    return value

def strokes(path):
    points=[]
    for pair in array(path,2,256):
        x,y=array(pair,2,2)
        points.append([fraction(x),fraction(y)])
    return points

def blocks(data):
    fields(data,("upward_faces",))
    throws=[]
    for pair in array(data["upward_faces"]):
        a,b=array(pair,2,2)
        count=sum(one(x,("flat","convex"))=="flat" for x in (a,b))
        throws.append({"sequence":len(throws)+1,"upward_faces":[a,b],"form":("阴筊","圣筊","笑筊")[count]})
    return {"throws":throws}

def bone(data):
    fields(data,("material","surface","image_sha256","cracks"))
    cracks=[]
    for item in array(data["cracks"],1,200):
        fields(item,("trace",))
        cracks.append({"crack_number":len(cracks)+1,"trace_xy":strokes(item["trace"])})
    return {"material":one(data["material"],("plastron","scapula","other_bone")),
            "surface":one(data["surface"],("front","back","both")),"pre_reveal_cropped_image_sha256":digest(data["image_sha256"]),
            "normalized_coordinates":"原图左上角为(0,0)，向右下递增","marked_cracks":cracks}

def character(data):
    fields(data,("character","form"),("stroke_paths","image_sha256","recorded_radical"))
    char=snippet(data["character"],1)
    if not any(lo <= ord(char) <= hi for lo,hi in ((0x3400,0x4dbf),(0x4e00,0x9fff),(0xf900,0xfaff),(0x20000,0x323af))):
        raise ValueError("本版仅处理单个汉字")
    form=one(data["form"],("typed","handwritten"))
    if form=="handwritten" and not ("image_sha256" in data or "stroke_paths" in data):raise ValueError("手写例须留字形或真实笔迹")
    row={"original_character":char,"unicode":f"U+{ord(char):04X}","form":form}
    if "stroke_paths" in data:
        row["recorded_strokes"]=[strokes(path) for path in array(data["stroke_paths"],1,128)]
        row["recorded_stroke_count"]=len(row["recorded_strokes"])
    if "image_sha256" in data:row["image_sha256"]=digest(data["image_sha256"])
    if "recorded_radical" in data:row["recorded_radical"]=snippet(data["recorded_radical"],8)
    return row

def dream(data):
    fields(data,("dream_segments",))
    return {"pre_reveal_dream":[{"sequence":i,"account":snippet(text,800)}
                                for i,text in enumerate(array(data["dream_segments"],1,80),1)]}

def observations(method,data):
    if method=="palm_record":
        fields(data,("hand","image_sha256","lines"))
        lines=[]
        for item in array(data["lines"],1,64):
            fields(item,("line_kind","trace"))
            lines.append({"line":one(item["line_kind"],("heart","head","life","fate","other")),"trace_xy":strokes(item["trace"])})
        return {"hand":one(data["hand"],("left","right")),"unidentified_image_sha256":digest(data["image_sha256"]),"lines":lines}
    fields(data,("view","image_sha256","landmarks"))
    marks=[]
    for item in array(data["landmarks"],1,64):
        fields(item,("region","xy"))
        x,y=array(item["xy"],2,2)
        marks.append({"region":one(item["region"],("forehead","brow","eye","nose","cheek","mouth","chin","ear")),"point":[fraction(x),fraction(y)]})
    return {"view":one(data["view"],("frontal","left_profile","right_profile")),"approved_image_sha256":digest(data["image_sha256"]),"landmarks":marks}

def _fields(data, required, optional=()):
    if not isinstance(data, dict):
        raise ValueError("输入须为对象")
    missing = set(required) - set(data)
    extra = set(data) - set(required) - set(optional)
    if missing or extra:
        raise ValueError(f"缺少 {sorted(missing)}，未许可字段 {sorted(extra)}")

def _integer(x, low, high):
    if type(x) is not int or not low <= x <= high:
        raise ValueError(f"需要 {low} 到 {high} 的整数")
    return x

def _cells(x, size):
    if not isinstance(x, list) or len(x) != size:
        raise ValueError(f"需要恰好 {size} 个原始观测")
    return x

MO_SYLLABLES = ("AH", "RA", "PA", "TSA", "NA", "DHI")

MO_FACES = ("DHI", "RA", "PA", "NA", "TSA", "AH")

MO_CATEGORIES = dict(zip(MO_SYLLABLES, ("空", "火", "水", "风", "地", "智慧")))

MO_DIRECTIONS = dict(zip(MO_SYLLABLES, ("中央（亦可指遍一切方）", "西", "南", "北", "东", "中央")))

def _mo(data):
    if set(data) == {"ordered_pips"}:
        syllables = [MO_FACES[_integer(v, 1, 6)-1] for v in _cells(data["ordered_pips"], 2)]
        input_kind = "numbered_die"
    else:
        _fields(data, ("ordered_syllables",))
        syllables = []
        for v in _cells(data["ordered_syllables"], 2):
            if not isinstance(v, str) or v.upper() not in MO_SYLLABLES:
                raise ValueError("音节须与本版本的六面一致")
            syllables.append(v.upper())
        input_kind = "syllable_die"
    row, col = [MO_SYLLABLES.index(s)+1 for s in syllables]
    return {
        "edition": "mipham_goldberg_snow_lion",
        "input_kind": input_kind,
        "rolls": [{"throw": i, "syllable": s, "element_or_wisdom": MO_CATEGORIES[s],
                   "direction": MO_DIRECTIONS[s]} for i,s in enumerate(syllables,1)],
        "table_row": row, "table_column": col, "entry_number": 6*(row-1)+col,
        "ordered_pair": " ".join(syllables),
    }

ROKUYO = ("大安", "赤口", "先勝", "友引", "先負", "仏滅")

def _rokuyo(data):
    _fields(data, ("old_month","old_day"), ("is_leap_month","days_in_month"))
    month = _integer(data["old_month"], 1, 12)
    length = _integer(data.get("days_in_month",30),29,30)
    day = _integer(data["old_day"],1,length)
    leap = data.get("is_leap_month")
    if "is_leap_month" in data and type(leap) is not bool:
        raise ValueError("闰月标志须为布尔值")
    remainder = (month+day)%6
    return {"edition":"modern_japanese_rokuyo", "old_month":month, "old_day":day, "is_leap_month":leap,
            "remainder_mod_6":remainder, "rokuyo":ROKUYO[remainder], "first_day_rokuyo":ROKUYO[(month+1)%6]}

COWRY_RULERS = ("Sun","Mars","Jupiter","Mercury","Venus","Saturn","Moon","Rahu")

def _cowries(data):
    if set(data)=={"observed_remainders"}:
        digits=[_integer(x,1,8) for x in _cells(data["observed_remainders"],3)]
        if sum(digits)%8 != 108%8:
            raise ValueError("三个余数不可能来自本版本的108枚贝")
        provenance="reported_remainders"
    else:
        _fields(data, ("left","front","right"))
        counts=[_integer(data[p],1,106) for p in ("left","front","right")]
        if sum(counts)!=108:raise ValueError("三堆贝总数须为108")
        digits=[(v-1)%8+1 for v in counts]
        provenance="observed_pile_sizes"
    return {"edition":"kerala_deva_prasna_108_cowries", "input_kind":provenance,
            "ashtamangala_number":100*digits[0]+10*digits[1]+digits[2],
            "digits":[{"pile":pile,"period":period,"digit":val,"ruler":COWRY_RULERS[val-1]}
                      for pile,period,val in zip(("left","front","right"),("past","present","future"),digits)]}

_JAPANESE_DIGITS = "〇一二三四五六七八九"

def _kanji_number(i):
    if i==100: return "百"
    if i<10: return _JAPANESE_DIGITS[i]
    tens,ones=divmod(i,10)
    return ("" if tens==1 else _JAPANESE_DIGITS[tens])+"十"+(_JAPANESE_DIGITS[ones] if ones else "")

_OMIKUJI_LOOKUP={_kanji_number(i):i for i in range(1,101)}

def _lot_no(x):
    if type(x) is int:
        return _integer(x,1,100)
    if isinstance(x,str):
        cleaned=x.strip().removeprefix("第").removesuffix("番")
        if cleaned in _OMIKUJI_LOOKUP: return _OMIKUJI_LOOKUP[cleaned]
    raise ValueError("须输入1–100或签面上印的日文汉数字")

def _omikuji(data):
    _fields(data, ("drawn_stick",), ("printed_number","printed_grade"))
    i=_lot_no(data["drawn_stick"])
    if "printed_grade" in data and "printed_number" not in data:
        raise ValueError("必须先核对签纸编号")
    if "printed_number" in data and _lot_no(data["printed_number"])!=i:
        raise ValueError("籤棒、签纸号码不一致")
    grade=data.get("printed_grade")
    if "printed_grade" in data and grade not in ("大吉","吉","半吉","小吉","末小吉","末吉","凶"):
        raise ValueError("签面等级不在此版本列出的等级中")
    return {"edition":"sensoji_kannon_100", "number":i, "drawer_kanji":_kanji_number(i),
            "paper_number_checked":"printed_number" in data,"observed_paper_grade":grade}

JAVA_WEEK = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")

JAVA_MARKET = ("Legi", "Pahing", "Pon", "Wage", "Kliwon")

JAVA_WEEK_VALUE = dict(zip(JAVA_WEEK, (4, 3, 7, 8, 6, 9, 5)))

JAVA_MARKET_VALUE = dict(zip(JAVA_MARKET, (5, 9, 7, 4, 8)))

JAVA_START = date(1633, 7, 8)

BALI_ANCHOR = date(2025, 5, 3)

BALI_WUKU = (
    "Sinta", "Landep", "Ukir", "Kulantir", "Tolu", "Gumbreg", "Wariga",
    "Warigadean", "Julungwangi", "Sungsang", "Dungulan", "Kuningan", "Langkir",
    "Medangsia", "Pujut", "Pahang", "Krulut", "Merakih", "Tambir", "Medangkungan",
    "Matal", "Uye", "Menail", "Prangbakat", "Bala", "Ugu", "Wayang", "Kelawu",
    "Dukut", "Watugunung",
)

BALI_WEEK = ("Redite", "Soma", "Anggara", "Buda", "Wraspati", "Sukra", "Saniscara")

BALI_MARKET = ("Umanis", "Paing", "Pon", "Wage", "Kliwon")

BALI_FESTIVALS = {
    ("Buda", "Kliwon", "Dungulan"): "Galungan",
    ("Saniscara", "Kliwon", "Kuningan"): "Kuningan",
    ("Saniscara", "Kliwon", "Landep"): "Tumpek Landep",
}

YUT = ("mo", "do", "gae", "geol", "yut")

YUT_KO = {"mo": "모", "do": "도", "gae": "개", "geol": "걸", "yut": "윷"}

YUT_VALUES = {"mo": 4, "do": 1, "gae": 2, "geol": 3, "yut": 4}

YUT_IMAGES = {"111": "兒見慈母", "112": "鼠入倉中", "141": "樹木無根"}

SHAGAI = {"horse": "морь", "sheep": "хонь", "goat": "ямаа", "camel": "тэмээ"}

def _one_of(value, allowed):
    if not isinstance(value, str) or value not in allowed:
        raise ValueError("输入须使用指定的名称或面向")
    return value

def _list(value, length):
    if not isinstance(value, list) or len(value) != length:
        raise ValueError(f"须提供 {length} 项原始记录")
    return value

def _keys(inputs, *forms):
    if not isinstance(inputs, dict) or not any(set(inputs) == set(form) for form in forms):
        raise ValueError("原始记录字段与本方法不符")

def _date(inputs):
    _keys(inputs, ("calendar_date",))
    value = inputs["calendar_date"]
    if not isinstance(value, str):
        raise ValueError("须提供已经确定的当地历日 YYYY-MM-DD")
    parsed = date.fromisoformat(value)
    if value != parsed.isoformat():
        raise ValueError("须采用 YYYY-MM-DD 格式")
    return parsed

def _java(inputs):
    _keys(inputs, ("calendar_date",), ("weekday", "pasaran"))
    if "calendar_date" in inputs:
        day = _date(inputs)
        if day < JAVA_START:
            raise ValueError("给定日期早于苏丹阿贡历起点")
        weekday = JAVA_WEEK[day.weekday()]
        pasaran = JAVA_MARKET[(day - JAVA_START).days % 5]
        origin = {"calendar_date": day.isoformat()}
    else:
        weekday = _one_of(inputs["weekday"], JAVA_WEEK)
        pasaran = _one_of(inputs["pasaran"], JAVA_MARKET)
        origin = {"observed_weton": [weekday, pasaran]}
    return {**origin, "weekday": weekday, "pasaran": pasaran,
            "weekday_neptu": JAVA_WEEK_VALUE[weekday], "pasaran_neptu": JAVA_MARKET_VALUE[pasaran],
            "weton_neptu": JAVA_WEEK_VALUE[weekday] + JAVA_MARKET_VALUE[pasaran]}

def _bali(inputs):
    day = _date(inputs)
    delta = (day - BALI_ANCHOR).days
    cycle_index = (83 + delta) % 210
    wuku = BALI_WUKU[cycle_index // 7]
    weekday = BALI_WEEK[cycle_index % 7]
    pancawara = BALI_MARKET[(4 + delta) % 5]
    festival = BALI_FESTIVALS.get((weekday, pancawara, wuku))
    return {"calendar_date": day.isoformat(), "cycle_day_1_to_210": cycle_index + 1,
            "wuku_number": cycle_index // 7 + 1, "wuku": wuku, "saptawara": weekday,
            "pancawara": pancawara, "festival_from_three_checked_names": festival}

def _mongol(inputs):
    _keys(inputs, ("faces",))
    inverse = {mn: en for en, mn in SHAGAI.items()}
    faces = []
    for value in _list(inputs["faces"], 4):
        value = _one_of(value, tuple(SHAGAI) + tuple(inverse))
        faces.append(inverse.get(value, value))
    counts = {name: faces.count(name) for name in SHAGAI}
    return {"faces_in_recorded_order": faces, "animal_names_mn": [SHAGAI[name] for name in faces],
            "face_counts": counts, "four_distinct": len(set(faces)) == 4,
            "attested_pattern": "дөрвөн бэрх" if len(set(faces)) == 4 else None}

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"

STEMS = "甲乙丙丁戊己庚辛壬癸"

SECTORS = ("壬子癸", "丑艮寅", "甲卯乙", "辰巽巳", "丙午丁", "未坤申", "庚酉辛", "戌乾亥")

COMPASS = ("北", "东北", "东", "东南", "南", "西南", "西", "西北")

TRIGRAMS = "坎艮震巽离坤兑乾"

YANG = frozenset("甲庚丙壬乾坤艮巽寅申巳亥")

LOCALS = ("地元龙", "天元龙", "人元龙")

def only(fields, required=(), optional=()):
    if not isinstance(fields, dict):
        raise ValueError("输入须为 JSON 对象")
    missing = set(required).difference(fields)
    unexpected = set(fields).difference((*required, *optional))
    if missing or unexpected:
        raise ValueError(f"缺少字段 {sorted(missing)}；无法识别的字段 {sorted(unexpected)}")

def number(value):
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError("需要有限数值")
    return float(value)

def north(value):
    if value not in ("true", "magnetic", "grid"):
        raise ValueError("north_reference 须为 true、magnetic 或 grid 字符串")
    return value

def profile(name):
    for sector, mountains in enumerate(SECTORS):
        if name in mountains and len(name) == 1:
            slot = mountains.index(name)
            return {"mountain":name, "bearing_center_deg":(sector * 45 + (slot-1)*15) % 360,
                    "palace":TRIGRAMS[sector], "direction":COMPASS[sector], "yuanlong":LOCALS[slot],
                    "polarity":"阳" if name in YANG else "阴"}
    raise ValueError("山名无效")

def sector_of(azimuth):
    angle = number(azimuth)
    if not 0 <= angle <= 360:
        raise ValueError("罗盘角须在 0–360 度之间")
    angle %= 360
    index = int((angle + 7.5) // 15) % 24
    center = index * 15
    offset = ((angle-center+180) % 360)-180
    if abs(abs(offset)-7.5) < 1e-9:
        raise ValueError("给定方位落在两山界线上")
    sector, slot = divmod((index+1)%24, 3)
    return {**profile(SECTORS[sector][slot]), "bearing_deg":angle, "offset_from_center_deg":offset}

def polar_axis(data):
    if "facing_deg" in data and "sitting_deg" in data:
        raise ValueError("只需提供 facing_deg 或 sitting_deg 之一")
    field = "facing_deg" if "facing_deg" in data else "sitting_deg"
    if field not in data:
        raise ValueError("缺少 facing_deg 或 sitting_deg")
    ref = north(data["north_reference"])
    if ref=="grid":
        raise ValueError("地图格网北需先以原案测量参数换算为真北或磁北方位")
    given = sector_of(data[field])
    opposite = sector_of((given["bearing_deg"]+180)%360)
    facing, sitting = (given,opposite) if field == "facing_deg" else (opposite,given)
    return {"north_reference":ref,"ring":"地盘正针","azimuth_rule":"沿用原案选用的北向；不自动补磁偏角","facing":facing,"sitting":sitting}

def surveyed_landform(data):
    only(data,("north_reference","site_type","features"))
    ref=north(data["north_reference"])
    if data["site_type"] not in ("阳宅","阴宅"):raise ValueError("site_type 须为阳宅或阴宅")
    rows=data["features"]
    if not isinstance(rows,list) or not rows:raise ValueError("至少需要一个实测地物")
    outputs=[]
    for row in rows:
        only(row,("kind","east_m","north_m","up_m"))
        if row["kind"] not in ("山顶","山脊点","坡面点","水面点","水口","来水点","道路点","建筑点","树木点","其他地物"):
            raise ValueError("地物类别无效")
        east,north_m,up=(number(row[k]) for k in ("east_m","north_m","up_m"))
        horizontal=hypot(east,north_m)
        if not isfinite(horizontal) or not horizontal:raise ValueError("需有可计算的非零水平距离")
        outputs.append({**row,"horizontal_m":horizontal,"azimuth_deg":degrees(atan2(east,north_m))%360,
                        "elevation_angle_deg":degrees(atan2(up,horizontal))})
    return {"site_type":data["site_type"],"north_reference":ref,"datum":"以本案立极点为原点，东西、南北与高差均以米为单位",
            "features":outputs,"scope":"仅列已实测地物及其几何关系，不推定来龙、穴位和地形吉凶"}

def _temple_lot(edition, data):
    fields(data, ("number",), ("printed_number", "verse_lines", "confirmation_faces"))
    limit = 60 if edition == "beigang_mazu_60" else 100
    lot = integer(data["number"], 1, limit)
    if "printed_number" in data and integer(data["printed_number"], 1, limit) != lot:
        raise ValueError("签棒与签纸的编号不合")
    row = {"number": lot, "total": limit, "paper_number_checked": "printed_number" in data}
    if "verse_lines" in data:
        row["witness_lines"] = [snippet(v, 100) for v in array(data["verse_lines"], 1, 12)]
    if edition == "beigang_mazu_60":
        # 此目录每个天干连续列六签。戍是所据官网目录的实际字形。
        stem_i, branch_i = divmod(lot-1, 6)
        sign = STEMS[stem_i] + BRANCHES[branch_i*2 + stem_i%2]
        row.update({"sexagenary_label": sign, "catalogue_label": sign.replace("戌", "戍")})
        if "confirmation_faces" in data:
            raise ValueError("本版未定义北港签号确认流程")
    else:
        if lot == 1:
            row["attested_story_heading"] = "宋太祖黃袍加身"
        if "confirmation_faces" in data:
            throws = blocks({"upward_faces": data["confirmation_faces"]})["throws"]
            if len(throws) > 3 or any(x["form"] != "圣筊" for x in throws[:-1]):
                raise ValueError("未确认须重抽，此字段只能记同一支签的确认掷次")
            row["confirmation"] = {"throws": throws, "ritual_stage": (
                "redraw" if throws[-1]["form"] != "圣筊" else
                "confirmed" if len(throws) == 3 else "in_progress")}
    return row


# 中文意象根据韩国学中央研究院的编号整理。出处、授权与版本见同目录说明。
YUT_MOTIFS = (
    ("幼儿见到母亲", "老鼠进入粮仓", "夜里得到一支蜡烛", "苍蝇迎来春天", "洪水逆流", "获罪期间立功", "蛾扑向灯火", "金属遇火", "鹤失去翅膀", "饥者有了吃食", "龙游入大海", "龟进入笋竹丛", "树失其根", "死去的人复活", "受冻者有衣可穿", "穷人获得珍宝"),
    ("太阳隐入云里", "久雨之后见太阳", "弓失了配箭", "鸟少了羽翼", "瘦弱的马驮重物", "鹤飞上天空", "饥饿的鹰觅得肉", "车缺了两轮", "婴儿吃到奶", "重病者得药", "蝴蝶找到花", "弓配上了箭", "拜会久未相见的客人", "河里的鱼离开了水", "水面荡起波纹", "龙得到如意珠"),
    ("大鱼回到水中", "暑天送扇", "猛禽失去利爪", "宝珠被丢进江里", "龙头长出角", "贫穷又地位低下", "穷书生得到俸禄", "猫捕获老鼠", "鱼化作了龙", "牛吃上草豆", "树开花后结果", "僧人回归世俗", "出行者思乡", "马匹没有鞭子", "旅人找到路", "阳光照在草上露珠"),
    ("父母有了儿子", "立功者没有得赏", "龙潜入深潭", "盲人径直入门", "黑暗里看见火光", "人没有手臂", "相见有德位者有利", "角制弓缺弦", "风在耳旁起", "幼童获珍宝", "得到的人又失去", "混乱而失吉", "遇事不知所措", "鱼吞了钩子", "飞鸟遇上人", "兄长添了弟弟"),
)


def _yut_motif(code):
    high, middle, low = (int(d)-1 for d in code)
    return YUT_MOTIFS[high][middle*4+low]


def _korea(data):
    _keys(data, ("throw_names",), ("throws",))
    if "throws" in data:
        recorded = []
        for cast in _list(data["throws"], 3):
            sides = [_one_of(v, ("flat", "round")) for v in _list(cast, 4)]
            recorded.append(YUT[sides.count("flat")])
    else:
        aliases = {v: k for k, v in YUT_KO.items()}
        recorded = []
        for value in _list(data["throw_names"], 3):
            name = _one_of(value, tuple(YUT_KO) + tuple(aliases))
            recorded.append(aliases.get(name, name))
    code = "".join(str(YUT_VALUES[name]) for name in recorded)
    return {"throw_names": recorded, "names_ko": [YUT_KO[n] for n in recorded],
            "positions": ["上", "中", "下"], "code": code,
            "motif_zh": _yut_motif(code), "attested_motif": YUT_IMAGES.get(code)}


# 北京时间十二节。每行一个公历年，列序为1月至12月，每格 DDhhmmss。
_MONTHLY_JIE = (
    "06020357 04135131 06082152 05135241 06075512 06123855 07231008 08085034 08111638 09021309 08043944 07205550",  # 1900
    "06075323 04193952 06141053 05194421 06135024 06183627 08050734 08144606 08171015 09080628 08103429 08025237",  # 1901
    "06135133 05013810 06200732 06013726 06193848 07001947 08104619 08202216 08224625 09134510 08161746 08084101",  # 1902
    "06194343 05073117 07015852 06072553 07012522 07060707 08163636 09021550 09044221 09194144 08221323 08143519",  # 1903
    "07013702 05132407 06075139 05131851 06071834 06120058 07223141 08081151 08103758 09013534 08040458 07202520",  # 1904
    "06072706 04191549 06134536 05191428 06131404 06175333 08041959 08135657 08162146 09071936 08094946 08021047",  # 1905
    "06131327 05010354 06193606 06010716 06190829 06234854 08101516 08195134 08221612 09131453 08154654 08080925",  # 1906
    "06191125 05065849 07012705 06065447 07005335 07053256 08155910 09013558 09040202 09190242 08213617 08135926",  # 1907
    "07010107 05124713 06071334 05123946 06063820 06111903 07214800 08072642 08095216 09005051 08032201 07194337",  # 1908
    "06064513 04183231 06130047 05182925 06123050 06171356 08034357 08132228 08154635 09064308 08091303 08013449",  # 1909
    "06123757 05002722 06185630 06002255 06181920 06225620 08092102 08185708 08212210 09122105 08145323 08071653",  # 1910
    "06182052 05061016 07003850 06060432 07000018 07043752 08150455 09004425 09031316 09181456 08204700 08130734",  # 1911
    "07000729 05115331 06062059 05114815 06054703 06102729 07205642 08063710 08090539 09000642 08023838 07185853",  # 1912
    "06055754 04174238 06120858 05173551 06113439 06161324 08023852 08121547 08144224 09054340 08081742 08004101",  # 1913
    "06114251 04232916 06175548 05232150 06172003 06215956 08082712 08180511 08203226 09113447 08141101 08063705",  # 1914
    "06174016 05052526 06234816 06050915 06230244 07034007 08140745 08234741 09021705 09172052 08195738 08122353",  # 1915
    "06232747 05111358 06053721 05105749 06044945 06092539 07195333 08053455 08080459 08230751 08014215 07180609",  # 1916
    "06050927 04165732 06112448 05164954 06104542 06152310 08015013 08113007 08135921 09050208 08073654 08000059",  # 1917
    "06110423 04225305 06172055 05224512 06163811 06211057 08073207 08170724 08193526 09104017 08131852 08054629",  # 1918
    "06165128 05043923 06230529 06042844 06222200 07025636 08132030 08225801 09012737 09163320 08191130 08113747",  # 1919
    "06224047 05102626 06045102 05101454 06041117 06085022 07191836 08045814 08072632 08222908 08010454 07173016",  # 1920
    "06043340 04162012 06104509 05160841 06100417 06144125 08010634 08104325 08130939 09041036 08064530 07231125",  # 1921
    "06101655 04220624 06163349 05215800 06155250 06203015 08065725 08163708 08190619 09100925 08124512 08051038",  # 1922
    "06161400 05040017 06222426 06034547 06213814 07021418 08124211 08222429 09005709 09160322 08184020 08110433",  # 1923
    "06220533 05094932 06041212 05093307 06032539 06080131 07182924 08041214 08064530 08215209 08002911 07165259",  # 1924
    "06035314 04153645 06095950 05152227 06091751 06135622 08002454 08100705 08124001 09034722 08062613 07225217",  # 1925
    "06095417 04213816 06155941 05211817 06150820 06194137 08060536 08154412 08181551 09092451 08120742 08043839",  # 1926
    "06154437 05033002 06215016 06030606 06205304 07012445 08114955 08213123 09000525 09151505 08175654 08102618",  # 1927
    "06213111 05091622 06033714 05085431 06024329 06071709 07174415 08032730 08060145 08210951 07234930 07161716",  # 1928
    "06032201 04150843 06093157 05145113 06084020 06131047 07233138 08090841 08113934 09024702 08052727 07215624",  # 1929
    "06090232 04205107 06151633 05203722 06142659 06185802 08051940 08145658 08172822 09083728 08112012 08035037",  # 1930
    "06145535 05024038 06210206 06022026 06200935 07004145 08110534 08204452 08231715 09142651 08170951 08094015",  # 1931
    "06204503 05082920 06024919 05080619 06015508 06062743 07165215 08023148 08050252 08200938 07224940 07151822",  # 1932
    "06022320 04140916 06083124 05135029 06074145 06121719 07224417 08082530 08105726 09020353 08044258 07211105",  # 1933
    "06081627 04200337 06142620 05194339 06133044 06180121 08042425 08140338 08163608 09074459 08102641 08025631",  # 1934
    "06140219 05014841 06201010 06012621 06191202 06234135 08100532 08194748 08222404 09133540 08161731 08084450",  # 1935
    "06194637 05072916 06014906 05070644 06005630 06053040 07155818 08014310 08042035 08193225 07221438 07144213",  # 1936
    "06014344 04132533 06074424 05130122 06065035 06112248 07214555 08072520 08095923 09011054 08035515 07202616",  # 1937
    "06073108 04191458 06133346 05184839 06123509 06170637 08033121 08131241 08154808 09070124 08094819 08022158",  # 1938
    "06132751 05011026 06192611 06003724 06182102 06225138 08091820 08190327 08214201 09125636 08154330 08081700",  # 1939
    "06192340 05070732 06012358 05063434 06001616 06044402 07150801 08005129 08032914 08184223 07212646 07135751",  # 1940
    "06010354 04124944 06071004 05122455 06060950 06103912 07210304 08064552 08092348 09003812 08032403 07195558",  # 1941
    "06070218 04184834 06130920 05182350 06120650 06163231 08025146 08123018 08150607 09062142 08091107 08014647",  # 1942
    "06125450 05004004 06185830 06001110 06175321 06221857 08083850 08181830 08205508 09121029 08145843 08073250",  # 1943
    "06183915 05062255 06004026 05055358 05233943 06041053 07143602 08001851 08025532 08180843 07205439 07132738",  # 1944
    "06003426 04121922 06063759 05115146 06053635 06100524 07202646 08060503 08083807 08234907 08023411 07190739",  # 1945
    "06061619 04180353 06122438 05173832 06112129 06154842 08021048 08115135 08142725 09054047 08082709 08010011",  # 1946
    "06120620 04235021 06180756 05232008 06170257 06213112 08075548 08174051 08202103 09113717 08142422 08065611",  # 1947
    "06180013 05054200 05235753 05050920 05225213 06032019 07134328 07232617 08020459 08172016 07200632 07123737",  # 1948
    "05234108 04112249 06053916 05105156 06043634 06090649 07193135 08051456 08075409 08231102 08015946 07183324",  # 1949
    "06053843 04172046 06113526 05164427 06102441 06145100 08011317 08105511 08133339 09045139 08074343 08002140",  # 1950
    "06113022 04231326 06172640 05223238 06160915 06203232 08065351 08163726 08191810 09103623 08132636 08060218",  # 1951
    "06170945 05045254 05230718 05041502 05215401 06022018 07124438 07223057 08011342 08163225 07192134 07115533",  # 1952
    "05230202 04104553 06050226 05101236 06035218 06081604 07183454 08041435 08065243 08221025 08010057 07173659",  # 1953
    "06044517 04163041 06104832 05155910 06093810 06140049 08001910 08095904 08123751 09035718 08065034 07232829",  # 1954
    "06103552 04221736 06163057 05213844 06151758 06194325 08060552 08155002 08183146 09095208 08124509 08052246",  # 1955
    "06163017 05041155 05222427 05033109 05210958 06013547 07115759 07214012 08001856 08153553 07182554 07110206",  # 1956
    "05221025 04095437 06041007 05091849 06025822 06072443 07174809 08033203 08061211 08212958 08002001 07165556",  # 1957
    "06040420 04154911 06100452 05151221 06084910 06131211 07233325 08091710 08115849 09031908 08061153 07224935",  # 1958
    "06095818 04214210 06155635 05210302 06143842 06190003 08051952 08150404 08174754 09090948 08120203 08043716",  # 1959
    "06154227 05032309 05213606 05024333 05202233 06004834 07111239 07205944 07234522 08150839 07180201 07103744",  # 1960
    "05214236 04092226 06033439 05084207 06022116 06064600 07170635 08024819 08052912 08205056 07234611 07162554",  # 1961
    "06033456 04151720 06092929 05143414 06080928 06123115 07225105 08083340 08111520 09023753 08053454 07221639",  # 1962
    "06092626 04210744 06151709 05201839 06135157 06181426 08043737 08142524 08171150 09083614 08113219 08041236",  # 1963
    "06152220 05030455 05211559 05021820 05195101 06001143 07103207 07201609 07225926 08142130 07171506 07095303",  # 1964
    "05210157 04084606 06030038 05080643 06014132 06060206 07162122 08020436 08044750 08201107 07230632 07154532",  # 1965
    "06025420 04143748 06085121 05135629 06073026 06114937 07220659 08074856 08103201 09015643 08045515 07213745",  # 1966
    "06084819 04203049 06144153 05194441 06131726 06173618 08035319 08133451 08161742 09074111 08103723 08031728",  # 1967
    "06142610 05020723 05201745 05012053 05185547 05231905 07094137 07192711 07221124 08133423 07162917 07090815",  # 1968
    "05201648 04075852 06021034 05071451 06004947 06051129 07153131 08011406 08035525 08191640 07221120 07145118",  # 1969
    "06020139 04134542 06075827 05130144 06063347 06105213 07211031 08065406 08093753 09010132 08035743 07203719",  # 1970
    "06074506 04192525 06133444 05183600 06120808 06162851 08025107 08124012 08153012 09065834 08095637 08023542",  # 1971
    "06134150 05012013 05192804 05002850 05180110 05222159 07084253 07182829 07211506 08124145 07153923 07081842",  # 1972
    "05192519 04070412 06011236 05061353 05234623 06040650 07142721 08001248 08025924 08182715 07212738 07141023",  # 1973
    "06011955 04130005 06070706 05120500 06053352 06095139 07201106 08055710 08084504 09001439 08031758 07200437",  # 1974
    "06071730 04185912 06130547 05180130 06112711 06154201 08015924 08114453 08143317 09060204 08090236 08014609",  # 1975
    "06125722 05003928 05184806 04234627 05171424 05213113 07075050 07173821 07202812 08115803 07145834 07074056",  # 1976
    "05185103 04063325 06004409 05054544 05231600 06033201 07134752 07233014 08021541 08174356 07204549 07133049",  # 1977
    "06004312 04122657 06063811 05113920 06050832 06092305 07193657 08051740 08080224 08233054 08023401 07192001",  # 1978
    "06063133 04181218 06121938 05171757 06104710 06150511 08012437 08111053 08135945 09053002 08083247 08011748",  # 1979
    "06122853 05000928 05181629 04231442 05164428 05210344 07072356 07170830 07195327 08111914 07141813 07070115",  # 1980
    "05181238 04055523 06000507 05050502 05223447 06025239 07131152 07225709 08014313 08170932 07200829 07125115",  # 1981
    "06000235 04114528 06055434 05105241 06041959 06083553 07185435 08044145 08073143 08230209 08020406 07184805",  # 1982
    "06055842 04173942 06114712 05164423 06101051 06142542 08004313 08102937 08132003 09045104 08075212 08003340",  # 1983
    "06114051 04231844 05172439 04222220 05155057 05200837 07062906 07161753 07190950 08104235 07134532 07062803",  # 1984
    "05173505 04051147 05231621 05041335 05214232 06015956 07121835 07220416 08005301 08162433 07192929 07121621",  # 1985
    "05232802 04110742 06051208 05100607 06033036 06074423 07180045 08034536 08063437 08220645 08011249 07180056",  # 1986
    "06051300 04165140 06105337 05154408 06090535 06131858 07233839 08092913 08122407 09035940 08070540 07235212",  # 1987
    "06110330 04224249 05164632 04213904 05150143 05191453 07053254 07152015 07181131 08094430 07124855 07053428",  # 1988
    "05164555 04042709 05223408 05032954 05205355 06010513 07111925 07210352 07235353 08152719 07183332 07112057",  # 1989
    "05223314 04101400 06041918 05091256 06023526 06064618 07170028 08024532 08053728 08211349 08002330 07171410",  # 1990
    "06042807 04160824 06101215 05150442 06082653 06123817 07225259 08083715 08112721 09030107 08060750 07225600",  # 1991
    "06100831 04214817 05155208 04204508 05140840 05182219 07044015 07142724 07171820 08085129 07115702 07044412",  # 1992
    "05155631 04033709 05214232 05023711 05200143 06001513 07103202 07201758 07230747 08144002 07174533 07103349",  # 1993
    "05214807 04093056 06033742 05083148 06015405 06060452 07161922 08020422 08045507 08202905 07233536 07162253",  # 1994
    "06033405 04151251 06091604 05140806 06073003 06114228 07220100 08075144 08104834 09022712 08053535 07222215",  # 1995
    "06093127 04210754 05150939 04200201 05132602 05174047 07040000 07134849 07164225 08081842 07112633 07041400",  # 1996
    "05152428 04030157 05210407 05015616 05191926 05233231 07094923 07193618 07222849 08140510 07171438 07100452",  # 1997
    "05211809 04085652 06025715 05074457 06010310 06051322 07153025 08011950 08041555 08195545 07230823 07160135",  # 1998
    "06031709 04145703 06085742 05134437 06070100 06110907 07212459 08071406 08100959 09014821 08045751 07214727",  # 1999
    "06090042 04204024 05144240 04193158 05125010 05165834 07031356 07130259 07155910 08073813 07104804 07033702",  # 2000
    "05144916 04022849 05203228 05012422 05184450 05225335 07090642 07185221 07214611 08132501 07163652 07092853",  # 2001
    "05204330 04082405 06022733 05071817 06003718 06044446 07145611 08003918 08033102 08190918 07222149 07151414",  # 2002
    "06022743 04140520 06080452 05125229 06061029 06101943 07203539 08062418 08092014 09010033 08041311 07210509",  # 2003
    "06081833 04195613 05135538 04184319 05120228 05161346 07023116 07121936 07151255 08064918 07095833 07024857",  # 2004
    "05140259 04014302 05194510 05003417 05175250 05220152 07081634 07180321 07205640 08123318 07154226 07083241",  # 2005
    "05194657 04072716 06012840 05061531 05233039 06033659 07135127 07234047 08023901 08182123 07213451 07142649",  # 2006
    "06014010 04131812 06071759 05120439 06052024 06092704 07194144 08053115 08082929 09001129 08032401 07201405",  # 2007
    "06072450 04190024 05125848 04174552 05110326 05151144 07012649 07111610 07141408 08055638 07091034 07020218",  # 2008
    "05131408 04004948 05184731 04233347 05165050 05205904 07071329 07170109 07195737 08114004 07145616 07075214",  # 2009
    "05190847 04064751 06004622 05053030 05224402 06024924 07130223 07224907 08014441 08172629 07204230 07133823",  # 2010
    "06005437 04123256 06062959 05111159 06042313 06082720 07184200 08043326 08073414 08231906 08023456 07192900",  # 2011
    "06064355 04182224 05122103 04170537 05101941 05142554 07004043 07103033 07132901 08051143 07082557 07011856",  # 2012
    "05123338 04001325 05181451 04230227 05161810 05202319 07063436 07162022 07191616 08105830 07141353 07070832",  # 2013
    "05182411 04060316 06000216 05044640 05215926 06020302 07121446 07220228 08010125 08164730 07200640 07130405",  # 2014
    "06002032 04115827 06055540 05103907 06035236 06075810 07181215 08040124 08065934 08224249 08015837 07185321",  # 2015
    "06060823 04174603 05114333 04162731 05094153 05134830 07000321 07095301 07125105 08043323 07074741 07004107",  # 2016
    "05115545 03233404 05173243 04221719 05153102 05193636 07055042 07154001 07183838 08102209 07133749 07063239",  # 2017
    "05174845 04052830 05232811 05041247 05212522 06012909 07114153 07213040 08002942 08161443 07193145 07122555",  # 2018
    "05233858 04111421 06050946 05095128 06030248 06070626 07172033 08031305 08061654 08220540 08012424 07181830",  # 2019
    "06053006 04170319 05105652 04153809 05085123 05125826 06231428 07090611 07120802 08035516 07071355 07000930",  # 2020
    "05112326 03225848 05165342 04213507 05144711 05185206 07050529 07145358 07175256 08093903 07125847 07055706",  # 2021
    "05171404 04045047 05224345 05032014 05202557 06002549 07103801 07202908 07233218 08152228 07184530 07114616",  # 2022
    "05230451 04104233 06043614 05091304 06021846 06061821 07163041 08022253 08052643 08211534 08003535 07173255",  # 2023
    "06044922 04162707 05102245 04150217 05081005 05120954 06222003 07080916 07111120 08025957 07062004 06231703",  # 2024
    "05103247 03221028 05160718 04204836 05135713 05175632 07040459 07135135 07165157 08084113 07120404 07050437",  # 2025
    "05162310 04040208 05215900 05024000 05194844 05234821 07095657 07194243 07224116 08142917 07175205 07105232",  # 2026
    "05220958 04094618 06033933 05081731 06012512 06052548 07153703 08012646 08042828 08201706 07233835 07163741",  # 2027
    "06035439 04153113 05092447 04140306 05071212 05111600 06213018 07072111 07102210 08020831 07052716 06222441",  # 2028
    "05094155 03212047 05151737 04195824 05130746 05170958 07032223 07131144 07161154 08075808 07111646 07041348",  # 2029
    "05153034 04030828 05210318 05014101 05184618 05224430 07085529 07184720 07215250 08134517 07170844 07100737",  # 2030
    "05212309 04085819 06025103 05072824 06003512 06043542 07144851 08004256 08035011 08194259 07230540 07160253",  # 2031
    "06031607 04144859 05084015 04131736 05062552 05102759 06204054 07063244 07093755 08013025 07045417 06215320",  # 2032
    "05090807 03204136 05143222 04190809 05121347 05161327 07022457 07121546 07152022 08071357 07104105 07034456",  # 2033
    "05150431 04024110 05203224 05010615 05180910 05220641 07081739 07180907 07211359 08130707 07163340 07093649",  # 2034
    "05205543 04083135 06022139 05065352 05235457 06035050 07140111 07235421 08030230 08185742 07222352 07152532",  # 2035
    "06024332 04141957 05081151 04124617 05054924 05094701 06195734 07054857 07085500 08004900 07041441 06211603",  # 2036
    "05083405 03201139 05140613 04184404 05114929 05154652 07015509 07114303 07144535 08063751 07100406 07030719",  # 2037
    "05142649 04020348 05195530 05002929 05173113 05212539 07073233 07172120 07202618 08122136 07155053 07085624",  # 2038
    "05201641 04075256 06014304 05061548 05231811 06031531 07132611 07231807 08022404 08181718 07214255 07144506",  # 2039
    "06020339 04133956 05073116 04120533 05050923 05090804 06191916 07051005 07081408 08000534 07032920 06203005",  # 2040
    "05074810 03192511 05131752 04175238 05105433 05144948 07005831 07104843 07135336 08054700 07091308 07021550",  # 2041
    "05133510 04011253 05190550 04234041 05164253 05203815 07064718 07163850 07194531 08114037 07150741 07080916",  # 2042
    "05192523 04065848 06004748 05052018 05222207 06021811 07122753 07222048 08013013 08172745 07205552 07135724",  # 2043
    "06011234 04124421 05063139 04110309 05040532 05080404 06181559 07040840 07071635 07231322 07024203 06194516",  # 2044
    "05070235 03183622 05122506 04165722 05095935 05135705 07000808 07095943 07130531 08050043 07082955 07013538",  # 2045
    "05125604 04003109 05181752 04224503 05154046 05193219 07054021 07153324 07184323 08104230 07141415 07072122",  # 2046
    "05184227 04061805 06000522 05043246 05212837 06012057 07113034 07212557 08003815 08163746 07200725 07131106",  # 2047
    "06002929 04120444 05055414 04102524 05032436 05071824 06172654 07031858 07062812 07222650 07015656 06190055",  # 2048
    "05061848 03175327 05114301 04161429 05091244 05130350 06230855 07085801 07120538 08040507 07073830 07004644",  # 2049
    "05120800 03234354 05173250 04220321 05150206 05185457 07050200 07145237 07180047 08100017 07133347 07064154",  # 2050
    "05180218 04053614 05232210 05034948 05204714 06004050 07104934 07204157 07235126 08155035 07192215 07122845",  # 2051
    "05234840 04112305 05050940 04093727 05023454 05062934 06164006 07023322 07054216 07213956 07010959 06181536",  # 2052
    "05053614 03171309 05110324 04153436 05083340 05122745 06223715 07083007 07113844 08033610 07070615 07001158",  # 2053
    "05113223 03230801 05165537 04212310 05141757 05180735 07041353 07140704 07171940 08092219 07125623 07060330",  # 2054
    "05172240 04045554 05224132 05030819 05200357 05235559 07100519 07200108 07231538 08151908 07185250 07115834",  # 2055
    "05231546 04104714 05043213 04090004 05015804 05055225 06160226 07015609 07050723 07210911 07004325 06175100",  # 2056
    "05051008 03164235 05102705 04145241 05074643 05113623 06214231 07073400 07104410 08024614 07062252 06233443",  # 2057
    "05105837 03223435 05161958 04204403 05133604 05172449 07033136 07132520 07163805 08084118 07121712 07052710",  # 2058
    "05164915 04042401 05220848 05023230 05192402 05231220 07091853 07191247 07222638 08143041 07180544 07111340",  # 2059
    "05223355 04100814 05035409 04081948 05011252 05050137 06150719 07005912 07041040 07201334 06234856 06165737",  # 2060
    "05041830 03155347 05094142 04141026 05070633 05105641 06210208 07065253 07100236 08020410 07053955 06225026",  # 2061
    "05101245 03214705 05153127 04195529 05124729 05163449 07023828 07122858 07154028 08074436 07112234 07043431",  # 2062
    "05155716 04033112 05211426 05013657 05182821 05221737 07082530 07182008 07213335 08133657 07171208 07102047",  # 2063
    "05214118 04091452 05025925 04072424 05001834 05041010 06141939 07001422 07032624 07192801 06230141 06160919",  # 2064
    "05032934 03150341 05084910 04131358 05060527 05095213 06195652 07054919 07090159 08010557 07044237 06215254",  # 2065
    "05091449 03204922 05143408 04185746 05114842 05153554 07014155 07113657 07145321 08070052 07103916 07034830",  # 2066
    "05150705 04023720 05201832 05004037 05173212 05212121 07072910 07172506 07204219 08125058 07163028 07094038",  # 2067
    "05205927 04082903 05020856 04062944 04232036 05030934 06131653 06231109 07022551 07183305 06221325 06152611",  # 2068
    "05024818 03142050 05080234 04122400 05051443 05090320 06191058 07050601 07082039 08002701 07040728 06212220",  # 2069
    "05084732 03202148 05140225 04181947 05110447 05144801 07005204 07104636 07140348 08061321 07095533 07031045",  # 2070
    "05143555 04021050 05195235 05001036 05165513 05203757 07064247 07163909 07195757 08120758 07154842 07090047",  # 2071
    "05202257 04075700 05014056 04060341 04225342 05023956 06124510 06223920 07015508 07180316 06214350 06145627",  # 2072
    "05021850 03135244 05073642 04115916 05044747 05083039 06183050 07042013 07073318 07234116 07032405 06204024",  # 2073
    "05080603 03194115 05132417 04174507 05103309 05141740 07002058 07101313 07132816 08053713 07091942 07023425",  # 2074
    "05135751 04013036 05191121 04233100 05161941 05200641 07061328 07160822 07192356 08113126 07151136 07082427",  # 2075
    "05194703 04071952 05010054 04052020 04220822 05015433 06120023 06215433 07010900 07171452 06205328 06140529",  # 2076
    "05012828 03130306 05064650 04110843 05035803 05074433 06175051 07034629 07070309 07231047 07025015 06200226",  # 2077
    "05072446 03185721 05123753 04165605 05094137 05132445 06232847 07092408 07124338 08045559 07083922 07015245",  # 2078
    "05131329 04004311 05182059 04223724 05152218 05190555 07051143 07150921 07183017 08104326 07142706 07074001",  # 2079
    "05185935 04062757 05000509 04042242 04211039 05005747 06110538 06210306 07002226 07163420 06201839 06133351",  # 2080
    "05005601 03122555 05060243 04101714 05025957 05064110 06164331 07023702 07055437 07220634 07015247 06191147",  # 2081
    "05063836 03181212 05115009 04160308 05084257 05122210 06222506 07082119 07114235 08035731 07074416 07010134",  # 2082
    "05122610 03235822 05173614 04215018 05143137 05181158 07041550 07141250 07173430 08094929 07133542 07065148",  # 2083
    "05181501 04054637 04232504 04034028 04202257 05000244 06100329 06195622 06231422 07152715 06191333 06123111",  # 2084
    "04235619 03112953 05051031 04092820 05021303 05055436 06155620 07014927 07050729 07212028 07010738 06182705",  # 2085
    "05055341 03172626 05110354 04151738 05075856 05113840 06214005 07073327 07105227 08030705 07065543 07001554",  # 2086
    "05114235 03231512 05165200 04210432 05134444 05172431 07032759 07132420 07164423 08085732 07124313 07060021",  # 2087
    "05172517 04045809 04223702 04025248 04193644 04232001 06092558 06192337 06224359 07145621 06184042 06115643",  # 2088
    "04232114 03105439 05043440 04085026 05013151 05051031 06151107 07010440 07042401 07203758 07002448 06174257",  # 2089
    "05050842 03164217 05102131 04143613 05071643 05105458 06205635 07065247 07101551 08023344 07062242 06233950",  # 2090
    "05110157 03223049 05160620 04202009 05130305 05164529 07025053 07124928 07161325 08083124 07122042 07053830",  # 2091
    "05170046 04042849 04220237 04021434 04185616 04223744 06084056 06183600 06215613 07141139 06180052 06112103",  # 2092
    "04224702 03101835 05035424 04080614 05004619 05042636 06143037 07002742 07034942 07200600 06235546 06171717",  # 2093
    "05044459 03161703 05095126 04140001 05063543 05101158 06201400 07061137 07093604 08015518 07054643 06230806",  # 2094
    "05103502 03220704 05154200 04195053 05122554 05160024 07020100 07115838 07152327 08074228 07113239 07045136",  # 2095
    "05161556 04034651 04212311 04013544 04181540 04215425 06075636 06175325 06211700 07133523 06172554 06104550",  # 2096
    "04221053 03094159 05031819 04073015 05000812 05034343 06134123 06233254 07025252 07191054 06230352 06162746",  # 2097
    "05035626 03152900 05090401 04131317 05054853 05092323 06192221 07051632 07083841 08005756 07045040 06221254",  # 2098
    "05093916 03210929 05144237 04185126 05112904 05150746 07011141 07111012 07143409 08065210 07104238 07040315",  # 2099
    "05152916 04030017 05203433 05004348 05172056 05205807 07065902 07165405 07201518 08123113 07162006 07094007",  # 2100
)
_JIE = "小寒 立春 惊蛰 清明 立夏 芒种 小暑 立秋 白露 寒露 立冬 大雪".split()


def _date_facts(data):
    fields(data, ("timestamp",), ("term_boundary",))
    if not isinstance(data["timestamp"], str):
        raise ValueError("需要含时区的 ISO 时间")
    local = datetime.fromisoformat(data["timestamp"].replace("Z", "+00:00"))
    if local.utcoffset() is None:
        raise ValueError("需要明确时区")
    local = local.astimezone(timezone(timedelta(hours=8)))
    if not 1901 <= local.year <= 2099:
        raise ValueError("日期输入须为1901–2099年；更早原历可使用所载月支和日支")
    convention = one(data.get("term_boundary", "local_date"), ("instant", "local_date"))
    def event(ordinal):
        year, month_index = divmod(ordinal, 12)
        digits = _MONTHLY_JIE[year-1900].split()[month_index]
        dd,hh,mm,ss = [int(digits[i:i+2]) for i in (0,2,4,6)]
        return datetime(year, month_index+1, dd,hh,mm,ss, tzinfo=local.tzinfo)
    marker = local.year*12+local.month-1
    turn = event(marker)
    arrived = turn <= local if convention=="instant" else turn.date() <= local.date()
    active = marker if arrived else marker-1
    step = (local.date() - date(2025,2,3)).days
    return {"month_branch": BRANCHES[(active%12+1)%12], "day_branch": BRANCHES[(3+step)%12],
            "day_ganzhi": STEMS[(9+step)%10]+BRANCHES[(3+step)%12], "local_timestamp": local.isoformat(),
            "term_boundary": convention, "current_jie": _JIE[active%12],
            "current_jie_at": event(active).isoformat(), "next_jie": _JIE[(active+1)%12],
            "next_jie_at": event(active+1).isoformat()}


def _officer(method, data):
    if "timestamp" in data:
        facts = _date_facts(data)
        day = _officer(method, {k:facts[k] for k in ("month_branch", "day_branch")})
        return {**facts, **day}
    fields(data, ("month_branch", "day_branch"))
    month = one(data["month_branch"], tuple(BRANCHES))
    day = one(data["day_branch"], tuple(BRANCHES))
    if method == "jianchu_day":
        start = BRANCHES.index(month)
        names = tuple("建除满平定执破危成收开闭")
    else:
        start = (2*(BRANCHES.index(month)-2))%12
        names = "青龙 明堂 天刑 朱雀 金匮 天德 白虎 玉堂 天牢 玄武 司命 勾陈".split()
    table = {branch: names[(i-start)%12] for i, branch in enumerate(BRANCHES)}
    result = {"month_table": table, "day_officer": table[day]}
    if method == "huanghei_day":
        result["classification"] = "黄道" if table[day] in ("青龙","明堂","金匮","天德","玉堂","司命") else "黑道"
    return result


def _mountains(data):
    only(data, ("north_reference",), ("facing_deg","sitting_deg"))
    return polar_axis(data)


def _sensoji(data):
    ruling = _omikuji(data)
    if ruling["number"] == 9:
        if ruling["observed_paper_grade"] not in (None, "大吉"):
            raise ValueError("与本版本有案可核的九号签面不符")
        ruling["published_grade"] = "大吉"
    return ruling


def _character_witness(data):
    import unicodedata
    fields(data, ("character", "form"), ("image_sha256", "stroke_paths", "recorded_radical"))
    glyph = snippet(data["character"], 2)
    base = glyph[0]
    if not unicodedata.name(base, "").startswith(("CJK UNIFIED IDEOGRAPH-", "CJK COMPATIBILITY IDEOGRAPH-")):
        raise ValueError("原始字形须为一个汉字，可带异体字选择符")
    if len(glyph) == 2 and not (0xFE00 <= ord(glyph[1]) <= 0xFE0F or 0xE0100 <= ord(glyph[1]) <= 0xE01EF):
        raise ValueError("第二个码位只能是异体字选择符")
    row = character({**data, "character": base})
    row["original_character"] = glyph
    row["codepoints"] = [f"U+{ord(c):04X}" for c in glyph]
    return row


_FIVE_OFFICERS = {"ear":"採聽官", "brow":"保壽官", "eye":"監察官", "nose":"審辨官", "mouth":"出納官"}


def _face(data):
    supplied = dict(data)
    convention = supplied.pop("nomenclature", None)
    row = observations("face_record", supplied)
    if convention is not None:
        one(convention, ("shenxiang_tushu_jicheng_632",))
        row["nomenclature"] = convention
        for mark in row["landmarks"]:
            mark["five_officers_term"] = _FIVE_OFFICERS.get(mark["region"])
    return row


def _jiaobei(data):
    return blocks(data)


def _record_meta(data):
    fields(data, ("capture_stage",), ("object_sha256", "witness_id", "edition_note", "folio"))
    one(data["capture_stage"], ("before_reveal",))
    if "object_sha256" in data:
        digest(data["object_sha256"])
    for field in ("witness_id", "edition_note", "folio"):
        if field in data:
            snippet(data[field], 100)
    return deepcopy(data)


SOURCES = {'BALI_KEMENAG': {'label': 'Makna Mendalam Hari Suci Kuningan Bagi Umat Hindu dan Jadwal 2025',
                  'url': 'https://bimashindu.kemenag.go.id/berita-pusat/makna-mendalam-hari-suci-kuningan-bagi-umat-hindu-dan-jadwal-2025-74LiK'},
 'BALI_WUKU': {'label': 'Wuku 表', 'url': 'https://www.kalenderbali.info/referensi/show_wuku'},
 'BEIGANG_60': {'label': '北港朝天宫解签园地全60号目录', 'url': 'https://www.matsu.org.tw/?act=jieqianyuandi&cmd=list'},
 'BLOCKS': {'label': '国立台湾历史博物馆筊杯藏品',
            'url': 'https://collections.nmth.gov.tw/CollectionContent.aspx?RNO=2004.025.0955&a=132'},
 'BNF_P3908': {'label': '法国国家图书馆 Pelliot chinois 3908，《新集周公解梦书》',
               'url': 'https://iiif.biblissima.fr/collections/manifest/b632efbbf966df025dadbf6e0487c55083e4e296'},
 'BONE': {'label': '剑桥大学甲骨实物',
          'url': 'https://www.cam.ac.uk/research/news/world-first-as-3000-year-old-chinese-oracle-bones-go-3d'},
 'CHAR': {'label': '教育部《重编国语辞典修订本》测字', 'url': 'https://dict.revised.moe.edu.tw/dictView.jsp?ID=136279&ver=4'},
 'FACE': {'label': 'Wellcome Collection 馆藏历史相术图',
          'url': 'https://content.www.wellcomecollection.org/works/f2c67gs2'},
 'HANDS': {'label': 'Wellcome Collection 馆藏掌纹图', 'url': 'https://wellcomecollection.org/works/nj4c7esb'},
 'JAVA_KRATON': {'label': 'Kalender Jawa Sultan Agungan',
                 'url': 'https://www.kratonjogja.id/en/ragam/21-kalender-jawa-sultan-agungan/'},
 'JAVA_UNS': {'label': 'Pasaran Jawa', 'url': 'https://javanologi.uns.ac.id/2022/10/31/pasaran-jawa/'},
 'JHA_ROKUYO': {'label': '日本水路协会《水路》第191号',
                'url': 'https://www.jha.or.jp/jp/shop/products/suiro/pdf/suiro191.pdf'},
 'JPF_OMIKUJI': {'label': '国际交流基金《ちえちゃんと出かけよう！第1回「浅草」》',
                 'url': 'https://www.kyozai.jpf.go.jp/kyozai/material/KCG00001/4omikuji.pdf'},
 'KERALA_MANUAL': {'label': 'Praśna Mārga, B. V. Raman, part I',
                   'url': 'https://storage.yandexcloud.net/j108/library/touvip7g/Panangadu_Nambudhiri_-_Prasna_Marga_%28Part_I%29.pdf'},
 'KERALA_PRACTICE': {'label': 'Aṣṭamaṅgala Deva Praśna现场记录',
                     'url': 'https://veda.harekrsna.cz/library/Astamangala_deva_prasna.pdf'},
 'KOR_AKS': {'label': '윷점', 'url': 'https://encykorea.aks.ac.kr/Article/E0042795'},
 'KOR_STICKS': {'label': 'The 1st Lunar Month',
                'url': 'https://www.nfm.go.kr/_Upload/BALGANBOOK/817/sesi01.pdf#page=43'},
 'LUNGSHAN_1': {'label': '《龙山寺》季刊第23期·第一首签纸及故事，印刷页7',
                'url': 'https://old.lungshan.org.tw/lungshan/eBooks/023.pdf#page=9'},
 'LUNGSHAN_PRAY': {'label': '艋舺龙山寺语音导览·求签流程', 'url': 'https://old.lungshan.org.tw/Tour_Guide/how_to_prays'},
 'MON_GOV': {'label': '传统游戏及四距骨条', 'url': 'https://sudalgaa.gov.mn/download/TWlMi3#page=399'},
 'MON_HORNIMAN': {'label': 'Divination objects, 1992.337', 'url': 'https://www.horniman.ac.uk/object/1992.337/'},
 'MO_FACES': {'label': 'Mo: Tibetan Divination System, Snow Lion edition',
              'url': 'https://www.tibetanbuddhistencyclopedia.com/en/images/8/85/Mo-tibetan-divination-system.pdf'},
 'MO_PUBLISHER': {'label': 'Jamgön Mipham, Mo: Tibetan Divination System',
                  'url': 'https://www.shambhala.com/products/mo-tibetan-divination-system'},
 'NDL_ROKUYO': {'label': '国立国会图书馆 日本の暦・六曜', 'url': 'https://www.ndl.go.jp/koyomi/chapter3/s3.html'},
 'SENSOJI_FAQ': {'label': '浅草寺FAQ', 'url': 'https://www.senso-ji.jp/faq/'},
 'compass': {'label': '台湾历史博物馆，罗盘藏品2018.024.0235',
             'url': 'https://collections.nmth.gov.tw/CollectionContent.aspx?a=132&rno=2018.024.0235'},
 'hh': {'label': '《钦定协纪辨方书》卷七，黄黑二道', 'url': 'https://zh.wikisource.org/zh-hans/欽定協紀辨方書_(四庫全書本)/卷07'},
 'jc': {'label': '《钦定协纪辨方书》卷四，建除十二神', 'url': 'https://www.shidianguji.com/book/SK1619/chapter/1l9llprtufm7o'},
 'rings': {'label': '《文化資產保存學刊》有关风水罗盘知识体系与地、人、天三盘的研究',
           'url': 'https://scr.tnua.edu.tw/wp-content/uploads/JCR14-%E6%96%87%E8%B3%87%E5%AD%B8%E5%A0%B1.pdf#page=105'}}

SOURCES.update({
    "KOR_REUSE": {"label":"韩国学中央研究院·百科内容利用说明", "url":"https://encykorea.aks.ac.kr/Guide/ContentUse"},
    "CN_FIVE_OFFICERS": {"label":"《古今图书集成》艺术典卷六三二引《神相全编》五官总论", "url":"https://zh.wikisource.org/wiki/欽定古今圖書集成/博物彙編/藝術典/第632卷"},
    "HKO_2025": {"label":"香港天文台《2025年年历》，二月历表", "url":"https://www.hko.gov.hk/tc/gts/astron2025/files/HKO_almanac_2025.pdf#page=7"},
    "LUNAR": {"label":"lunar-python 1.4.8，十二节时刻计算库", "url":"https://pypi.org/project/lunar-python/1.4.8/"},
})

# 每项依次登记中文名、能力、适用版本、至少一种原始输入、可供查用的术语和证据编号。
_SPEC = {
    "jiaobei": ("杯筊", "rule", "taiwan_blocks_nmth",
        "upward_faces=[[flat|convex,flat|convex],…]", "以上抛后朝上的平、凸面为准。双平为笑筊，双凸为阴筊，一平一凸为圣筊。", "BLOCKS"),
    "temple_lots": ("台湾庙签", "edition_lookup", "beigang_mazu_60 lungshan_guanyin_100",
        "number, [printed_number,verse_lines,confirmation_faces]", "同一号码须连同寺院和签本辨认。确认筊属于抽签过程。", "BEIGANG_60 LUNGSHAN_1 LUNGSHAN_PRAY"),
    "omikuji_sensoji": ("浅草寺观音百签", "edition_lookup", "sensoji_kannon_100",
        "drawn_stick,[printed_number,printed_grade]", "籤筒抽棒，以编号查籤柜。公开签纸见第九号，签面所印等第为大吉。", "SENSOJI_FAQ JPF_OMIKUJI"),
    "character_divination": ("测字", "observation", "glyph_witness",
        "character,form,[image_sha256,stroke_paths,recorded_radical]", "原字、录入字形和笔顺是不同信息。笔迹按实录顺序逐画保留，部首只取原录所注。", "CHAR"),
    "oneiromancy": ("梦占", "observation", "dream_witness",
        "dream_segments", "按梦者所述顺序分段。Pelliot chinois 3908 是有馆藏号的解梦书，梦者原话和据本应分列。", "BNF_P3908"),
    "palm_record": ("手相", "observation", "palm_witness",
        "hand,image_sha256,lines[{line_kind,trace}]", "标明左、右手。掌纹名称来自原案标注，轨迹各点用原裁切图的归一化坐标。", "HANDS"),
    "face_record": ("面相", "observation", "face_witness",
        "view,image_sha256,landmarks[{region,xy}],[nomenclature]", "原图视角、可见部位与人工标注分列。坐标从图像左上角起算。", "CN_FIVE_OFFICERS FACE"),
    "pyro_osteomancy": ("甲骨灼兆", "observation", "oracle_bone_witness",
        "material,surface,image_sha256,cracks[{trace}]", "甲或骨须区别；正反面和每道裂痕按实物标注。验辞和事后刻录单独隔离。", "BONE"),
    "mountain24": ("地盘二十四山", "rule", "earth_plate_standard_needle",
        "north_reference, facing_deg 或 sitting_deg", "北起顺时针，二十四山各占十五度。正对的坐、向相差一百八十度。原测采用真北或磁北须注明。", "compass rings"),
    "landform_survey": ("形势堪舆实测", "measurement", "local_topographic_survey",
        "north_reference,site_type,features[{kind,east_m,north_m,up_m}]", "以本案立极点为原点，平距、方位角和仰俯角均以原案所给坐标计算。", "compass rings"),
    "jianchu_day": ("建除十二值日", "rule", "xieji_jianchu",
        "timestamp,[term_boundary] 或 month_branch,day_branch", "月建同支之日为建，循十二地支依次取建除等值日。月支指原历已定的节月。", "jc HKO_2025 LUNAR"),
    "huanghei_day": ("黄黑道十二神值日", "rule", "xieji_huanghei",
        "timestamp,[term_boundary] 或 month_branch,day_branch", "按月支定青龙所起日支，十二神顺布。黄黑是历注类别。", "hh HKO_2025 LUNAR"),
    "mo_mipham": ("藏地麦彭文殊骰卜", "rule", "mipham_goldberg_snow_lion",
        "ordered_pips 或 ordered_syllables", "首掷定行、次掷定列，共三十六项。数字骰以本版本的点音表换算。", "MO_PUBLISHER MO_FACES"),
    "kerala_ashtamangala": ("喀拉拉八吉数", "rule", "kerala_deva_prasna_108_cowries",
        "left,front,right 或 observed_remainders", "108枚贝分左、前、右三堆，分别除以八，余零计八。原仪轨将三位联系于过去、现在、未来。", "KERALA_MANUAL KERALA_PRACTICE"),
    "japan_rokuyo": ("日本六曜", "rule", "modern_japanese_rokuyo",
        "old_month,old_day,[is_leap_month,days_in_month]", "依给定日本旧历月日查六曜。遇到历书异说，须分别保留所据月日。", "NDL_ROKUYO JHA_ROKUYO"),
    "korean_yutjeom": ("朝鲜半岛柶占", "rule", "aks_yutjeom",
        "throws 或 throw_names", "三投分上中下。모与윷在本占法同取数四，区别于行棋时的移动数。六十四象各有中文释义，其中三项另附古文短语。", "KOR_AKS KOR_STICKS KOR_REUSE"),
    "mongol_shagai": ("蒙古四距骨", "rule", "shagai_four_animals",
        "faces", "四枚距骨逐面辨马、羊、山羊、骆驼。四面各异称 дөрвөн бэрх。", "MON_HORNIMAN MON_GOV"),
    "java_weton": ("爪哇 Weton", "rule", "surakarta_yogyakarta_weton",
        "calendar_date 或 weekday,pasaran", "七日和五日重合成 Weton；两周期各自的 Neptu 数相加。须提供已判定的当地历日。", "JAVA_KRATON JAVA_UNS"),
    "bali_pawukon": ("巴厘 Pawukon", "rule", "bali_210_wuku",
        "calendar_date", "210日分三十个 Wuku；返回当日七日序与五日序，另核有三个节名。", "BALI_KEMENAG BALI_WUKU"),
}
METHODS = {key: data[0] for key, data in _SPEC.items()}


def describe(method):
    if method not in _SPEC:
        raise ValueError("未登记方法")
    name, mode, editions, inputs, gloss, ids = _SPEC[method]
    return {"method": method, "name": name, "mode": mode, "editions": editions.split(),
            "inputs": inputs, "local_gloss": gloss,
            "references": {key: deepcopy(SOURCES[key]) for key in ids.split()}}


def lookup(method, edition, key=None):
    """按方法和版别离线查术语。寺签的数字键仅查该寺登记事实。"""
    if method not in _SPEC or edition not in _SPEC[method][2].split():
        raise ValueError("术数与版别不匹配")
    if key is None:
        return _SPEC[method][4]
    if method == "temple_lots":
        return _temple_lot(edition, {"number": key})
    if method == "omikuji_sensoji":
        return _sensoji({"drawn_stick": key})
    if method == "korean_yutjeom" and isinstance(key, str) and re.fullmatch("[1-4]{3}", key):
        return {"motif_zh": _yut_motif(key), "hanmun_excerpt": YUT_IMAGES.get(key)}
    if method == "face_record" and key in _FIVE_OFFICERS:
        return {"edition": "shenxiang_tushu_jicheng_632", "term": _FIVE_OFFICERS[key]}
    if method == "mo_mipham" and isinstance(key, str) and key in MO_SYLLABLES:
        return {"syllable": key, "category": MO_CATEGORIES[key], "direction": MO_DIRECTIONS[key]}
    raise ValueError("该方法没有按这个键登记释义")


def build(method, inputs):
    """生成无事后字段的本地资料。多版本方法要求明确指定 edition。"""
    if method not in METHODS or not isinstance(inputs, dict):
        raise ValueError("需要已登记方法和输入对象")
    metadata = describe(method)
    data = dict(inputs)
    editions = metadata["editions"]
    edition = data.pop("edition", editions[0] if len(editions) == 1 else None)
    if edition not in editions:
        raise ValueError("需要选择本方法已登记的具体版本")
    record = _record_meta(data.pop("record")) if "record" in data else None
    handlers = {"jiaobei": _jiaobei, "temple_lots": lambda x: _temple_lot(edition,x),
                "omikuji_sensoji": _sensoji, "character_divination": _character_witness,
                "oneiromancy": dream, "palm_record": lambda x: observations(method,x),
                "face_record": _face, "pyro_osteomancy": bone,
                "mountain24": _mountains, "landform_survey": surveyed_landform,
                "jianchu_day": lambda x: _officer(method,x), "huanghei_day": lambda x: _officer(method,x),
                "mo_mipham": _mo, "kerala_ashtamangala": _cowries, "japan_rokuyo": _rokuyo,
                "korean_yutjeom": _korea, "mongol_shagai": _mongol, "java_weton": _java, "bali_pawukon": _bali}
    chart = handlers[method](data)
    # 盲态数据只附方法说明；书目及交接用编号留在公开目录和出卷方。
    return {"method": method, "edition": edition, "mode": metadata["mode"], "observed_before": deepcopy(data),
            "pre_reveal_record_supplied": record is not None, "chart": chart, "local_gloss": lookup(method, edition)}
