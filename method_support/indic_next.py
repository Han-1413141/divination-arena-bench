"""Tājika年盘、Jaimini七征象星与KP星宿子主。仅在赛前材料上离线运行。"""
from __future__ import annotations

import argparse
from bisect import bisect_right
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import json
from pathlib import Path

from . import indic_charts as indic
from .world_charts import fields, number, signed
from .world_vendor import astronomy_engine as astro

EDITION = "indic-next-1"
METHODS = {"tajika_annual":"Tājika 年盘", "jaimini_chara_karaka7":"Jaimini 七征象星",
           "kp_star_sub":"KP 星宿与子主"}
ENTRY = {"tajika_annual":"in.tajika", "jaimini_chara_karaka7":"in.jaimini", "kp_star_sub":"in.kp"}
YEAR_SCHEMES = {"exact_lahiri_solar_return", "published_return_instant"}
PLANETS = ("Sun","Moon","Mars","Mercury","Jupiter","Venus","Saturn")
KARAKAS = ("Atmakaraka","Amatyakaraka","Bhratrikaraka","Matrikaraka","Putrakaraka","Gnatikaraka","Darakaraka")
AYAN = {"Lahiri","Krishnamurti_original","Krishnamurti_new","Krishnamurti_as_printed","Raman","unspecified_in_source"}
CIRCLE = 360*3600
SIGN_SIZE = 30*3600
STAR_SIZE = 48000
INPUTS = {
    "tajika_annual":["mode","birth","completed_years","return_site；实录年入时另给 return_datetime"],
    "jaimini_chara_karaka7":["mode","time_role=birth","birth 时地，或原盘七曜恒星黄经整数角秒及 ayanamsa"],
    "kp_star_sub":["mode","原盘的恒星黄经整数角秒、原问报数，或时地 + 当次有据的 KP 岁差角秒与交点类型"],
}
OUTPUTS = {
    "tajika_annual":"恒星太阳返照时地、返照星位与十二整宫、Muntha 所在星座/宫及其主星；原载年入时单独处理。",
    "jaimini_chara_karaka7":"七曜宫内度数与排名、七种征象星职、最高者在九分盘的星座；精度相同时拒绝强排。",
    "kp_star_sub":"逐星和逐宫头的星座主、星宿主、子主、243子区与249报数段的精确界线；报数可反查起点。",
}

def describe(method):
    if method not in METHODS:
        raise ValueError("方法不存在")
    return {"name":METHODS[method],"entry_id":ENTRY[method],"level":"partial","inputs":INPUTS[method],"fields":OUTPUTS[method]}

def bounded_int(value, lo, hi, name):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{name} 须为 {lo} 至 {hi} 的整数")
    return value

def birth_fields(data):
    fields(data,["datetime","latitude","longitude"],["site_timezone"])
    loc, utc, lat, lon = indic.local_time_and_place(data)
    chart = indic.build("jyotish_natal", dict(data,mode="computed_from_time_place",time_role="birth"))["chart"]
    return loc, utc, lat, lon, chart

def exact_sidereal_sun(t):
    longitude = astro.Ecliptic(astro.GeoVector(astro.Body.Sun,t,True)).elon
    return (longitude-indic.ayanamsa(t))%360

