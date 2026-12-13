"""Read the documented number, reconstruct a KP chart and expose only facts known at the question."""
import argparse
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import json
import math
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial
from field_round36 import plates36 as base
from method_support import kp_numbered as kp

require=trial.require
VIEWS=("native","recorded_only","question_time","clock_kp")
METHODS=("kp_prashna",)
ENGINE=["method_support/indic_charts.py","method_support/indic_next.py","method_support/kp_numbered.py","method_support/world_charts.py","method_support/world_vendor/astronomy_engine.py","study_resources/outcome_groups.py","field_round36/plates36.py"]
CHOICE_BINDINGS=("plates.py","crosswalk.json","new/source_index.json","reconstruction.json","city_points.json",*("../"+f for f in ENGINE))
TIMING_BINDINGS=tuple("../"+k for k in CHOICE_BINDINGS)
CITIES=trial.read(HERE/"city_points.json")


def mean_offset(clock):
    """Linear interpolation of the tabulated mean KP No. 5 offset, rounded to the nearest arcsec."""
    epoch=datetime.fromisoformat(clock).astimezone(timezone.utc)
    table=[(datetime(y,1,1,tzinfo=timezone.utc),s) for y,s in
           ((2000,85536.80),(2025,86794.17),(2026,86844.43))]
    for (a,x),(b,y) in zip(table,table[1:]):
        if a<=epoch<=b:
            return round(x+(y-x)*((epoch-a)/(b-a)))
    raise ValueError("Interpolation outside supported years")


def restore(basis, stated_latitude=None):
    """Do not invent a location or a number. Missing components are labeled by provenance."""
    require(type(basis["horary_number"]) is int and 1<=basis["horary_number"]<=249,"Number missing")
    latitude,longitude=basis["latitude"],basis["longitude"]
    if latitude is None and stated_latitude is not None:
        latitude=stated_latitude
    assumed=[]
    if latitude is None or longitude is None:
        key=basis["place"].split(",")[0]
        geo=CITIES[key]
        if latitude is None:
            latitude=geo["lat"]
            assumed.append("latitude")
        if longitude is None:
            longitude=geo["lon"]
            assumed.append("longitude")
    angle=basis["ayanamsa_arcsec"]
    if angle is None:
        angle=mean_offset(basis["datetime"])
        assumed.append("ayanamsa_arcsec")
    data=dict(datetime=basis["datetime"],horary_number=basis["horary_number"],
              latitude=latitude,longitude=longitude,ayanamsa_arcsec=round(angle),node_type="mean",
              ayanamsa="Krishnamurti_original" if "ayanamsa_arcsec" in assumed else "Krishnamurti_as_printed")
    return data,assumed


def numeric_table(chart):
    """Retain printed longitudes. With no site there is no clock chart or local sunrise."""
    record=chart["table_deg"]
    angles=record["cusps"]
    require(len(angles)==12 and set(record["grahas"])==set(base.BODIES),"Incomplete table")
    require(all(0<=v<360 for v in angles+list(record["grahas"].values())),"Bad angular range")
    require(all(abs((angles[i+6]-angles[i])%360-180)<1/3600 for i in range(6)),"Opposite cusps inconsistent")
    ms=record["grahas"]
    require(abs((ms["Rahu"]-ms["Ketu"])%360-180)<1/3600,"Node opposition differs")
    raw=chart["basis"]
    seed=kp.indic_next.kp(dict(mode="recorded_horary_number",time_role="numbered_question",
                               horary_number=raw["horary_number"]))
    require(abs(angles[0]*3600-seed["ascendant_arcsec"])<1,"Printed ascendant differs from number")
    cusps=[dict(kp.point(round(v*3600)),house=n) for n,v in enumerate(angles,1)]
    points={k:dict(kp.point(round(v*3600)),house=kp.world.house_for(v,angles)) for k,v in ms.items()}
    signs=kp.house_significators(cusps,points)
    reverse={k:{} for k in ms}
    for house,fields in signs.items():
        for label,planets in fields.items():
            for name in planets:
                reverse[name].setdefault(label[0],[]).append(int(house))
    guide={"九曜":base.BODIES,"星座":base.SIGNS,
           "字段说明":"longitude_deg 为恒星黄经，rashi 为星座，nakshatra 为月宿。sign_lord、star_lord、sub_lord、sub_sub_lord 依次是星座主、宿主、子主和次子主。",
           "报数区间":seed,
           "逐宫宫尖与星主":[dict(base.compact(x),原宫=x["house"],转宫后=x["house"]) for x in cusps],
           "逐曜资料":{name:dict(base.compact(x),原宫=x["house"],转宫后=x["house"]) for name,x in points.items()},
           "按宫查征象星":signs,"按星查征象宫":reverse,
           "分级说明":"A 位于本宫驻星所主宿。B 本宫驻星。C 位于本宫宫主星所主宿。D 本宫宫主星。",
           "月宿分期":base.all_periods(ms["Moon"],raw["datetime"])}
    disk={"制盘时刻":raw["datetime"],"报数":raw["horary_number"],"起盘":"按原表读取，地点未载，不推定自然上升点与当地日出。",
          "原盘第几宫作第一宫":1,"转宫后十二宫尖恒星黄经":angles,
          "九曜黄经及所在宫":{k:[ms[k],p["house"]] for k,p in points.items()}}
    return {"native":dict(chart=disk,reference=guide),"recorded_only":dict(chart=disk,reference={}),
            "question_time":dict(chart={"制盘时刻":raw["datetime"]},reference={})}


