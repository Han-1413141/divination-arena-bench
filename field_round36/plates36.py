"""Recorded-number KP charts, a same-clock comparison, and fixed-horizon timing tables."""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))

from field_round17.exam import trial
from method_support import kp_numbered as kp

require=trial.require
VIEWS=("native","draw_only","question_only","clock_kp")
BODIES=dict(Sun="太阳",Moon="月亮",Mars="火星",Mercury="水星",Jupiter="木星",Venus="金星",
            Saturn="土星",Rahu="北交点",Ketu="南交点")
SIGNS=dict(Mesha="白羊",Vrishabha="金牛",Mithuna="双子",Karka="巨蟹",Simha="狮子",Kanya="室女",
           Tula="天秤",Vrishchika="天蝎",Dhanu="人马",Makara="摩羯",Kumbha="宝瓶",Meena="双鱼")
LORDS=kp.indic.DASHA
DURATIONS=kp.indic.YEARS


def all_periods(moon_deg,time,calendar_years=2):
    """Vimshottari from the chart's lunar longitude, with a Julian year as calendar convention."""
    require(0<=moon_deg<360 and 1<=calendar_years<=10,"Invalid lunar coordinate or horizon")
    sector=moon_deg*27/360
    start_index=int(sector)%9
    moon_fraction=sector-int(sector)
    epoch=datetime.fromisoformat(time)
    first=epoch-timedelta(days=moon_fraction*DURATIONS[start_index]*365.25)
    finish=epoch+timedelta(days=365.25*calendar_years)
    spans=[]
    def split(a,b,index):
        cur=a
        for j in range(9):
            p=(j+index)%9
            end=b if j==8 else cur+(b-a)*(DURATIONS[p]/120)
            yield cur,end,p
            cur=end
    major=first
    i=start_index
    while major<finish:
        end=major+timedelta(days=365.25*DURATIONS[i])
        for b0,b1,sub in split(major,end,i):
            if b1<=epoch or b0>=finish:
                continue
            for a0,a1,subsub in split(b0,b1,sub):
                if a1<=epoch or a0>=finish:
                    continue
                spans.append([max(a0,epoch).isoformat(timespec="minutes"),min(a1,finish).isoformat(timespec="minutes"),
                              BODIES[LORDS[i]],BODIES[LORDS[sub]],BODIES[LORDS[subsub]]])
        i=(i+1)%9
        major=end
    require(spans and all(a[1]==b[0] for a,b in zip(spans,spans[1:])),"Non-contiguous period table")
    return {"约定":"以制盘时刻月亮所处星宿的剩余比例起算，每年 365.25 日。边界取当地时间，左闭右开。"
                  "这是本卷统一的月宿分期表，表末不限制回答日期。",
            "字段":["起点","终点","大期","分期","次分期"],"区间":spans}


def compact(point):
    return {key:point[key] for key in ("longitude_deg","rashi","nakshatra","sign_lord",
                                      "star_lord","sub_lord","sub_sub_lord")}


def renumber(source_house,base):
    return (source_house-base)%12+1


@lru_cache(maxsize=48)
def derive(encoded):
    values=json.loads(encoded)
    start=values["original_first"]
    raw=values["reconstruction"]
    packet=kp.build(raw)
    coords={k:raw[k] for k in ("datetime","latitude","longitude")}
    sky,_,_,_=kp.world.ephemeris(dict(**coords,house_system="whole_sign",time_role="question"))
    speed={k:round(v["speed"],5) for k,v in sky.items() if k in BODIES}
    # The source fixes mean nodes. Their longitudes are opposite, both decreasing.
    speed.update(Rahu=-0.05295,Ketu=-0.05295)
    require(set(speed)==set(BODIES) and 1<=start<=12 and raw["node_type"]=="mean","Input role differs")
    natural=packet["ruling_planet_inputs"]["actual_ascendant"]["longitude_deg"]
    offset=raw["ayanamsa_arcsec"]/3600
    _,utc,lat,_=kp.indic.local_time_and_place(raw)
    rotation=kp.astro.Rotation_EQD_ECT(kp.indic.astro_time(utc)).rot
    epsilon=kp.math.degrees(kp.math.atan2(rotation[2][1],rotation[1][1]))
    tropical,_=kp.placidus_from_ascendant((natural+offset)%360,lat,epsilon)
    clock=[(z-offset)%360 for z in tropical]
    require(abs((clock[0]-natural+180)%360-180)<1e-6,"Natural ascendant lost")
    numbered=[r["longitude_deg"] for r in packet["cusps"]]
    grahas=packet["grahas"]
    periods=all_periods(grahas["Moon"]["longitude_deg"],raw["datetime"])
    result={}
    for label,cusps in (("native",numbered),("clock_kp",clock)):
        if label=="native":
            head=packet["cusps"]
        else:
            head=[dict(kp.point(z*3600),house=i) for i,z in enumerate(cusps,1)]
        turned=sorted(head,key=lambda r:renumber(r["house"],start))
        angles=[x["longitude_deg"] for x in turned]
        points={}
        for name,body in grahas.items():
            original=(body["house"] if label=="native" else kp.world.house_for(body["longitude_deg"],cusps))
            points[name]=dict(compact(body),原宫=original,转宫后=renumber(original,start),
                              运动="逆行" if speed[name]<0 else "顺行" if speed[name]>0 else "留")
        disk={"制盘时刻":raw["datetime"],"宫制":"Placidus","岁差角秒":raw["ayanamsa_arcsec"],
              "交点":"平均交点","原盘第几宫作第一宫":start,"转宫后十二宫尖恒星黄经":angles,
              "九曜黄经及所在宫":{k:[v["longitude_deg"],v["转宫后"]] for k,v in points.items()}}
        if label=="native":
            disk.update(起盘="原载报数",报数=raw["horary_number"])
        else:
            disk.update(起盘="同一制盘时地的自然上升点，不使用报数")
        signs=kp.house_significators([dict(x,house=renumber(x["house"],start)) for x in turned],
                                    {k:dict(grahas[k],house=v["转宫后"]) for k,v in points.items()})
        by_body={planet:{} for planet in points}
        for house,fields in signs.items():
            for label_key,objects in fields.items():
                for obj in objects:
                    by_body[obj].setdefault(label_key[0],[]).append(int(house))
        turned_cusps=[dict(compact(x),原宫=x["house"],转宫后=renumber(x["house"],start)) for x in turned]
        require(all(1<=v["转宫后"]<=12 for v in points.values()),"Missing house")
        require(all(kp.world.house_for(v["longitude_deg"],angles)==v["转宫后"] for v in points.values()),
                "Turned house and sky disagree")
        guide={"九曜":BODIES,"星座":SIGNS,"字段说明":"longitude_deg 为恒星黄经。rashi 为星座，nakshatra 为月宿。"
              "sign_lord、star_lord、sub_lord、sub_sub_lord 依次为星座主、宿主、子主和次子主。",
              "逐宫宫尖与星主":turned_cusps,"逐曜资料":points,
              "分级说明":"A 落在本宫驻星所主宿内的星。B 本宫驻星。C 落在宫主星所主宿内的星。D 本宫宫头的星座主。",
              "按宫查征象星":signs,"按星查征象宫":by_body,
              "两交点":{n:dict(转宫后=points[n]["转宫后"],星座主=points[n]["sign_lord"],宿主=points[n]["star_lord"],
                         对点="Rahu" if n=="Ketu" else "Ketu") for n in ("Rahu","Ketu")},
              "主宰星资料":packet["ruling_planet_inputs"],"月宿分期":periods}
        if label=="native":
            guide["报数区间"]=packet["seed"]
        result[label]=dict(chart=disk,reference=guide)
    result["draw_only"]=dict(chart=result["native"]["chart"],reference={})
    result["question_only"]=dict(chart={"制盘时刻":raw["datetime"]},reference={})
    return result