def annual(data):
    mode = data.get("mode")
    if mode not in YEAR_SCHEMES:
        raise ValueError("年度时刻算法未登记")
    required = ["mode","time_role","birth","completed_years","return_site"]
    fields(data, required + (["return_datetime"] if mode == "published_return_instant" else []))
    if data["time_role"] != "annual_revolution":
        raise ValueError("这里排 annual_revolution")
    age = bounded_int(data["completed_years"],1,198,"已经过的周年数")
    local,utc,lat,lon,natal = birth_fields(data["birth"])
    natal_t = indic.astro_time(utc)
    mean_date = utc + timedelta(days=age*365.256363)
    if not 1901 <= mean_date.year <= 2099:
        raise ValueError("返照年份应在1901—2099年")
    ref = exact_sidereal_sun(natal_t)
    site = data["return_site"]
    fields(site, ["basis","latitude","longitude","utc_offset_minutes"], ["site_timezone"])
    annual_lat = number(site["latitude"],-65,65,"返照纬度")
    annual_lon = number(site["longitude"],-180,180,"返照经度")
    offset = bounded_int(site["utc_offset_minutes"],-720,840,"返照地 UTC 偏移分钟")
    if site["basis"] == "birth_place":
        if abs(annual_lat-lat)>1e-8 or abs(annual_lon-lon)>1e-8:
            raise ValueError("birth_place 模式下返照地必须是出生地")
    elif site["basis"] != "documented_return_site":
        raise ValueError("须标明采用出生地或原案已记录的返照地")
    if mode == "exact_lahiri_solar_return":
        # One annual crossing is bracketed in an eight-day window. Work in UT elapsed days.
        center = indic.astro_time(mean_date)
        lo,hi = center.ut-4,center.ut+4
        def residual(ut):
            return signed(exact_sidereal_sun(astro.Time(ut))-ref)
        if not residual(lo)<0<residual(hi):
            raise ValueError("未在指定周年找到返照")
        for _ in range(39):
            mid = (lo+hi)*.5
            if residual(mid) < 0:
                lo = mid
            else:
                hi = mid
        chosen = astro.Time((lo+hi)/2).Utc().replace(tzinfo=timezone.utc)
    else:
        raw = data["return_datetime"]
        if not isinstance(raw,str) or "T" not in raw:
            raise ValueError("原载年入时需要当地钟点和偏移")
        chosen = datetime.fromisoformat(raw)
        if chosen.utcoffset() is None or abs((chosen-mean_date).total_seconds()) > 5*86400:
            raise ValueError("原载年入时应与该周年相符")
        if chosen.utcoffset() != timedelta(minutes=offset):
            raise ValueError("原载年入时和返照地点的 UTC 偏移不符")
    clock = chosen.astimezone(timezone(timedelta(minutes=offset)))
    args = {"datetime":clock.isoformat(),"latitude":annual_lat,"longitude":annual_lon,
            "mode":"computed_from_time_place","time_role":"birth"}
    if "site_timezone" in site:
        args["site_timezone"]=site["site_timezone"]
    annual_chart = indic.build("jyotish_natal",args)["chart"]
    annual_chart_basis = dict(annual_chart["basis"],time_role="annual_revolution")
    asc_sign = indic.SIGN.index(natal["lagna"]["rashi"])
    annual_sign = indic.SIGN.index(annual_chart["lagna"]["rashi"])
    progressed = (asc_sign+age)%12
    lord = indic.SIGN_LORDS[progressed]
    return {"basis":{"mode":mode,"time_role":"annual_revolution","annual_site_basis":site["basis"],
                     "birth_chart":natal["basis"],"annual_chart":annual_chart_basis,
                     "solar_return_solver":"指向出生时的Lahiri恒星太阳，二分求解" if mode.startswith("exact") else "使用原载时刻，不声称是精确太阳返照"},
            "completed_years":age,"year_of_life":age+1,"return_utc":clock.astimezone(timezone.utc).isoformat(),
            "return_local":clock.isoformat(),"birth_sun_deg":round(ref,8),"birth_lagna":natal["lagna"],
            "annual_sun_minus_natal_deg":round(signed(exact_sidereal_sun(indic.astro_time(clock))-ref),8),
            "annual_lagna":annual_chart["lagna"],"annual_grahas":annual_chart["grahas"],
            "whole_sign_houses":annual_chart["D1_house_signs"],
            "muntha":{"sign":indic.SIGN[progressed],"whole_sign_house":1+(progressed-annual_sign)%12,
                      "lord":lord,"lord_annual_house":annual_chart["grahas"][lord]["house"]},
            "coverage":"仅作年盘与Muntha星座。没有按原书其他宫制推Muntha度，也未选年主、计算强弱或判年运。"}

def validate_ayan(zodiac, ayan):
    if zodiac!="sidereal" or ayan not in AYAN:
        raise ValueError("须注明恒星黄道以及原盘岁差版")

