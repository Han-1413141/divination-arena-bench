"""Compute four positions from the observations of one predeclared Jin Kou Jue reading."""
from .common import fields

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
DAYS = [STEMS[n % 10] + BRANCHES[n % 12] for n in range(60)]
ELEMENT = dict(zip(STEMS + BRANCHES, "木木火火土土金金水水水土木木土火火土金金土水"))
SPIRITS = "贵人 螣蛇 朱雀 六合 勾陈 青龙 天空 白虎 太常 玄武 太阴 天后".split()
SPIRIT_BRANCHES = "丑巳午卯辰寅戌申未子酉亥"
GENERALS = "神后 大吉 功曹 太冲 天罡 太乙 胜光 小吉 传送 从魁 河魁 登明".split()
NOBLES = ("丑未","子申","亥酉","亥酉","丑未","子申","丑未","午寅","巳卯","巳卯")
LAYERS = ("人元","贵神","将神","地分")

def branch_index(char):
    if not isinstance(char,str) or len(char)!=1 or char not in BRANCHES:
        raise ValueError("须给出一个有效地支")
    return BRANCHES.index(char)

def generated_stem(day_stem,branch):
    return STEMS[(2*STEMS.index(day_stem)+branch_index(branch))%10]

def golden_mouth(inputs):
    fields(inputs,("day_gz","hour_branch","earth_branch"),("month_general","edition_month","day_night"))
    if ("month_general" in inputs)==("edition_month" in inputs):
        raise ValueError("month_general 和 edition_month 必须且只能提供一项")
    day=inputs["day_gz"]
    if day not in DAYS:
        raise ValueError("日干支须为六十甲子之一")
    earth=inputs["earth_branch"]
    hour=inputs["hour_branch"]
    earth_index=branch_index(earth)
    hour_index=branch_index(hour)
    if "edition_month" in inputs:
        number=inputs["edition_month"]
        if type(number) is not int or not 1<=number<=12:
            raise ValueError("原例月序须为1至12的整数")
        general=BRANCHES[-number]
        month_basis="原例以月序称月将，正月亥，十二月子"
    else:
        general=inputs["month_general"]
        month_basis="题面记录或按该版历法另算的月将"
    general_index=branch_index(general)
    mode=inputs.get("day_night","day" if hour in "卯辰巳午未申" else "night")
    if mode not in ("day","night"):
        raise ValueError("day_night 须为 day 或 night")
    day_stem=day[0]
    noble=NOBLES[STEMS.index(day_stem)][int(mode=="night")]
    rotation=1 if noble in "亥子丑寅卯辰" else -1
    spirit_index=(rotation*(earth_index-branch_index(noble)))%12
    spirit=SPIRIT_BRANCHES[spirit_index]
    general_position=BRANCHES[(earth_index+general_index-hour_index)%12]
    positions=(generated_stem(day_stem,earth),spirit,general_position,earth)
    rows=[]
    for index,(layer,char) in enumerate(zip(LAYERS,positions)):
        sequence=STEMS if index==0 else BRANCHES
        rows.append({"layer":layer,"value":char,"element":ELEMENT[char],
                     "yin_yang":"阳" if sequence.index(char)%2==0 else "阴"})
    rows[1].update(stem=generated_stem(day_stem,spirit),name=SPIRITS[spirit_index])
    rows[2].update(stem=generated_stem(day_stem,general_position),name=GENERALS[branch_index(general_position)])
    polarities=[row["yin_yang"] for row in rows]
    count=polarities.count("阳")
    chosen={0:2,2:2,4:1}.get(count)
    if chosen is None:
        chosen=polarities.index("阳" if count==1 else "阴")
    beginning=DAYS.index(day)//10*10
    return {"four_positions":rows,"used_position":LAYERS[chosen],"day_gz":day,"hour_branch":hour,
            "earth_branch":earth,"month_general":general,"month_basis":month_basis,"day_night":mode,
            "day_night_basis":"原案给定" if "day_night" in inputs else "卯至申昼，酉至寅夜",
            "noble_origin":noble,"rotation":"顺" if rotation==1 else "逆",
            "xunkong":[BRANCHES[(beginning+i)%12] for i in (10,11)]}
