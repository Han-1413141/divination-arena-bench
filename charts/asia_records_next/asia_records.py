"""地区版本的离线资料准备器。仅接收事前记录；不随机起占。Python 3.10+。"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SPECS = json.loads((ROOT / "methods.json").read_text(encoding="utf-8-sig"))
METHODS = {m: row["name"] for m, row in SPECS.items()}
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
GANZHI = [STEMS[i%10]+BRANCHES[i%12] for i in range(60)]
TAESE = dict(zip(GANZHI, [tuple(int(n) for n in line.split(",")) for line in
"20,18,18 21,16,19 17,14,15 16,12,14 18,10,16 18,13,16 17,17,15 20,15,18 18,13,16 17,11,15 22,14,20 19,12,17 18,16,16 19,14,17 15,12,13 19,15,17 21,13,19 16,11,14 15,15,13 18,13,16 21,16,19 20,14,18 20,12,18 17,10,15 16,14,14 22,17,20 18,15,16 17,13,15 19,11,17 14,9,12 18,18,16 21,16,19 19,14,17 18,12,16 18,10,16 20,13,18 19,17,17 20,15,18 16,13,14 15,11,13 22,14,20 17,12,15 16,16,14 19,14,17 17,12,15 21,15,19 21,13,19 18,11,16 17,15,15 18,13,16 19,16,17 18,14,16 20,12,18 15,10,13 14,14,12 22,17,20 20,15,18 19,13,17 19,11,17 16,9,14".split()]))
JIUSHEN = ("枯娃","尼玛","尼划")
ELEMENTS = tuple("金木水火土")


def require(obj, fields, optional=()):
    if not isinstance(obj,dict) or set(fields)-set(obj) or set(obj)-set(fields)-set(optional):
        raise ValueError("输入须与该版所列字段一致")


def integer(value, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"需要 {low} 至 {high} 的整数")
    return value


def enum(value, choices):
    if not isinstance(value,str) or value not in choices:
        raise ValueError("输入不合此版允许的值")
    return value


def sequence(value, lo, hi):
    if not isinstance(value,list) or not lo <= len(value) <= hi:
        raise ValueError(f"需要 {lo} 至 {hi} 个观察")
    return value


def string(value, limit=200):
    if not isinstance(value,str) or not value.strip() or len(value)>limit or not value.isprintable():
        raise ValueError("请给出脱敏的单行原记录")
    return value


def remainder(value, divisor):
    return (value-1)%divisor+1


def shui(x):
    require(x,["chinese_lunar_month"],["lunar_day","leap"])
    if x.get("leap",False) is not False:
        raise ValueError("该申报档案只列十二个常月，未给出闰月规则")
    cn=integer(x["chinese_lunar_month"],1,12)
    month=(cn+3)%12+1
    result={"shui_month":month,"month_branch":BRANCHES[(month+9)%12],
            "shui_season":"春夏秋冬"[(month-1)//3],
            "festival_listed_in_table":{1:"端节",4:"苏宁喜节",10:"卯节",12:"敬霞节"}.get(month)}
    if "lunar_day" in x: result["recorded_lunar_day"]=integer(x["lunar_day"],1,30)
    return result


# 韓國天文研究院2026年月历，各常月首日干支、当月天数、对应阳历日。
KASI_2026 = tuple(zip("壬戌 壬辰 辛酉 辛卯 庚申 己丑 己未 戊子 戊午 丁亥 丁巳 丁亥".split(),
                       (30,29,30,29,29,30,29,30,29,30,30,30),
                       "2026-02-17 2026-03-19 2026-04-17 2026-05-17 2026-06-15 2026-07-14 2026-08-13 2026-09-11 2026-10-11 2026-11-09 2026-12-09 2027-01-08".split()))


def tojeong(x):
    if "target_lunar_year" in x:
        require(x,["target_lunar_year","birth_lunar_year","birth_lunar_month","birth_lunar_day"],["birth_leap_month"])
        integer(x["target_lunar_year"],2026,2026)
        if x.get("birth_leap_month",False) is not False: raise ValueError("此例的闰月生日口径未核")
        mo=integer(x["birth_lunar_month"],1,12)
        age=2026-integer(x["birth_lunar_year"],1877,2026)+1
        first,length,solar=KASI_2026[mo-1]
        d=integer(x["birth_lunar_day"],1,length)
        facts={"year_ganzhi":"丙午","month_ganzhi":GANZHI[(GANZHI.index("庚寅")+mo-1)%60],
               "day_ganzhi":GANZHI[(GANZHI.index(first)+d-1)%60],"traditional_age":age,
               "lunar_month_length":length,"lunar_birthday":d}
        return {"calendar_facts":facts,"first_day_solar":solar,**tojeong(facts)}
    require(x,["year_ganzhi","month_ganzhi","day_ganzhi","traditional_age","lunar_month_length","lunar_birthday"])
    stems=[enum(x[key],GANZHI) for key in ("year_ganzhi","month_ganzhi","day_ganzhi")]
    numbers=[TAESE[name][i] for i,name in enumerate(stems)]
    age=integer(x["traditional_age"],1,150)
    length=integer(x["lunar_month_length"],29,30)
    day=integer(x["lunar_birthday"],1,length)
    digits=[remainder(base+n,mod) for base,n,mod in zip((age,length,day),numbers,(8,6,3))]
    return {"looked_up":{"太岁数":numbers[0],"月建数":numbers[1],"日辰数":numbers[2]},
            "upper_middle_lower":digits,"book_entry":"".join(map(str,digits))}


def five(x):
    require(x,["marked_faces_up"],["objects"])
    if "objects" in x: enum(x["objects"],("marked_split_sticks","marked_coins"))
    roles=x["marked_faces_up"]
    require(roles,ELEMENTS)
    if any(type(v) is not bool for v in roles.values()): raise ValueError("每面的朝向为布尔值")
    up="".join(e for e in ELEMENTS if roles[e])
    return {"visible_characters":list(up),"hidden_characters":[e for e in ELEMENTS if not roles[e]],
            "subset_size":len(up),"attested_local_example":{''.join(ELEMENTS):"五字皆见", "金":"仅见金字"}.get(up),
            "printed_traditional_class":{''.join(ELEMENTS):"上", "金":"中等"}.get(up),
            "empty_cast_unclassified":not bool(up)}


VN_NAMES=("giao","sách","đơn","trùng")
TRIGRAMS={"111":"乾","110":"兑","101":"离","100":"震","011":"巽","010":"坎","001":"艮","000":"坤"}
KING_WEN=(
    (1,43,14,34,9,5,26,11),(10,58,38,54,61,60,41,19),
    (13,49,30,55,37,63,22,36),(25,17,21,51,42,3,27,24),
    (44,28,50,32,57,48,18,46),(6,47,64,40,59,29,4,7),
    (33,31,56,62,53,39,52,15),(12,45,35,16,20,8,23,2))
TRI_LIST=list(TRIGRAMS.values())


def _hex(bits):
    low,high=TRIGRAMS[bits[:3]],TRIGRAMS[bits[3:]]
    return {"bottom_to_top":bits,"lower":low,"upper":high,"king_wen":KING_WEN[TRI_LIST.index(low)][TRI_LIST.index(high)]}


def viet_yi(x):
    require(x,["casts_first_is_bottom"])
    yng=[]; changed=[]; lines=[]
    for i, cast in enumerate(sequence(x["casts_first_is_bottom"],6,6),1):
        sides=[enum(v,("sấp","ngửa")) for v in sequence(cast,3,3)]
        n=sides.count("ngửa")
        yang=n>=2
        moving=n in (0,3)
        yng.append(str(int(yang)));changed.append(str(int(yang!=moving)))
        lines.append({"line":i,"vietnamese":VN_NAMES[n],"yin_yang":"阳" if yang else "阴","moving":moving})
    return {"lines":lines,"original":_hex("".join(yng)),"changed":_hex("".join(changed)),
            "moving_lines":[z["line"] for z in lines if z["moving"]]}


def kieu(x):
    if set(x)=={"reported_line_number"}:
        i=integer(x["reported_line_number"],1,3254)
        if i!=1506:raise ValueError("此见证本仅公布了这次取到的第1506行")
        return {"line_number":i,"passage":["Sao cho trong ấm, thì ngoài mới êm"],"pagination":None}
    require(x,["printed_witness","opened_page","page_verse_lines","requested_line","requested_count"],["page_side","first_verse_number"])
    string(x["printed_witness"],100)
    page=integer(x["opened_page"],1,10000)
    lines=[string(v,200) for v in sequence(x["page_verse_lines"],1,200)]
    at=integer(x["requested_line"],1,len(lines))
    count=integer(x["requested_count"],1,len(lines)-at+1)
    if "page_side" in x:enum(x["page_side"],("left","right"))
    output={"opened_page":page,"first_line_on_page":at,"passage":lines[at-1:at-1+count]}
    if "first_verse_number" in x:
        k=integer(x["first_verse_number"],1,3254)
        if k+len(lines)-1>3254:raise ValueError("超出本传本总行数")
        output["verse_numbers"]=list(range(k+at-1,k+at-1+count))
    return output


def viet_lots(x):
    require(x,["stick_number"],["paper_number"])
    num=integer(x["stick_number"],1,100)
    if "paper_number" in x and integer(x["paper_number"],1,100)!=num:raise ValueError("签号不合")
    return {"drawn_number":num,"binder_size":100,"checked_printed_fields":{
        "stem_pair":"Giáp–Giáp","grade_as_printed":"Đại Kiết","story":"Hán Cao Tổ nhập Quan"} if num==1 else None}


def lisu(x):
    require(x,["three_divisions"])
    total=27; stages=[]; accum=[0,0,0]
    for rep,group in enumerate(sequence(x["three_divisions"],3,3),1):
        groups=[integer(n,1,total-2) for n in sequence(group,3,3)]
        if sum(groups)!=total:raise ValueError("该轮总数不合已取走的竹签数")
        kept=[remainder(n,2) for n in groups]
        total-=sum(kept)
        accum=[a+b for a,b in zip(accum,kept)]
        stages.append({"round":rep,"observed_groups":dict(zip(JIUSHEN,groups)),
                       "retained":dict(zip(JIUSHEN,kept)),"handful_for_next":total})
    return {"rounds":stages,"retained_by_position":dict(zip(JIUSHEN,accum))}


def knot(x):
    require(x,["long_cord","throws"])
    long_cord=enum(x["long_cord"],tuple("ABCDEF"))
    possible={f"{letter}{end}" for letter in "ABCDEF" for end in (1,2)}
    casts=[]
    for cast in sequence(x["throws"],1,13):
        require(cast,["four_knots","left_hand","right_hand"],["twist","fall"])
        pairs=[]
        for pair in sequence(cast["four_knots"],4,4):
            a,b=[enum(v,possible) for v in sequence(pair,2,2)]
            if a[0]==b[0]:raise ValueError("接结对象必须来自两根绳")
            pairs.append([a,b])
        hands=[[enum(v,possible) for v in sequence(cast[k],2,2)] for k in ("left_hand","right_hand")]
        if {n for pair in pairs+hands for n in pair}!=possible:raise ValueError("十二个绳端不能遗漏或重用")
        if "twist" in cast:enum(cast["twist"],("left","right"))
        if "fall" in cast:enum(cast["fall"],("left","right","up","down"))
        casts.append({"joined_ends":pairs,"held_left":hands[0],"held_right":hands[1],
                      "twist":cast.get("twist"),"fall":cast.get("fall")})
    return {"long_cord":long_cord,"recorded_casts":casts,"named_knot_identification":None}


# 自查 Maass 表的复印图。XIII 行可见；未知格与亲见空白格分开。
BATAK_GLYPHS={(1,2):["two_ovals"],(1,3):[],(1,4):[],(1,6):[],(1,7):["cross"],
              (13,2):["cross"],(13,3):[],(13,4):[]}


def batak(x):
    require(x,["month","day"],["inscribed_cells"])
    mo=integer(x["month"],1,13); day=integer(x["day"],1,30)
    seen=deepcopy(BATAK_GLYPHS)
    supplied=set()
    for item in sequence(x.get("inscribed_cells",[]),0,390):
        require(item,["month","day","marks"])
        key=(integer(item["month"],1,13),integer(item["day"],1,30))
        if key in supplied:raise ValueError("同一单元重复登记")
        supplied.add(key)
        marks=[enum(s,("scorpion","cross","dot","circle","two_ovals","diagonal","other_visible")) for s in sequence(item["marks"],0,12)]
        if key in BATAK_GLYPHS and BATAK_GLYPHS[key]!=marks:raise ValueError("转录与本图固定格不符，应另登记版本")
        seen[key]=marks
    return {"month_axis":mo,"day_axis":day,"grid_dimensions":{"months":13,"days":30},
            "cell_transcribed":(mo,day) in seen,"observed_marks":seen.get((mo,day)),
            "conventional_full_moon_day":day==15}


def traces(paths):
    result=[]
    for path in sequence(paths,1,120):
        points=[]
        for pair in sequence(path,2,512):
            for v in sequence(pair,2,2):
                if type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1:
                    raise ValueError("以图左上为原点，各轴坐标须在0到1之间")
            points.append(list(pair))
        result.append(points)
    return result


def kiboku(x):
    require(x,["machi"],["trace_map"])
    positions=sequence(x["machi"],1,60)
    result=[]
    for i,v in enumerate(positions,1):
        require(v,["id","recorded_heating_directions"],["crack_paths"])
        ident=string(v["id"],40)
        terms=[enum(d,("ホ","カミ","エミ")) for d in sequence(v["recorded_heating_directions"],0,99)]
        row={"machi":ident,"observed_directions":terms,"counts":dict(Counter(terms))}
        if "crack_paths" in v: row["surface_cracks"]=traces(v["crack_paths"])
        result.append(row)
    if len({k["machi"] for k in result})!=len(result):raise ValueError("町位置须可区分")
    if "trace_map" in x:string(x["trace_map"],90)
    return {"machi":result,"attested_sequence_one_cycle":["ホ"]*3+["カミ"]*3+["エミ"]*3,
            "first_motion_origin":"ト","interpretation":None}


def futomani(x):
    require(x,["period","side","forecast_marks"],["crack_paths"])
    string(x["period"],45)
    side=enum(x["side"],("left","right","not_recorded"))
    marks={}
    for v in sequence(x["forecast_marks"],1,100):
        require(v,["crop","printed_scale"])
        crop=string(v["crop"],30)
        if crop in marks:raise ValueError("重复作物名")
        marks[crop]=integer(v["printed_scale"],1,10)
    result={"scapula":"雄鹿肩胛骨","reported_side":side,"recorded_forecast_scale_by_crop":marks}
    if "crack_paths" in x:result["cracks_on_pre_reveal_image"]=traces(x["crack_paths"])
    return result


HANDLERS=dict(zip(("jp.kiboku","jp.futomani","kr.tojeong","kr.five","vn.yi","vn.kieu","vn.lots","ti.knot","id.batak","lisu.lots","sui.shuishu"),
                  (kiboku,futomani,tojeong,five,viet_yi,kieu,viet_lots,knot,batak,lisu,shui)))


def describe(method):
    if method not in METHODS:raise ValueError("未登记此方法")
    return {"method":method,**deepcopy(SPECS[method])}


def build(method, inputs):
    meta=describe(method)
    if not isinstance(inputs,dict):raise ValueError("需要输入 JSON 对象")
    original=dict(inputs)
    ed=original.pop("edition",meta["edition"])
    if ed!=meta["edition"]:raise ValueError("不可混用其他版本")
    return {"method":method,"edition":ed,"scope":meta["mode"],"observed_before":deepcopy(original),
            "chart":HANDLERS[method](original),"local_help":meta["help"]}


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("action",choices=("list","describe","build"))
    cli.add_argument("method",nargs="?")
    cli.add_argument("--input",type=Path)
    args=cli.parse_args()
    if args.action=="list": result=METHODS
    elif args.action=="describe": result=describe(args.method)
    else:
        import sys
        obj=json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.read())
        result=build(args.method,obj)
    print(json.dumps(result,ensure_ascii=False,indent=2))
