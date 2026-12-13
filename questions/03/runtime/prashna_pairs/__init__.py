"""两份西洋卜问原案的印度问盘。仅读取同一案例的公开题面与时地。"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import math
from pathlib import Path

import bench
from method_support import indic_charts

ROOT=Path(__file__).resolve().parents[1]
HERE=Path(__file__).resolve().parent
METHOD="jyotish_prashna"
EDITION="prashna-pairs-1"
SOURCE_EDITION="supplements/western-horary"
SOURCE_GROUP="WH-01"
CASES=("AH8A50D28C","AH47DC9E12")

def read(path):
    return json.loads(path.read_bytes())

def public_origin(case):
    if case not in CASES:
        raise ValueError("未登记此印度卜问同案")
    path=ROOT/SOURCE_EDITION/"data/western_horary"/(case+".json")
    data=path.read_bytes()
    manifest=read(ROOT/SOURCE_EDITION/"manifest.json")
    row=next(x for x in manifest["cases"] if x["id"]==case)
    if bench.bytes_hash(data)!=row["sha256"]:
        raise ValueError("西洋原卷字节摘要不符")
    paper=json.loads(data)
    bench.public_only(paper)
    if paper["method"]!="western_horary" or paper["case_id"]!=case:
        raise ValueError("原卷的事件或方法不符")
    return paper, path, row["sha256"]

def inputs_from(source):
    base=source["chart"]["起盘依据"]
    if base["calendar"]!="Gregorian" or base["time_role"]!="question" or source["chart"]["时间含义"]!="问事原时刻":
        raise ValueError("原案没有注明本方法需要的问事时刻")
    local=datetime.fromisoformat(base["local_datetime"])
    if local.utcoffset()!=timedelta(hours=4) or base["site_timezone"]!="Europe/Moscow":
        raise ValueError("此批次要求使用历史莫斯科民用时及 UTC+4")
    if local.astimezone(timezone.utc)!=datetime.fromisoformat(base["utc"]):
        raise ValueError("原问当地与 UTC 标注不一致")
    # Use the published numerical offset so this rebuild does not require an OS timezone database.
    return dict(mode="computed_from_time_place",time_role="question",datetime=base["local_datetime"],
                latitude=base["latitude"],longitude=base["longitude"])

def normalized(value):
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("盘内有非有限值")
        return round(value,7) or 0.0
    if type(value) is dict:return {k:normalized(v) for k,v in value.items()}
    if type(value) is list:return [normalized(v) for v in value]
    return value

def nearby_configurations(inp):
    dt=datetime.fromisoformat(inp["datetime"])
    snapshots=[]
    for dlat in (-.18,0.,.18):
        for dlon in (-.32,0.,.32):
            for delta in (-30,0,30):
                new=dict(inp,latitude=inp["latitude"]+dlat,longitude=inp["longitude"]+dlon,
                         datetime=(dt+timedelta(seconds=delta)).isoformat())
                chart=indic_charts.build(METHOD,new)["chart"]
                lagna=chart["lagna"]
                snapshot={"d1_lagna":lagna["rashi"],"d9_lagna":lagna["navamsa_rashi"],
                          "lagna_nakshatra":lagna["nakshatra"],"lagna_pada":lagna["pada"],
                          "d9_house_signs":chart["D9_house_signs"],
                          "d9_grahas":{k:{"rashi":v["navamsa_rashi"],"house":v["navamsa_house"]} for k,v in chart["grahas"].items()}}
                snapshots.append((lagna["longitude_deg"],snapshot))
    configurations={bench.digest(s):s for _,s in snapshots}
    return {
        "design":"以原坐标为中心，纬度取中心及±0.18°，经度取中心及±0.32°，每点取原问分钟的中心及±30秒。",
        "interpretation":"27个位置和时间组合仅检验给定范围内的敏感性，不是当事人位置的置信区间。各组合不另计题数。",
        "scenario_count":len(snapshots),
        "lagna_longitude_range_deg":[min(s[0] for s in snapshots),max(s[0] for s in snapshots)],
        "d1_lagna_signs":sorted({s["d1_lagna"] for _,s in snapshots}),
        "d9_lagna_signs":sorted({s["d9_lagna"] for _,s in snapshots}),
        "distinct_configurations":sorted(configurations.values(),key=lambda x:(x["d9_lagna"],x["lagna_pada"],bench.digest(x))),
    }

def reconstruct(case):
    source, _, _ = public_origin(case)
    inputs=inputs_from(source)
    chart=indic_charts.build(METHOD,inputs)["chart"]
    chart["basis"]["source_timezone"]="Europe/Moscow"
    chart["basis"]["offset_minutes"]=240
    chart["basis"]["location_precision"]=source["chart"]["地点精度"]
    chart["basis"]["time_definition"]="采用原赛记载原问提出的莫斯科民用时。参赛者后来读到问题的时刻不用于本盘。"
    nearby=nearby_configurations(inputs)
    chart["site_time_sensitivity"]=nearby
    chart["basis"]["local_chart_precision"]=(
        "主盘给出市中心的条件值。位置和分秒组合改变九分盘上升，涉及九分盘宫位时请同时查看所列两种配置。"
        if len(nearby["d9_lagna_signs"])>1 else "主盘取市中心。所列位置和分秒组合中，本盘和九分盘上升星座相同。")
    return {"case_id":case,"method":METHOD,"form":deepcopy(source["form"]),"chart":normalized(chart)}

def reference(chart):
    return {
        "取时":"按原问提出的时间与城市重排。没有原始仪式、占者另行受理时刻或方向的观察记录。",
        "星历与宫制":"太阳、月亮、五星及平均南北交点按 Lahiri 恒星黄道排盘，D1、D9 采用整宫。各曜位置与历法五支均已列出。",
        "查盘":{"本盘上升":"chart.lagna","九曜及月宿四足":"chart.grahas","十二宫主和主星落宫":"chart.prashna.house_lords",
                 "历法五支":"chart.panchanga","九分盘位置条件":"chart.site_time_sensitivity.distinct_configurations"},
        "时地精度":chart["basis"]["local_chart_precision"],
    }

def case_material(case):
    if case not in CASES:raise ValueError("此案没有登记的印度卜问盘")
    manifest=read(HERE/"manifest.json")
    row=next((r for r in manifest["pairs"] if r["event_id"]==case),None)
    filename="data/"+case+".json"
    if row is None or row["path"]!=filename or row["method"]!=METHOD:
        raise ValueError("印度同案卷索引不符")
    raw=(HERE/filename).read_bytes()
    if bench.bytes_hash(raw)!=row["sha256"]:
        raise ValueError("印度同案卷摘要不符")
    unit=json.loads(raw)
    source, path, source_sha=public_origin(case)
    if (unit["case_id"]!=case or unit["method"]!=METHOD or unit["form"]!=source["form"] or
        bench.digest(unit["form"])!=row["form_sha256"] or source_sha!=row["source_sha256"] or
        path.relative_to(ROOT).as_posix()!=row["source_path"] or row["source_cluster"]!=SOURCE_GROUP or
        [q["id"] for q in unit["form"]["questions"]]!=row["qids"]):
        raise ValueError("同案题面、问题编号或来源绑定不符")
    ref=reference(unit["chart"])
    bench.public_only(unit);bench.public_only(ref)
    return deepcopy(unit),ref

def verify(recompute=False):
    manifest=read(HERE/"manifest.json")
    clusters=read(ROOT/"forms/supplement_clusters.json")
    groups=read(ROOT/"forms/v13_source_blocks.json")["blocks"]
    if set(CASES)!=set(groups[SOURCE_GROUP]) or any(clusters[k]!=k for k in CASES):
        raise ValueError("原案事件或赛事聚类不符")
    if [m["event_id"] for m in manifest["pairs"]]!=list(CASES) or manifest["method"]!=METHOD:
        raise ValueError("印度同案集合不符")
    counts=Counter()
    for case in CASES:
        unit,ref=case_material(case)
        counts["cases"]+=1
        counts["scored_slots"]+=len(unit["form"]["questions"])
        if recompute and unit!=reconstruct(case):
            raise ValueError("当前印度星历重排与所存盘不一致："+case)
    if any(manifest.get(k) != v for k,v in [("case_count",counts["cases"]),("scored_slots",counts["scored_slots"]),
                                             ("new_events",0),("target_method_human_reference",None)]):
        raise ValueError("派生盘计数/人答条件不符")
    return {"status":"passed",**counts,"method":METHOD,"new_events":0,"target_method_human_reference":None,
            "recomputed":recompute}

