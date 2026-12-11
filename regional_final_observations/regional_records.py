"""三个地方术法的原始观察和有出处的传统读法。Python 3.10+，离线。"""
from __future__ import annotations

import argparse
from collections import Counter
from copy import deepcopy
import json
from math import isfinite
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
CATALOG = json.loads((ROOT / "methods.json").read_text(encoding="utf-8-sig"))
METHODS = {key: value["name"] for key, value in CATALOG.items()}


def fields(obj, required, optional=()):
    if not isinstance(obj,dict) or set(required)-set(obj) or set(obj)-set(required)-set(optional):
        raise ValueError("字段与该地版本不符，原始观察不得附答案或事后资料")


def choice(value, allowed):
    if not isinstance(value,str) or value not in allowed:
        raise ValueError(f"须从已登记值中选择：{', '.join(allowed)}")
    return value


def num(value, minimum=0):
    if type(value) not in (int,float) or not isfinite(value) or value<minimum:
        raise ValueError("需要有限且非负的数值")
    return value


def nuosu(data):
    mode=choice(data.get("object"),("paired_femurs","tongue_bones"))
    if mode=="tongue_bones":
        fields(data,("object","pair_facing_diviner","short_bone_facing_away"))
        pair=choice(data["pair_facing_diviner"],("even","reader_left","reader_right","twisted","unrecorded"))
        centre=choice(data["short_bone_facing_away"],("toward_reader","away_from_reader","unrecorded"))
        return {"local_name":"vahxa hxep","first_view":"鸡头朝向观察者，观察两根长舌骨",
                "second_view":"把鸡头转离观察者，观察中间短舌骨",
                "pair_reading":{"even":"有利","reader_left":"有利","reader_right":"不利","twisted":"不利","unrecorded":None}[pair],
                "short_bone_reading":{"toward_reader":"事来较快","away_from_reader":"延迟或不至","unrecorded":None}[centre]}
    if "observed_comparison" in data:
        fields(data,("object","observed_comparison"))
        relation=choice(data["observed_comparison"],("left_closer","right_closer","equal","unclear"))
        geometry=None
    else:
        fields(data,("object","left_gap_mm","right_gap_mm","uncertainty_per_gap_mm"))
        left=num(data["left_gap_mm"]); right=num(data["right_gap_mm"]); margin=num(data["uncertainty_per_gap_mm"])
        low_left,high_left=max(0,left-margin),left+margin
        low_right,high_right=max(0,right-margin),right+margin
        if high_left<low_right:relation="left_closer"
        elif high_right<low_left:relation="right_closer"
        elif left==right and margin==0:relation="equal"
        else:relation="unclear"
        geometry={"left_interval_mm":[low_left,high_left],"right_interval_mm":[low_right,high_right],
                  "basis":"每骨实测两点距离及给定误差，不设传统阈值"}
    return {"local_name":"vabbur hxep","frame":"从占者看，两骨并读；每骨观察两处暗点",
            "reader_left_role":"内方","reader_right_role":"外方","comparison":relation,"measurement":geometry,
            "traditional_relation":{"left_closer":"利聚内方","right_closer":"利趋外方","equal":"内外均衡","unclear":None}[relation]}


def ganluo(data):
    fields(data,("flank_length_relation","middle_shape"))
    length=choice(data["flank_length_relation"],("left_shorter","right_shorter","equal","unrecorded"))
    center=choice(data["middle_shape"],("smooth_extending","outward","curled","unrecorded"))
    # 现场报道只为“左短右长”明示此次判断，绝不把反向补成同一人的另一条断语。
    return {"object":"下颌相连三根软骨","left_role":"主人","right_role":"客人",
            "witnessed_flank_reading":"主弱于客" if length=="left_shorter" else None,
            "middle_reading":{"smooth_extending":"吉","outward":"不吉","curled":"不吉","unrecorded":None}[center]}


GOMES_BIRDS=("nendak","katupong","beragai","kutok","embuas","papau","bejampong")
BALEH_BIRDS=("ketupong","embuas","beragai","papau","bejampong","pangkas","nendak")


