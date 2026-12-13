"""在已公开的西洋卜问时地上，按原案的完整题面生成印度天文问盘。"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from itertools import product
from pathlib import Path
import bench
from method_support import indic_charts
from prashna_pairs import normalized

METHOD = "jyotish_prashna"
HERE = Path(__file__).resolve().parent
LAYERS = {
    "forum_prospective":"supplements/western-horary-astroland-prospective",
    "forum_retrospective":"supplements/western-horary-astroland-retrospective",
    "diagnostic_archive":"archives/western-horary-retrospective",
}
CHART_NOTE = "按原问发生时地计算。赛后发帖时间、后人读帖时间、现场仪式及另一占者何时受理均未用作起盘输入。"
def read(path):return json.loads(path.read_bytes())

def steps(base):
    city="市中心" in base["坐标依据"]
    dt=datetime.fromisoformat(base["当地问事时间"])
    return (.18 if city else 1/120, .32 if city else 1/120, .5 if dt.second else 30)

def solve(source):
    b=source["chart"]["起盘依据"]; g=source["chart"]["取盘"]
    if b["time_role"]!="question" or b["calendar"]!="Gregorian" or g["当地问事时间"]!=b["local_datetime"]:
        raise ValueError("原问时地或历法不符")
    tt=datetime.fromisoformat(b["local_datetime"])
    if tt.utcoffset() is None or tt.astimezone(timezone.utc)!=datetime.fromisoformat(b["utc"]):
        raise ValueError("原问当地时刻与UTC不符")
    inp={"mode":"computed_from_time_place","datetime":tt.isoformat(),"time_role":"question",
         "latitude":b["latitude"],"longitude":b["longitude"]}
    calc=lambda data:indic_charts.build(METHOD,data)["chart"]
    center=calc(inp)
    latstep,lonstep,tstep=steps(g)
    results={}; signed_offsets=[]
    for ilat,ilon,it in product((-1,0,1),repeat=3):
        c=center if (ilat,ilon,it)==(0,0,0) else calc(dict(inp,latitude=b["latitude"]+ilat*latstep,
             longitude=b["longitude"]+ilon*lonstep,datetime=(tt+timedelta(seconds=it*tstep)).isoformat()))
        a=c["lagna"]
        config={"d1_lagna":a["rashi"],"d9_lagna":a["navamsa_rashi"],
                "lagna_nakshatra":a["nakshatra"],"lagna_pada":a["pada"],
                "D1_house_signs":c["D1_house_signs"],"D9_house_signs":c["D9_house_signs"],
                "house_lords":c["prashna"]["house_lords"],
                "graha_placements":{n:{x:v[x] for x in ("rashi","house","nakshatra","pada","navamsa_rashi","navamsa_house")} for n,v in c["grahas"].items()},
                "panchanga":{x:c["panchanga"][x] for x in ("tithi","nakshatra","vara","yoga","karana")}}
        token=bench.digest(config)
        if token not in results:results[token]=dict(configuration=config,grid_points=[])
        results[token]["grid_points"].append([ilat,ilon,it])
        signed_offsets.append((a["longitude_deg"]-center["lagna"]["longitude_deg"]+180)%360-180)
    result=list(results.values()); result.sort(key=lambda x:bench.digest(x["configuration"]))
    center["basis"].update(source_timezone=b["site_timezone"],source_location=g["地名"],location_precision=g["坐标依据"],
                           time_definition=CHART_NOTE)
    center["site_time_sensitivity"]={"grid_order":["latitude","longitude","time"],"grid_multipliers":[-1,0,1],
      "latitude_step_deg":latstep,"longitude_step_deg":lonstep,"time_step_seconds":tstep,
      "scenario_count":27,"interpretation":"灵敏度格点。市中心取值用统一近邻范围，原载经纬度另用半角分比较；范围不是当事人实际位置误差。钟点未载秒取前后30秒，已载非零秒取前后0.5秒。",
      "signed_delta_from_central_lagna_deg":[min(signed_offsets),max(signed_offsets)],
      "d1_lagna_signs":sorted({x["configuration"]["d1_lagna"] for x in result}),
      "d9_lagna_signs":sorted({x["configuration"]["d9_lagna"] for x in result}),
      "configurations":result}
    return {"case_id":source["case_id"],"method":METHOD,"form":deepcopy(source["form"]),"chart":normalized(center)}

def case_material(case,root=None,bundle=None):
    bundle=Path(bundle) if bundle else HERE
    root=Path(root) if root else bundle.parent
    manifest=read(bundle/"manifest.json")
    rows=[r for r in manifest["pairs"] if r["event_id"]==case]
    if len(rows)!=1:raise ValueError("未登记的印度同案")
    r=rows[0];loc=r["layer"]
    expected_path=f"data/{case}.json"
    expected_source=f"{LAYERS[loc]}/data/western_horary/{case}.json"
    if r["path"]!=expected_path or r["source_path"]!=expected_source or r["event_cluster"]!=case or r["method"]!=METHOD:
        raise ValueError("印度同案索引不符")
    origin=(root/expected_source).read_bytes(); data=(bundle/expected_path).read_bytes()
    source=json.loads(origin); packet=json.loads(data)
    if (bench.bytes_hash(origin)!=r["source_sha256"] or bench.bytes_hash(data)!=r["sha256"] or
        source["case_id"]!=case or source["method"]!="western_horary" or packet["case_id"]!=case or packet["method"]!=METHOD or
        packet["form"]!=source["form"] or bench.digest(packet["form"])!=r["form_sha256"] or
        [q["id"] for q in packet["form"]["questions"]]!=r["qids"]):
        raise ValueError("同案事实题或题盘摘要不符")
    bench.public_only(packet)
    return packet,{"取时":CHART_NOTE,"星历":"Lahiri 恒星黄道、平均交点、D1/D9整宫。","可查字段":{
       "上升":"chart.lagna","九曜及月宿":"chart.grahas","宫主":"chart.prashna.house_lords","历法五支":"chart.panchanga",
       "时地换盘的逐曜宫位":"chart.site_time_sensitivity.configurations"}}
