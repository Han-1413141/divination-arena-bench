"""印度三种时刻与七政四余。只计算赛前输入，不调用网络。"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from . import world_charts as world
from .world_vendor import astronomy_engine as astro

METHODS = {
    "jyotish_natal": "印度本命占星",
    "jyotish_prashna": "印度卜问占星",
    "jyotish_muhurta": "印度择时占星",
    "qizheng_siyu": "七政四余",
}
ROLES = dict(jyotish_natal="birth", jyotish_prashna="question",
             jyotish_muhurta="candidate_time", qizheng_siyu="birth")
EDITION = "indic-charts-1.3"
NAK = "Ashwini Bharani Krittika Rohini Mrigashira Ardra Punarvasu Pushya Ashlesha Magha PurvaPhalguni UttaraPhalguni Hasta Chitra Swati Vishakha Anuradha Jyeshtha Mula PurvaAshadha UttaraAshadha Shravana Dhanishtha Shatabhisha PurvaBhadrapada UttaraBhadrapada Revati".split()
SIGN = "Mesha Vrishabha Mithuna Karka Simha Kanya Tula Vrishchika Dhanu Makara Kumbha Meena".split()
DASHA = "Ketu Venus Sun Moon Mars Rahu Jupiter Saturn Mercury".split()
YEARS = [7, 20, 6, 10, 7, 18, 16, 19, 17]
YOGA = "Vishkambha Priti Ayushman Saubhagya Shobhana Atiganda Sukarma Dhriti Shula Ganda Vriddhi Dhruva Vyaghata Harshana Vajra Siddhi Vyatipata Variyana Parigha Shiva Siddha Sadhya Shubha Shukla Brahma Indra Vaidhriti".split()
TITHI = "Pratipada Dvitiya Tritiya Chaturthi Panchami Shashthi Saptami Ashtami Navami Dashami Ekadashi Dvadashi Trayodashi Chaturdashi".split()
VARA = "Soma Mangala Budha Guru Shukra Shani Ravi".split()
SIGN_LORDS = "Mars Venus Mercury Moon Sun Mercury Venus Mars Jupiter Saturn Saturn Jupiter".split()
DAY_EIGHTHS = {"Rahu":[2,7,5,6,4,3,8], "Yamaganda":[4,3,2,1,7,6,5], "Gulika":[6,5,4,3,2,1,7]}
NINE = [*world.BODIES, "Rahu", "Ketu"]
CH_NAMES = dict(zip(world.BODIES, "太阳 太阴 水星 金星 火星 木星 土星".split()))
CH_NAMES.update(Rahu="计都", Ketu="罗睺", Purple="紫炁", Apogee="月孛")
HOUSES = "命宫 财帛 兄弟 田宅 男女 奴仆 夫妻 疾厄 迁移 官禄 福德 相貌".split()
BRANCH = "戌酉申未午巳辰卯寅丑子亥"
MANSIONS = "角亢氐房心尾箕斗牛女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸"
EPOCH_JD_TT = 2435553.5
EPOCH_AYAN = 23 + 15/60 + 0.658/3600

def describe(method):
    if method not in METHODS:
        raise ValueError("未登记的方法")
    common = ["mode", "time_role", "datetime + latitude + longitude，或赛前实录的星位与历元"]
    if method == "qizheng_siyu":
        return {"level":"partial", "inputs":common + ["可选的原载命度、二十八宿界"],
                "fields":"十一曜黄经与运动、十二地支度。原盘给足命度或宿界时，分别推十二宫或宿度。"}
    note = {"jyotish_natal":"本命盘另列出生时大运余额与后续行运。",
            "jyotish_prashna":"问盘列十二宫主、宫主落宫、月亮与上升主星。",
            "jyotish_muhurta":"时地路由另给当地白昼八段中的 Rahu、Yamaganda、Gulika 及候选时刻所属。"}[method]
    return {"level":"computed", "inputs":common, "fields":"Lahiri 恒星黄道、整宫 D1/D9、九曜、月宿四足、历法五支。" + note}

def local_time_and_place(data):
    raw = data["datetime"]
    if type(raw) is not str or "T" not in raw:
        raise ValueError("datetime 须含当地日期与钟点")
    local = datetime.fromisoformat(raw)
    utc = local.astimezone(timezone.utc) if local.utcoffset() is not None else None
    if utc is None or not 1901 <= utc.year <= 2099 or not 1901 <= local.year <= 2099:
        raise ValueError("本版在 1901 至 2099 年公历当地和 UTC 日期范围内计算，须给出 UTC 偏移")
    if "site_timezone" in data:
        from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
        try:
            zone = ZoneInfo(data["site_timezone"])
        except (TypeError, ValueError, ZoneInfoNotFoundError):
            raise ValueError("本机未识别该 IANA 时区，可按原载民用时与明确偏移运行") from None
        projected = utc.astimezone(zone)
        if projected.utcoffset() != local.utcoffset() or projected.replace(tzinfo=None) != local.replace(tzinfo=None):
            raise ValueError("时刻与该地当时的时区不相符")
        local = projected
    lat = world.number(data["latitude"], -65, 65, "纬度")
    lon = world.number(data["longitude"], -180, 180, "经度")
    return local, utc, lat, lon

def astro_time(dt):
    utc = dt.astimezone(timezone.utc)
    return astro.Time.Make(utc.year, utc.month, utc.day, utc.hour, utc.minute, utc.second + utc.microsecond/1e6)

@lru_cache(maxsize=1)
def zero_point_j2000():
    epoch = astro.Time.FromTerrestrialTime(EPOCH_JD_TT - 2451545.0)
    angle = math.radians(EPOCH_AYAN)
    vector = astro.Vector(math.cos(angle), math.sin(angle), 0., epoch)
    return astro.RotateVector(astro.Rotation_ECT_EQJ(epoch), vector)

def ayanamsa(t):
    # Transport the published 1956 true-ecliptic zero as a fixed direction in J2000.
    v = zero_point_j2000()
    return astro.Ecliptic(astro.Vector(v.x, v.y, v.z, t)).elon

def mean_node(t):
    T = t.tt / 36525
    mean = 125.0445479 + T*(-1934.1362891 + T*(.0020754 + T*(1/467441 - T/60616000)))
    return (mean + t._etilt().dpsi / 3600) % 360

def mean_apogee(t):
    T = t.tt / 36525
    perigee = 83.3532465 + T*(4069.0137287 + T*(-.01032 + T*(-1/80053 + T/18999000)))
    mean_apsis = perigee + 180 + t._etilt().dpsi / 3600
    node = mean_node(t)
    argument = math.radians(mean_apsis-node)
    # Ecliptic longitude is the projection of the mean orbital apsis.
    inclination = math.radians(5.1453964)
    return (node + math.degrees(math.atan2(math.sin(argument)*math.cos(inclination), math.cos(argument)))) % 360

def osculating_node(t):
    state = astro.RotateState(astro.Rotation_EQJ_ECT(t), astro.GeoMoonState(t))
    hx = state.y*state.vz - state.z*state.vy
    hy = state.z*state.vx - state.x*state.vz
    return math.degrees(math.atan2(hx, -hy)) % 360

def purple(t):
    epoch = astro.Time.Make(1975, 3, 13, 16, 0, 0)
    return (230.5 + (t.ut - epoch.ut)*360 / 10227.1792) % 360

def speed(func, t):
    return world.signed(func(t.AddDays(.01)) - func(t.AddDays(-.01))) / .02

def point(value, asc):
    value = value % 360
    sign = int(value / 30)
    pada = int(value*108 / 360)
    house = None if asc is None else 1 + (sign - int(asc/30)) % 12
    nav_house = None if asc is None else 1 + (pada - int(asc*108/360)) % 12
    return {"longitude_deg":round(value, 7), "rashi":SIGN[sign], "rashi_in_deg":round(value % 30, 7),
            "house":house, "nakshatra":NAK[pada//4], "pada":1+pada%4, "nakshatra_lord":DASHA[(pada//4)%9],
            "navamsa_rashi":SIGN[pada%12], "navamsa_house":nav_house}

def panchanga(points, weekday, sunrise):
    sun, moon = (points.get(name) for name in ("Sun", "Moon"))
    out = {"vara":weekday, "sunrise_local":sunrise, "nakshatra":None if moon is None else point(moon, None)["nakshatra"]}
    if sun is None or moon is None:
        return dict(out, paksha=None, tithi_number=None, tithi=None, yoga=None, karana=None)
    phase = (moon - sun) % 360
    tithi, half = int(phase / 12), int(phase / 6)
    karana = ("Kimstughna" if half == 0 else "Shakuni Chatushpada Naga".split()[half-57] if half >= 57
              else "Bava Balava Kaulava Taitila Gara Vanija Vishti".split()[(half-1)%7])
    return dict(out, paksha="Shukla" if tithi < 15 else "Krishna", tithi_number=1+tithi%15,
                tithi="Purnima" if tithi == 14 else "Amavasya" if tithi == 29 else TITHI[tithi%15],
                yoga=YOGA[int(((sun+moon)%360)*27/360)], karana=karana)

def vimshottari(moon):
    segment = (moon%360)*27/360
    remaining = 1 - segment%1
    first = int(segment)%9
    cursor, spans = 0., []
    for offset in range(10):
        planet = (first+offset)%9
        portion = remaining if offset == 0 else 1-remaining if offset == 9 else 1.
        end = cursor + YEARS[planet]*portion
        if end > cursor:
            spans.append({"lord":DASHA[planet], "from_age_years":round(cursor, 8), "to_age_years":round(end, 8)})
        cursor = end
    return {"unit":"Vimshottari 年（出生时年龄为零）", "cycle_years":120, "mahadasha":spans}

def indian_result(method, basis, values, asc, weekday, sunrise):
    positions = {}
    for body, value in values.items():
        row = point(value["longitude"], asc)
        sp = value.get("speed")
        positions[body] = dict(row, daily_speed_deg=None if sp is None else round(sp,7),
                               latitude_deg=value.get("latitude"), retrograde=None if sp is None else sp < 0)
    chart = {"basis":basis, "grahas":positions, "lagna":None if asc is None else point(asc, asc),
             "missing_grahas":[name for name in NINE if name not in values],
             "D1_house_signs":[] if asc is None else [SIGN[(int(asc/30)+i)%12] for i in range(12)],
             "D9_house_signs":[] if asc is None else [SIGN[(int(asc*108/360)+i)%12] for i in range(12)],
             "panchanga":panchanga({k:v["longitude"] for k,v in values.items()}, weekday, sunrise)}
    if method == "jyotish_natal" and "Moon" in values:
        chart["vimshottari"] = vimshottari(values["Moon"]["longitude"])
    if method == "jyotish_prashna":
        lords = []
        for house, sign in enumerate(chart["D1_house_signs"],1):
            owner = SIGN_LORDS[SIGN.index(sign)]
            body = positions.get(owner) or {}
            lords.append({"house":house, "rashi":sign, "lord":owner, "lord_house":body.get("house"),
                          "lord_rashi":body.get("rashi"), "lord_retrograde":body.get("retrograde")})
        chart["prashna"] = {"house_lords":lords, "lagna_lord":lords[0]["lord"] if lords else None,
                            "moon_house":positions.get("Moon",{}).get("house")}
    if method == "jyotish_muhurta":
        chart["daylight_windows"] = None
    return chart

def daylight_windows(local, t, observer, sunrise):
    if sunrise is None:
        return None
    sunset = astro.SearchRiseSet(astro.Body.Sun, observer, astro.Direction.Set, sunrise, 1.0)
    def to_local(at):
        return at.Utc().replace(tzinfo=timezone.utc).astimezone(local.tzinfo)
    if sunset is None or to_local(sunset).date() != local.date():
        return None
    step = (sunset.ut-sunrise.ut)/8.
    ranges = {}
    for label, indices in DAY_EIGHTHS.items():
        index = indices[local.weekday()]
        start, end = sunrise.AddDays((index-1)*step), sunrise.AddDays(index*step)
        ranges[label] = {"eighth":index,"start_local":to_local(start).isoformat(timespec="seconds"),
                         "end_local":to_local(end).isoformat(timespec="seconds"),
                         "contains_candidate":start.ut <= t.ut < end.ut}
    return {"civil_date":local.date().isoformat(),"sunrise":to_local(sunrise).isoformat(timespec="seconds"),
            "sunset":to_local(sunset).isoformat(timespec="seconds"),"daytime_only":True,
            "candidate_in_daylight":sunrise.ut <= t.ut < sunset.ut,"periods":ranges}

def recorded_values(values, supported):
    if type(values) is not dict or not values or set(values) - set(supported):
        raise ValueError("至少须给出一项本版认可的原载星曜")
    clean = {}
    for name, row in values.items():
        world.fields(row, ["longitude"], ["speed", "latitude"])
        result = {"longitude":world.longitude(row["longitude"])}
        if "speed" in row:
            result["speed"] = world.number(row["speed"], -30, 30, "原载黄经日行度")
        if "latitude" in row:
            result["latitude"] = world.number(row["latitude"], -90, 90, "原载黄纬")
        clean[name] = result
    return clean

def indian_recorded(method, data):
    world.fields(data, ["mode","time_role","grahas","zodiac","ayanamsa","house_system","node_type"],
                 ["lagna_deg","vara","ayanamsa_deg"])
    if data["zodiac"] != "sidereal" or data["house_system"] != "whole_sign":
        raise ValueError("印度原盘限已知恒星黄道和整宫制")
    if data["ayanamsa"] not in ("Lahiri", "Raman", "Krishnamurti", "Fagan-Bradley", "unspecified_in_source"):
        raise ValueError("原载岁差版本未登记")
    if data["node_type"] not in ("true", "mean", "unspecified_in_source"):
        raise ValueError("须注明原载交点约定")
    values = recorded_values(data["grahas"], NINE)
    if "Rahu" in values and "Ketu" in values and abs(abs(world.signed(values["Rahu"]["longitude"]-values["Ketu"]["longitude"]))-180) > .1:
        raise ValueError("原载南北交点不满足对宫，需核对版本和转录")
    if "vara" in data and data["vara"] not in VARA:
        raise ValueError("原载星期未识别")
    basis = {k:data[k] for k in ("mode","time_role","zodiac","ayanamsa","house_system","node_type")}
    if "ayanamsa_deg" in data:
        basis["ayanamsa_deg_as_recorded"] = world.longitude(data["ayanamsa_deg"])
    basis["coordinate_source"] = "直接给出原盘的恒星黄经，不另扣岁差"
    asc = world.longitude(data["lagna_deg"]) if "lagna_deg" in data else None
    return indian_result(method, basis, values, asc, data.get("vara"), None)

def timed(method, data):
    chinese = method == "qizheng_siyu"
    optional = ["site_timezone"]
    if chinese:
        optional.extend(["life_deg_as_recorded","mansion_starts_as_recorded"])
    world.fields(data, ["mode","time_role","datetime","latitude","longitude"], optional)
    local, utc, lat, lon = local_time_and_place(data)
    t = astro_time(utc)
    args = {"time_role":ROLES[method], "datetime":local.isoformat(), "latitude":lat, "longitude":lon,
            "house_system":"whole_sign"}
    planets, _, angles, _ = world.ephemeris(args)
    basis = {"mode":data["mode"], "time_role":ROLES[method], "calendar":"Gregorian",
             "local_datetime":local.isoformat(), "utc":utc.isoformat(), "latitude":lat, "longitude":lon,
             "site_timezone":data.get("site_timezone"), "engine":"Astronomy Engine 2.1.19"}
    if chinese:
        for key, func in (("Rahu",osculating_node), ("Purple",purple), ("Apogee",mean_apogee)):
            planets[key] = {"longitude":func(t), "speed":speed(func,t)}
        planets["Ketu"] = {"longitude":(planets["Rahu"]["longitude"]+180)%360, "speed":planets["Rahu"]["speed"]}
        basis.update(zodiac="tropical_true_ecliptic_of_date", school="Moira 四余约定；独立星历",
                     node_type="计都月球瞬时轨道升交点，罗睺对宫", lunar_apogee="月孛取平均远地点",
                     purple_epoch="1975-03-13T16:00Z 黄经230.5°，正行360°/10227.1792日")
        return chinese_result(data, basis, {CH_NAMES[k]:v for k,v in planets.items()})
    ayan = ayanamsa(t)
    drift = speed(ayanamsa,t)
    for pos in planets.values():
        pos["longitude"] = (pos["longitude"]-ayan)%360
        pos["speed"] -= drift
    for body, offset in (("Rahu",0.), ("Ketu",180.)):
        planets[body] = {"longitude":(mean_node(t)-ayan+offset)%360, "speed":speed(mean_node,t)-drift, "latitude":0.}
    asc = (angles["asc"]-ayan)%360
    day0 = local.replace(hour=0, minute=0, second=0, microsecond=0)
    observer = astro.Observer(lat, lon, 0.)
    event = astro.SearchRiseSet(astro.Body.Sun, observer, astro.Direction.Rise, astro_time(day0), 1.1)
    sunrise, weekday = None, None
    if event is not None:
        sr = event.Utc().replace(tzinfo=timezone.utc).astimezone(local.tzinfo)
        if sr.date() == local.date():
            sunrise = sr.isoformat(timespec="seconds")
            weekday = VARA[(local.weekday() - int(t.ut < event.ut)) % 7]
    basis.update(zodiac="sidereal", ayanamsa="Lahiri (IAE 1985, projected zero)",
                 ayanamsa_epoch_jd_tt=EPOCH_JD_TT, ayanamsa_epoch_true_deg=EPOCH_AYAN,
                 ayanamsa_deg_including_nutation=round(ayan,7),
                 precession="Astronomy Engine P03 / IAU 2000B；历元真黄道零点沿固定 J2000 方向投影到日期真黄道",
                 house_system="whole_sign", node_type="mean north/South opposite",
                 sunrise_convention="海拔0米、标准大气、日轮上缘；地点当日无日出时星期留空")
    result = indian_result(method, basis, planets, asc, weekday, sunrise)
    if method == "jyotish_muhurta" and sunrise is not None:
        result["daylight_windows"] = daylight_windows(local, t, observer, event)
    return result

def mansion_boundaries(values):
    if type(values) is not list or len(values) != 28:
        raise ValueError("须依次给足二十八宿的起点")
    cleaned = []
    for row in values:
        world.fields(row, ["name","longitude"])
        if row["name"] not in list(MANSIONS):
            raise ValueError("宿名须使用角至轸的本版单字")
        cleaned.append((row["name"], world.longitude(row["longitude"])))
    names = "".join(row[0] for row in cleaned)
    if names not in MANSIONS*2:
        raise ValueError("原宿界的宿序须恰绕一圈")
    arcs = [(cleaned[(i+1)%28][1]-v)%360 for i, (_,v) in enumerate(cleaned)]
    if min(arcs) <= 0 or not math.isclose(sum(arcs),360,abs_tol=1e-7):
        raise ValueError("原宿界黄经须依次绕一圈，边界不能重合")
    return cleaned

def chinese_result(data, basis, values):
    life = world.longitude(data["life_deg_as_recorded"]) if "life_deg_as_recorded" in data else None
    cusps = mansion_boundaries(data["mansion_starts_as_recorded"]) if "mansion_starts_as_recorded" in data else []
    houses = [] if life is None else [{"name":HOUSES[(idx-int(life/30))%12], "branch":BRANCH[idx],
                                         "start_longitude_deg":idx*30} for idx in range(12)]
    def place(value):
        sector = int(value/30)
        out = {"longitude_deg":round(value,7), "branch":BRANCH[sector], "degree_in_branch":round(value%30,7),
               "house":None if life is None else houses[sector]["name"], "mansion":None, "degree_in_mansion":None}
        for idx, (name,start) in enumerate(cusps):
            if (value-start)%360 < (cusps[(idx+1)%28][1]-start)%360:
                out.update(mansion=name, degree_in_mansion=round((value-start)%360,7))
                break
        return out
    positions = {}
    for name, row in values.items():
        sp = row.get("speed")
        positions[name] = dict(place(row["longitude"]), daily_speed_deg=None if sp is None else round(sp,7),
                               latitude_deg=row.get("latitude"), retrograde=None if sp is None else sp<0)
    return {"basis":basis, "positions":positions, "missing_positions":[n for n in CH_NAMES.values() if n not in values],
            "life_as_recorded":None if life is None else place(life),
            "self_by_moon":None if "太阴" not in values else place(values["太阴"]["longitude"]),
            "houses_from_recorded_life":houses,
            "mansion_starts_as_recorded":[{"name":name,"longitude":lon} for name,lon in cusps],
            "omitted_native_fields":["神煞","化曜","原生干支历","限运"],
            "house_and_mansion_note":"命度或宿界未载时，对应字段留空。宿度为360度制。"}

def qizheng_recorded(data):
    world.fields(data, ["mode","time_role","stars","zodiac","school"],
                 ["life_deg_as_recorded","mansion_starts_as_recorded"])
    if data["school"] != "moira_node_north_jidu" or data["zodiac"] != "tropical":
        raise ValueError("七政录盘须确认 Moira 的罗计命名及回归黄道360度制")
    values = recorded_values(data["stars"], CH_NAMES.values())
    if "计都" in values and "罗睺" in values and abs(abs(world.signed(values["计都"]["longitude"]-values["罗睺"]["longitude"]))-180) > .1:
        raise ValueError("原盘罗计不在对宫，须核对名称和转录")
    basis = {key:data[key] for key in ("mode","time_role","zodiac","school")}
    return chinese_result(data, basis, values)

def build(method, inputs):
    if method not in METHODS or type(inputs) is not dict:
        raise ValueError("方法或输入对象无效")
    if inputs.get("time_role") != ROLES[method]:
        raise ValueError("本法时刻角色须为 "+ROLES[method])
    if inputs.get("mode") == "computed_from_time_place":
        chart = timed(method, inputs)
    elif inputs.get("mode") == "recorded_degrees":
        chart = qizheng_recorded(inputs) if method == "qizheng_siyu" else indian_recorded(method, inputs)
    else:
        raise ValueError("mode 须为 computed_from_time_place 或 recorded_degrees")
    return {"method":method, "edition":EDITION, "chart":chart}

def lookup(packet, path):
    """从这一张盘取数据。只能访问 JSON 对象或数组的现有字段。"""
    from copy import deepcopy
    if type(packet) is not dict or packet.get('edition') != EDITION or packet.get('method') not in METHODS:
        raise ValueError('需要本版已排单盘')
    if type(path) is not list:
        raise ValueError('字段路径须为 JSON 数组')
    value = packet['chart']
    for part in path:
        if type(value) is dict and type(part) is str and part in value:
            value = value[part]
        elif type(value) is list and type(part) is int and 0 <= part < len(value):
            value = value[part]
        else:
            raise ValueError('本张盘没有该字段')
    return deepcopy(value)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("method", choices=[*METHODS, "list", "lookup"])
    parser.add_argument("input_json", nargs="?")
    parser.add_argument("json_path", nargs="?", help='lookup 的盘内 JSON 字段路径')
    args = parser.parse_args()
    if args.method == "list":
        result = {key:describe(key) for key in METHODS}
    else:
        if not args.input_json:
            parser.error("需要 UTF-8 编码的赛前输入 JSON 文件")
        data = json.loads(Path(args.input_json).read_text(encoding="utf-8-sig"))
        if args.method == 'lookup' and not args.json_path:
            parser.error('lookup 需要 JSON 字段路径')
        result = lookup(data, json.loads(args.json_path)) if args.method == 'lookup' else build(args.method, data)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2))

if __name__ == "__main__":
    main()