def gomes(data):
    fields(data,("context","species","observation","side"),("reported_frequency",))
    ctx=choice(data["context"],("first_encounter_of_annual_rice_search","collecting_annual_rice_calls","on_way_to_padi_work"))
    bird=choice(data["species"],GOMES_BIRDS+("other_omen_creature","unidentified"))
    sensed=choice(data["observation"],("heard","seen","both"))
    side=choice(data["side"],("left","right","unrecorded"))
    freq=choice(data.get("reported_frequency","unrecorded"),("occasional","frequent","unrecorded"))
    if "reported_frequency" in data and (bird!="beragai" or ctx!="on_way_to_padi_work"):
        raise ValueError("本版仅对耕作途中听到的 beragai 使用频次")
    rule=None; days=None; expected=None
    if ctx=="first_encounter_of_annual_rice_search":
        if bird in GOMES_BIRDS or bird=="other_omen_creature":
            if bird!="nendak":rule="另日再候首兆"
            elif sensed in ("heard","both"):
                if side=="left":rule="首兆合式"
                elif side=="right":rule="右侧不合首兆"
        expected="nendak 的声音在左"
    elif ctx=="collecting_annual_rice_calls":
        if bird in GOMES_BIRDS and sensed in ("heard","both"):
            expected="left" if bird in ("nendak","katupong","beragai") else "right"
            if side!="unrecorded":rule="方向合式" if side==expected else "方向不合式"
        # 这里只检查观察者方位。来源没有完整列出七鸟的固定次序。
    elif sensed in ("heard","both"):
        if bird=="nendak" and side!="unrecorded":rule="当作吉声"
        elif bird=="papau":rule="返回"
        elif bird=="beragai" and freq=="frequent":rule="停工一日";days=1
        elif bird=="beragai" and freq=="occasional":rule="不据此停工"
        elif bird=="embuas" and side=="right":rule="停工五日";days=5
        elif bird=="katupong":rule="同章两处叙述有别，不下单一判断"
    return {"species_as_in_edition":bird,"occasion":ctx,"observer_side":side,"required_for_this_step":expected,
            "traditional_rule":rule,"rest_days_in_text":days}


def baleh(data):
    form=choice(data.get("observation"),("flight","call"))
    if form=="flight":
        fields(data,("observation","species","path"))
        direction=choice(data["path"],("reader_right_to_left","reader_left_to_right","with_travel","against_travel","unrecorded"))
        sign={"reader_right_to_left":"mimpin","reader_left_to_right":"raup"}.get(direction)
        travel={"with_travel":"顺行，按本地读法为吉","against_travel":"逆行，按本地读法不吉"}.get(direction)
        rule={"form":sign,"relative_weight":{"mimpin":"较强","raup":"相对较弱"}.get(sign),"travel_reading":travel}
    else:
        fields(data,("observation","species","side"))
        side=choice(data["side"],("left","right","unrecorded"))
        rule={"form":{"left":"kiba","right":"kanan"}.get(side)}
    bird=choice(data["species"],BALEH_BIRDS)
    return {"local_bird_name":bird,"observed_as":form,**rule}


def bone_holes(value):
    if value is None:return None
    if not isinstance(value, list) or len(value)>64:raise ValueError("骨孔须为逐孔原录或 null（未观察）")
    return [choice(h,("head","foot","middle","position_unrecorded")) for h in value]


def karen(data):
    fields(data,("frame","left_holes","right_holes"))
    frame=choice(data["frame"],("animal","diviner"))
    left=bone_holes(data["left_holes"]); right=bone_holes(data["right_holes"])
    jungle,house=(left,right) if frame=="animal" else (right,left)
    # 原报告中动物左腿在占者右方。骨的上端在倒持时称“足”，下端称“头”。
    nj=None if jungle is None else len(jungle)
    nh=None if house is None else len(house)
    readings=[]
    if (nj,nh)==(3,1):readings.append((1,"不利"))
    if (nj,nh)==(1,3):readings.append((2,"有利"))
    if jungle==["head"] and house is not None and Counter(house)==Counter(("head","foot")):readings.append((3,"有利"))
    if jungle==["head"] and house==["head"]:readings.append((4,"尚可"))
    if jungle==["foot"] and house==["foot"]:readings.append((5,"略逊于尚可"))
    if jungle==["middle"]:readings.append((6,"甚为不利"))
    conflicting=len({value for _,value in readings})>1
    return {"jungle":{"term":"mi","animal_side":"left","diviner_side":"right","holes":jungle,"count":nj},
            "house":{"term":"hsa","animal_side":"right","diviner_side":"left","holes":house,"count":nh},
            "inverted_bone_ends":{"upper_foot":"hkaw","lower_head":"hko"},
            "matched_printed_patterns":[{"number":i,"traditional_class":v} for i,v in readings],
            "unresolved_multiple_readings":conflicting,
            "traditional_class":None if conflicting or not readings else readings[0][1]}


ADAPTERS={"nuosu_ninglang_swancutt":nuosu,"nuosu_ganluo_mandible_fieldnote":ganluo,
          "iban_gomes_rice":gomes,"iban_baleh_freeman":baleh,"sgaw_tharrawaddy_marshall":karen}


def describe(method):
    if method not in CATALOG:raise ValueError("未登记此目录ID")
    return {"method":method,**deepcopy(CATALOG[method])}


def build(method, inputs):
    meta=describe(method)
    if not isinstance(inputs,dict):raise ValueError("需要 JSON 对象")
    data=dict(inputs); available=list(meta["editions"])
    edition=choice(data.pop("edition",available[0] if len(available)==1 else None),available)
    return {"method":method,"edition":edition,"observed_before":deepcopy(data),
            "chart":ADAPTERS[edition](data),"local_help":meta["editions"][edition]["help"]}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("list","describe","build"))
    parser.add_argument("method",nargs="?")
    parser.add_argument("--input",type=Path)
    args=parser.parse_args()
    if args.action=="list":target=METHODS
    elif args.action=="describe":target=describe(args.method)
    else:target=build(args.method,json.loads(args.input.read_text(encoding="utf-8-sig") if args.input else sys.stdin.read()))
    print(json.dumps(target,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