def views(row):
    return derive(trial.canon(row["chart"]))


def check_reconstruction(row):
    path=HERE/("timing" if "options" not in row else "")/"source_index.json"
    i=row["case_id"]
    meta=trial.read(path)[i]
    obs=meta["original_observations"]
    prm=row["chart"]["reconstruction"]
    start=obs["printed_first_house_from"]
    require(prm==meta["reconstruction"] and row["chart"]["original_first"]==start,"Wrong source data")
    for name,field in (("latitude","latitude_N_ddmm"),("longitude","longitude_E_dddmm")):
        d,m=divmod(obs[field],100)
        require(m<60 and abs(prm[name]-d-m/60)<1e-8,"Coordinate transcription differs")
    def arc(raw):
        h,ss=divmod(raw,100)
        dd,mm=divmod(h,100)
        require(0<=dd<360 and 0<=mm<60 and 0<=ss<60,"Invalid DMS observation")
        return dd*3600+mm*60+ss
    require(arc(obs["ayanamsa_ddmmss"])==prm["ayanamsa_arcsec"],"Ayanamsa changed")
    data=views(row)
    native=data["native"]
    ref=native["reference"]
    angle=native["chart"]["转宫后十二宫尖恒星黄经"][0]
    delta=round(((angle-arc(obs["ascendant_dddmmss"])/3600+180)%360-180)*3600,3)
    require(abs(delta-obs["reconstructed_minus_printed_arcsec"])<=0.002,"Published discrepancy changed")
    require(len(ref["逐宫宫尖与星主"])==12 and len(ref["逐曜资料"])==9,"Incomplete chart")
    require(data["draw_only"]["chart"]==native["chart"] and
            data["clock_kp"]["chart"]!=native["chart"],"Chart condition failed")
    req_keywords=set(data["question_only"]["chart"])
    require(req_keywords=={"制盘时刻"} and not data["question_only"]["reference"],"Leaking controls")
    return {"printed_first_house_from":start,"difference_arcsec":delta,
            "recorded_number":prm["horary_number"],"printed_degree_code":obs["ascendant_dddmmss"]}


def all_cases():
    cases, checks={},{}
    for row in trial.read(HERE/"cases.json"):
        i=row["case_id"]
        require(i not in cases and row["method"]=="kp_prashna","Different method or duplicate")
        cases[i]=views(row)
        checks[i]={"views":list(VIEWS),"chart_sha256":trial.digest(row["chart"])}
    return cases,checks


def paper(row,view):
    require(view in VIEWS,"Unknown condition")
    return dict(case_id=row["case_id"],question=row["question"],method=row["method"],**views(row)[view])


def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",required=True)
    parser.add_argument("--view",choices=("native","clock_kp"),default="native")
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--house",type=int,choices=range(1,13))
    group.add_argument("--body",choices=tuple(BODIES))
    group.add_argument("--periods",action="store_true")
    args=parser.parse_args()
    records=trial.read(HERE/"cases.json")+trial.read(HERE/"timing/cases.json")
    row,=(r for r in records if r["case_id"]==args.case)
    material=views(row)[args.view]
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