def jaimini(data):
    mode = data.get("mode")
    if data.get("time_role") != "birth":
        raise ValueError("七征象星使用出生盘")
    if mode == "recorded_degrees":
        fields(data, ["mode","time_role","zodiac","ayanamsa","longitudes_arcsec"])
        validate_ayan(data["zodiac"],data["ayanamsa"])
        values=data["longitudes_arcsec"]
        fields(values,PLANETS)
        seconds = {key:bounded_int(n,0,CIRCLE-1,"原盘黄经角秒") for key,n in values.items()}
        basis = {"ayanamsa":data["ayanamsa"],"zodiac":"sidereal","ordering_precision":"原盘给出的整数角秒"}
    elif mode == "computed_from_birth":
        fields(data, ["mode","time_role","birth"])
        *_, natal = birth_fields(data["birth"])
        seconds = {key:natal["grahas"][key]["longitude_deg"]*3600 for key in PLANETS}
        basis = dict(natal["basis"],ordering_precision="来自已固定公开星历的黄经小数点后7位")
    else:
        raise ValueError("Jaimini 输入模式无效")
    ordered = sorted(PLANETS,key=lambda k:seconds[k]%SIGN_SIZE,reverse=True)
    fractions = [seconds[k]%SIGN_SIZE for k in ordered]
    if any(abs(a-b)<1e-6 for a,b in zip(fractions,fractions[1:])):
        raise ValueError("当前精度下有同宫内度；本版未采用八征象星或同度递补规则")
    rows=[]
    for i,k in enumerate(ordered):
        pos=seconds[k]/3600
        rows.append({"rank":i+1,"role":KARAKAS[i],"graha":k,"longitude_deg":round(pos,7),
                     "rashi":indic.SIGN[int(pos/30)],"degree_in_sign":round(pos%30,7),
                     "navamsa_sign":indic.SIGN[int(seconds[k]//12000)%12]})
    return {"basis":dict(basis,mode=mode,time_role="birth",profile="seven_grahas_no_nodes"),
          "karakas":rows,"karakamsha":rows[0]["navamsa_sign"],"ak":ordered[0],"dk":ordered[-1]}

@lru_cache(maxsize=1)
def kp_rows():
    # Arcseconds make every boundary exact; split a 243-sub arc again when its sign changes.
    rows=[]
    for star in range(27):
        start=star*STAR_SIZE
        for sub in range(9):
            lord=(star+sub)%9
            end=start+400*indic.YEARS[lord]
            split=(start//SIGN_SIZE+1)*SIGN_SIZE
            boundaries=[start,split,end] if start<split<end else [start,end]
            for lo,hi in zip(boundaries,boundaries[1:]):
                sign=lo//SIGN_SIZE
                rows.append({"number":len(rows)+1,"nakshatra":indic.NAK[star],"rashi":indic.SIGN[sign],
                             "sign_lord":indic.SIGN_LORDS[sign],"star_lord":indic.DASHA[star%9],
                             "sub_lord":indic.DASHA[lord],"sub_index_in_star":sub+1,
                             "sub_start_arcsec":start,"sub_end_arcsec":end,
                             "start_arcsec":lo,"end_arcsec":hi})
            start=end
    if len(rows)!=249 or rows[-1]["end_arcsec"]!=CIRCLE:
        raise RuntimeError("KP分段异常")
    return rows

KP_POINTS=set(indic.NINE)|{"Asc","MC","Uranus","Neptune","Pluto","Fortuna"}|{f"Cusp{i}" for i in range(1,13)}
def kp(data):
    mode=data.get("mode")
    rows=kp_rows()
    if mode=="time_place_with_recorded_kp_ayanamsa":
        fields(data,["mode","time_role","datetime","latitude","longitude","ayanamsa","ayanamsa_arcsec","node_type"],["site_timezone"])
        if data["time_role"] not in ("birth","question"):
            raise ValueError("KP 时地路径使用出生时或问事时")
        if data["ayanamsa"] not in ("Krishnamurti_original","Krishnamurti_new","Krishnamurti_as_printed"):
            raise ValueError("须给与该时刻相符的KP岁差版本及其值")
        if data["node_type"] not in ("true","mean"):
            raise ValueError("须标明所用交点是 true 还是 mean")
        arcsec=bounded_int(data["ayanamsa_arcsec"],0,CIRCLE-1,"当次原载岁差角秒")
        clock,utc,lat,lon=indic.local_time_and_place(data)
        args=dict(time_role=data["time_role"],datetime=clock.isoformat(),latitude=lat,longitude=lon,house_system="whole_sign")
        seven,_,angles,_=indic.world.ephemeris(args)
        t=indic.astro_time(utc)
        asc_node=indic.mean_node(t) if data["node_type"]=="mean" else indic.osculating_node(t)
        tropical={k:p["longitude"] for k,p in seven.items()}
        tropical.update(Rahu=asc_node,Ketu=(asc_node+180)%360,Asc=angles["asc"])
        # Keep the sub-arcsecond result for boundary decisions; do not round to the next cell.
        sidereal={k:((value*3600-arcsec)%CIRCLE) for k,value in tropical.items()}
        starts=[r["start_arcsec"] for r in rows]
        points={k:dict(rows[bisect_right(starts,z)-1],longitude_arcsec=z,
                       arcsec_after_interval_start=z-rows[bisect_right(starts,z)-1]["start_arcsec"]) for k,z in sidereal.items()}
        return {"basis":{"mode":mode,"time_role":data["time_role"],"ayanamsa":data["ayanamsa"],
                         "ayanamsa_arcsec_as_recorded":arcsec,"utc":utc.isoformat(),"local_datetime":clock.isoformat(),
                         "latitude":lat,"longitude":lon,"site_timezone":data.get("site_timezone"),"zodiac":"sidereal",
                         "node_type":data["node_type"],"engine":"Astronomy Engine 2.1.19",
                         "ascendant":"地平线东交点；未生成Placidus中间宫头"},
                "points":points}
    if mode=="recorded_horary_number":
        fields(data,["mode","time_role","horary_number"])
        if data["time_role"]!="numbered_question":
            raise ValueError("原报数须使用 numbered_question 时刻角色")
        index=bounded_int(data["horary_number"],1,249,"原报数")
        row=dict(rows[index-1])
        return {"basis":{"mode":mode,"time_role":"numbered_question","zodiac":"sidereal",
                         "origin":"原问人实报 1—249，无随机替代"},"ascendant_arcsec":row["start_arcsec"],"interval":row}
    if mode!="recorded_degrees":
        raise ValueError("KP 须使用原载恒星黄经或问者原报数")
    fields(data,["mode","time_role","ayanamsa","zodiac","longitudes_arcsec"],["cusp_system","ayanamsa_arcsec"])
    validate_ayan(data["zodiac"],data["ayanamsa"])
    epoch_offset = bounded_int(data["ayanamsa_arcsec"],0,CIRCLE-1,"所载岁差角秒") if "ayanamsa_arcsec" in data else None
    if data["time_role"] not in ("birth","question"):
        raise ValueError("原盘时刻角色无效")
    if data["ayanamsa"]=="Lahiri":
        raise ValueError("Lahiri 盘不是该题的KP岁差盘，此入口不接受换名")
    if data["ayanamsa"]=="Raman":
        raise ValueError("Raman 岁差盘不作为KP星盘")
    pos=data["longitudes_arcsec"]
    if type(pos) is not dict or not pos or set(pos)-KP_POINTS:
        raise ValueError("星曜/宫头字段不符")
    if any(k.startswith("Cusp") for k in pos) or "cusp_system" in data:
        if data.get("cusp_system") not in ("Placidus","unspecified_in_source"):
            raise ValueError("有宫头时须声明原载宫制，本版未验证其他宫制")
    starts=[r["start_arcsec"] for r in rows]
    points={}
    for k,z in pos.items():
        z=bounded_int(z,0,CIRCLE-1,"原载黄经角秒")
        row=rows[bisect_right(starts,z)-1]
        points[k]=dict(row,longitude_arcsec=z,arcsec_after_interval_start=z-row["start_arcsec"])
    return {"basis":{"mode":mode,"time_role":data["time_role"],"zodiac":"sidereal","ayanamsa":data["ayanamsa"],
                      "ayanamsa_arcsec_as_recorded":epoch_offset,"cusp_system":data.get("cusp_system"),"boundary":"左闭右开，0至360度，度数不重复扣岁差"},
            "points":points}

def build(method,inputs):
    if type(inputs) is not dict or method not in METHODS:
        raise ValueError("方法或输入对象错误")
    fn={"tajika_annual":annual,"jaimini_chara_karaka7":jaimini,"kp_star_sub":kp}[method]
    return {"method":method,"edition":EDITION,"chart":fn(inputs)}

def lookup(packet,path):
    if type(packet) is not dict or packet.get("edition")!=EDITION or packet.get("method") not in METHODS or type(path) is not list:
        raise ValueError("需要本程序生成的单一盘及字段路径")
    current=packet["chart"]
    for key in path:
        if type(current) is dict and type(key) is str and key in current:
            current=current[key]
        elif type(current) is list and type(key) is int and 0<=key<len(current):
            current=current[key]
        else:
            raise ValueError("本盘没有该字段")
    return deepcopy(current)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=[*METHODS,"lookup","list"])
    parser.add_argument("input_json",nargs="?")
    parser.add_argument("path",nargs="?")
    args=parser.parse_args()
    if args.action=="list":
        data={k:describe(k) for k in METHODS}
    else:
        if not args.input_json or (args.action=="lookup" and not args.path):
            parser.error("请传入 JSON 文件，lookup 另需字段路径")
        inp=json.loads(Path(args.input_json).read_text(encoding="utf-8-sig"))
        data=lookup(inp,json.loads(args.path)) if args.action=="lookup" else build(args.action,inp)
    print(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":
    main()