def views(row):
    chart=row["chart"]
    if "table_deg" in chart:
        return numeric_table(chart)
    raw=chart["reconstruction"]
    expected,estimated=restore(chart["basis"],chart.get("stated_latitude"))
    require(expected==raw and estimated==chart["estimated"],"Observation or reconstruction changed")
    material=base.derive(trial.canon(dict(original_first=chart["original_first"],reconstruction=raw)))
    tags=[]
    if "latitude" in estimated or "longitude" in estimated:
        tags.append("城市代表点补足未给坐标")
    if "ayanamsa_arcsec" in estimated:
        tags.append("岁差按统一参考表插值")
    views={}
    for view,old in (("native","native"),("recorded_only","draw_only"),
                     ("question_time","question_only"),("clock_kp","clock_kp")):
        details=material[old]
        disk=dict(details["chart"])
        if view!="question_time":
            disk["地点经纬度"]=[raw["longitude"],raw["latitude"]]
            if tags:
                disk["近似参数"]=tags
        views[view]=dict(chart=disk,reference=details["reference"])
    return views


def paper(row,view):
    require(view in VIEWS,"Invalid input condition")
    return dict(case_id=row["case_id"],question=row["question"],method=row["method"],**views(row)[view])


def read(path):
    return trial.read(HERE/path)


def all_cases():
    records=read("cases.json")
    return {r["case_id"]:views(r) for r in records},{"method":"kp_prashna","clock_unavailable":["F43P016"]}


def observed(row,observations):
    m=observations[row["case_id"]]
    v=views(row)
    src=row["chart"]
    a=v["native"]
    ref=a["reference"]
    angles=a["chart"]["转宫后十二宫尖恒星黄经"]
    require(len(angles)==12 and len(ref["逐曜资料"])==9,"Incomplete plate")
    require(len(ref["逐宫宫尖与星主"])==len(ref["按宫查征象星"])==12,"Missing significator")
    require(len(ref["月宿分期"]["区间"])>0,"Period table missing")
    require(a["chart"]==v["recorded_only"]["chart"] and not v["recorded_only"]["reference"],"Different disk")
    require(set(v["question_time"]["chart"])=={"制盘时刻"} and not v["question_time"]["reference"],"Control leak")
    if "clock_kp" in v:
        alt=v["clock_kp"]
        require("报数" not in alt["chart"] and "报数区间" not in alt["reference"],"Number in paired condition")
    else:
        require("table_deg" in src and not src["basis"]["place"],"Missing clock condition")
    printed=m["ascendant_deg"]
    delta=round(((angles[0]-printed+180)%360-180)*3600,3) if printed is not None else None
    return {"printed_first_house_from":src["original_first"],"ascendant_deg":printed,
            "computed_degrees":angles[0],"difference_arcsec":delta,"estimated":src.get("estimated",[]),
            "table_only":"table_deg" in src}


def check_catalog(panel,plan):
    binary=read("cases.json")
    time=read("timing/cases.json")
    rows=binary+time
    obs=read("reconstruction.json")
    require(len({r["case_id"] for r in rows})==len(obs)==63,"Repeated event")
    sources={**panel.sources,**read("timing/source_index.json")}
    require(len({m["event_id"] for m in sources.values()})==63,"Overlapping edition")
    legacy=read("crosswalk.json")
    require(legacy=={"F46P003":"P09E9C2"}=={i:s["event_id"] for i,s in sources.items() if i!=s["event_id"]},
            "Cross-edition event mapping drift")
    require(read("new/source_index.json")=={i:s for i,s in sources.items() if i not in legacy},
            "New event register must omit repeated events")
    require(len({(r["chart"]["basis"]["datetime"],r["chart"]["basis"]["horary_number"])
                 for r in rows})==63,"Repeated casting identifier")
    require(Counter(r["format"] for r in time)=={"month":25,"date":1,"HH:MM":1},"Format count")
    require(Counter(s["band"] for s in sources.values())==
            {"rebuild":34,"table":1,"number_city_time":28},"Evidence tiers differ")
    for r in rows:
        i=r["case_id"]
        require(r["chart"]["basis"]==sources[i]["original_observations"],"Copied table mismatch")
        require(observed(r,obs)==obs[i],"Angle check differs")
    require(all(abs(s["difference_arcsec"])<=41 for s in obs.values() if s["difference_arcsec"] is not None),
            "Unexpected ascendant discrepancy")
    require(sum(bool(s["estimated"]) for s in obs.values())==28,"Assumed data")
    require(sum(s["table_only"] for s in obs.values())==1,"Printed table missing")
    require(sum(s["ascendant_deg"] is not None for s in obs.values())==25,"Observation count differs")


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",required=True)
    parser.add_argument("--view",choices=("native","clock_kp"),default="native")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--house",type=int,choices=range(1,13))
    group.add_argument("--body",choices=tuple(base.BODIES))
    group.add_argument("--periods",action="store_true")
    args=parser.parse_args()
    records=trial.read(HERE/"cases.json")+trial.read(HERE/"timing/cases.json")
    row,=(r for r in records if r["case_id"]==args.case)
    variants=views(row)
    require(args.view in variants,"Cannot supply a clock chart without a site")
    material=variants[args.view]
    guide=material["reference"]
    if args.house:
        value={"宫尖":guide["逐宫宫尖与星主"][args.house-1],"征象星":guide["按宫查征象星"][str(args.house)]}
    elif args.body:
        value={"星体":guide["逐曜资料"][args.body],"征象宫":guide["按星查征象宫"][args.body]}
    elif args.periods:
        value=guide["月宿分期"]
    else:
        value=material
    print(json.dumps(value,ensure_ascii=False,indent=2))

if __name__=="__main__":
    cli()
