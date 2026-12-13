"""Paired numbered, time-only, Indian and Western readings at one observed chart time."""
from __future__ import annotations
import argparse
from collections import Counter
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from field_round17.exam import trial
from field_round36 import plates36 as base
from method_support import indic_charts, world_charts
from study_resources.horary_field_support import structural
from study_resources.horary_comparison import guide

require = trial.require
VIEWS = ("native", "recorded_only", "question_time", "clock_kp", "prashna", "western")
METHOD = {"prashna":"jyotish_prashna", "western":"western_horary"}
ENGINE = (
    "field_round36/plates36.py", "method_support/indic_charts.py", "method_support/indic_next.py",
    "method_support/kp_numbered.py", "method_support/world_charts.py", "method_support/world_vendor/astronomy_engine.py",
    "study_resources/outcome_groups.py", "study_resources/horary_field_support/structural.py", "study_resources/horary_comparison/guide.py"
)
CHOICE_BINDINGS = ("plates.py", "planet_latitudes.json", "selection.json", "new/source_index.json", "reconstruction.json",
                   *("../"+path for path in ENGINE))
TIMING_BINDINGS = tuple("../"+path for path in CHOICE_BINDINGS)


def signed_distance(a, b):
    return abs((a-b+180) % 360-180)


def read(name):
    return trial.read(HERE/name)


@lru_cache(maxsize=1)
def public_latitudes():
    return read("planet_latitudes.json")


def stable_latitudes(clock, indian, western):
    # Astronomy Engine returns unrounded ecliptic latitudes. Re-evaluate on
    # every platform and restore the exact public representation of each value.
    lookup = clock["datetime"]+"|"+str(clock["latitude"])+"|"+str(clock["longitude"])
    recorded = public_latitudes()[lookup]
    require(set(recorded)==set(western["positions"]), "Unexpected latitude table")
    for name, value in recorded.items():
        for position in (indian["grahas"][name], western["positions"][name]):
            require(abs(value-position["latitude_deg"]) < 1e-9, "Computed latitude differs")
            position["latitude_deg"] = value


def common_clock(inputs):
    keys = ("datetime", "latitude", "longitude")
    return dict(time_role="question", **{key:inputs[key] for key in keys})


def position_notes(estimated):
    parts = []
    if "latitude" in estimated or "longitude" in estimated:
        parts.append("未载的经纬度用同名城市代表点补足")
    if "ayanamsa_arcsec" in estimated:
        parts.append("KP 岁差由历表补算")
    return parts


def horary(clock, estimated):
    world = world_charts.astrology("western_horary", dict(clock, house_system="Regiomontanus"))
    world["basis"]["local_datetime"] = clock["datetime"]
    fields, stats = structural.western(world)
    require(stats["house_assignments_checked_against_source"] == 7, "Western house count differs")
    fields["传统卜问查表"] = guide.western(dict(reference=fields))
    fields["七曜对照"] = {k:v for k,v in base.BODIES.items() if k in guide.PLANETS}
    fields["盘式"] = "同一制盘时地重排，地心回归黄道，Regiomontanus 宫制，主要相位统一采用 6 度容许度。"
    if "latitude" in estimated or "longitude" in estimated:
        fields["定位精度"] = "部分坐标取城市代表点。"
    return dict(method="western_horary", chart=world, reference=fields)


def prashna(clock, estimated):
    chart = indic_charts.build("jyotish_prashna",dict(clock,mode="computed_from_time_place"))["chart"]
    table = {str(i): [] for i in range(1,13)}
    navamsa = {str(i): [] for i in range(1,13)}
    for body, details in chart["grahas"].items():
        table[str(details["house"])].append(body)
        navamsa[str(details["navamsa_house"])].append(body)
    fields = {
        "盘式": "制盘时地的 Lahiri 恒星黄道，整宫、平均交点。D1 按本盘上升星座起，D9 按九分盘上升起。",
        "九曜": base.BODIES, "星座": base.SIGNS, "本盘落宫对照": table, "九分盘落宫对照":navamsa,
        "原宫转宫表": {str(i):[(i+j-1)%12+1 for j in range(12)] for i in range(1,13)},
        "宫主及所在宫": chart["prashna"]["house_lords"],
        "月宿分期": base.all_periods(chart["grahas"]["Moon"]["longitude_deg"],clock["datetime"])
    }
    if "latitude" in estimated or "longitude" in estimated:
        fields["定位精度"] = "部分坐标取城市代表点。"
    return dict(method="jyotish_prashna", chart=chart, reference=fields)


@lru_cache(maxsize=44)
def calculate(encoded):
    chart = json.loads(encoded)
    raw = chart["reconstruction"]
    estimate = chart["estimated"]
    require(raw["node_type"] == "mean" and 1 <= raw["horary_number"] <= 249, "KP input error")
    require(set(estimate) <= {"latitude","longitude","ayanamsa_arcsec"}, "Unrecognized assumption")
    kp = base.derive(trial.canon(dict(original_first=chart["original_first"], reconstruction=raw)))
    result = {}
    for name, prior in (("native", "native"), ("recorded_only", "draw_only"),
                        ("question_time", "question_only"), ("clock_kp", "clock_kp")):
        disk = dict(kp[prior]["chart"])
        if name != "question_time":
            disk["地点经纬度"] = [raw["longitude"],raw["latitude"]]
            if estimate:
                disk["近似参数"] = position_notes(estimate)
        result[name] = dict(chart=disk, reference=kp[prior]["reference"])
    when = common_clock(raw)
    result["prashna"] = prashna(when, estimate)
    result["western"] = horary(when, estimate)
    stable_latitudes(when, result["prashna"]["chart"], result["western"]["chart"])
    return result


def views(row):
    return calculate(trial.canon(row["chart"]))


def paper(row, view):
    require(view in VIEWS, "Unknown condition")
    return dict(case_id=row["case_id"], question=row["question"],
                **{"method":row["method"], **views(row)[view]})


def all_cases():
    cases = read("cases.json")
    return {r["case_id"]:views(r) for r in cases}, dict(views=list(VIEWS), scope="paired_clock")


def audit(row):
    raw = row["chart"]["reconstruction"]
    case = row["case_id"]
    packets = views(row)
    native, stripped, control, clock, indian, west = (packets[v] for v in VIEWS)
    assert_same = native["chart"] == stripped["chart"] and not stripped["reference"]
    require(assert_same and control==dict(chart={"制盘时刻":raw["datetime"]},reference={}),
            "Information control mismatch")
    require(native["chart"]["报数"] == raw["horary_number"], "Different number")
    for packet in (clock, indian, west):
        encoded = trial.canon(packet).decode("utf8")
        require('"报数":' not in encoded and "报数区间" not in encoded and "horary_number" not in encoded,
                "Number in time-only condition")
    for variant in (native, clock):
        ref = variant["reference"]
        require(len(ref["逐宫宫尖与星主"]) == len(ref["按宫查征象星"]) == 12 and
                len(ref["按星查征象宫"]) == len(ref["逐曜资料"]) == 9, "Missing KP fields")
    # The natural ascendants are the same point on three different zodiacs.
    jy = indian["chart"]
    w = west["chart"]
    kp_time = clock["chart"]
    zero = (1 - row["chart"]["original_first"]) % 12
    asc = w["angles"]["asc"]["longitude_deg"]
    rotated = kp_time["转宫后十二宫尖恒星黄经"][zero]
    kp_residual = signed_distance(rotated + raw["ayanamsa_arcsec"]/3600, asc)
    lahiri = jy["basis"]["ayanamsa_deg_including_nutation"]
    lahiri_residual = signed_distance(jy["lagna"]["longitude_deg"] + lahiri, asc)
    require(max(kp_residual, lahiri_residual)<1e-5, case + " ascendant discrepancy")
    require(len(jy["grahas"]) == 9 and not jy["missing_grahas"] and
            len(jy["D1_house_signs"]) == len(jy["D9_house_signs"]) == 12, "Incomplete Indian chart")
    require(len(w["positions"]) == 7 and len(w["aspect_pairs"]) == 21 and
            len(w["house_cusps"]) == 12, "Incomplete Western chart")
    planet_diffs = [signed_distance(jy["grahas"][body]["longitude_deg"] + lahiri,
                                   record["longitude_deg"]) for body, record in w["positions"].items()]
    require(max(planet_diffs) < 1e-5, case + " planetary longitudes disagree")
    epoch = datetime.fromisoformat(raw["datetime"])
    require(all(datetime.fromisoformat(x["basis"]["utc"]) == epoch.astimezone(timezone.utc)
                for x in (jy,w)), "Mismatched clock")
    require(all(x["basis"][k] == raw[k] for x in (jy,w) for k in ("latitude","longitude")),
            "Location changed")
    return dict(ascendant_max_arcsec=round(3600*max(kp_residual,lahiri_residual),6),
                shared_planets_max_arcsec=round(3600*max(planet_diffs),6),
                number=raw["horary_number"], time=raw["datetime"],
                original_first=row["chart"]["original_first"], estimated=row["chart"]["estimated"])


def original_positions(row, source):
    """Keep original observations distinct from agreement between computed views."""
    i = row["case_id"]
    obs = source["original_observations"]
    variant = views(row)["native"]
    cusps = variant["chart"]["转宫后十二宫尖恒星黄经"]
    points = variant["reference"]["逐曜资料"]
    separate = {"first_house_difference_arcsec":None}
    first = source["details"].get("ascendant_deg")
    if "house_cusps_deg" in obs:
        first = obs["house_cusps_deg"][0]
        heads = obs["house_cusps_deg"]
        planets = obs["positions_deg"]
        require(len(heads)==12 and set(planets)==set(points), i+" source table incomplete")
        distances = [signed_distance(a,b)*3600 for a,b in zip(cusps,heads,strict=True)]
        bodies = {p:signed_distance(points[p]["longitude_deg"],z)*3600 for p,z in planets.items()}
        separate["max_cusp_difference_arcsec"] = round(max(distances),3)
        separate["max_body_difference_arcsec"] = round(max(bodies.values()),3)
        shifts = []
        for body, longitude in planets.items():
            source_point = base.kp.point(round(longitude*3600))
            for name in ("sign_lord","star_lord","sub_lord","sub_sub_lord"):
                if source_point[name] != points[body][name]:
                    shifts.append(body+"/"+name)
            if base.kp.world.house_for(longitude,heads) != points[body]["原宫"]:
                shifts.append(body+"/house")
        for h, longitude in enumerate(heads):
            source_point = base.kp.point(round(longitude*3600))
            # Work from the unrounded divisions used by the program. The 9-decimal
            # display can be just below an exact rational boundary.
            reconstructed = variant["reference"]["逐宫宫尖与星主"][h]
            for name in ("sign_lord","star_lord","sub_lord","sub_sub_lord"):
                if source_point[name] != reconstructed[name]:
                    shifts.append("cusp"+str(h+1)+"/"+name)
        separate["boundary_changes"] = shifts
    if "ascendant_dddmmss" in obs:
        degrees, seconds = divmod(obs["ascendant_dddmmss"],10000)
        minutes, seconds = divmod(seconds,100)
        first = degrees + minutes/60 + seconds/3600
    if first is not None:
        separate["first_house_difference_arcsec"] = round(signed_distance(cusps[0],first)*3600,3)
    return separate


def check_catalog(panel, plan):
    binary = read("cases.json")
    timing = read("timing/cases.json")
    rows = binary + timing
    catalog = read("selection.json")
    checks = read("reconstruction.json")
    ids = {row["case_id"] for row in rows}
    require(len(ids)==len(rows)==len(checks)==100 and set(checks)==ids, "Wrong form count")
    members = dict(panel.sources, **read("timing/source_index.json"))
    require(set(members)==ids and all(i==m["event_id"] for i,m in members.items()), "Event mismatch")
    require(len(catalog["excluded"])==10 and not set(catalog["excluded"]) & ids, "Holdout error")
    require(set(catalog["carried_over"]) == {i for i,m in members.items() if not m["new_event"]},
            "Reused event register mismatch")
    require(catalog["duplicate_links"] == {"F46P003":"P09E9C2"}, "Duplicate mapping changed")
    new = read("new/source_index.json")
    require(len(new)==3 and new=={i:m for i,m in members.items() if m["new_event"]},
            "Incorrect net incremental event count")
    require(Counter(r["format"] for r in timing)=={"month":38,"date":1,"HH:MM":1},
            "Different calendar precision")
    require(len({(m["time"],m["number"]) for m in checks.values()})==100,"Duplicate chart")
    require(sum(m["public_record"] for m in members.values())==5, "Public-event audit changed")
    require(sum(m["advice"] for m in members.values())==2, "Possible intervention count")
    require(sum(m["reduced_exposure"] for m in members.values())==93, "Restricted split changed")
    for row in rows:
        case = row["case_id"]
        m = members[case]
        result = audit(row) | original_positions(row,m)
        require(result == checks[case],case+" structured chart changed")
        require(m["cluster"] in m["analysis_groups"], "Missing author")
        require(m["printed_first_house_from"]==row["chart"]["original_first"], "Different turned house")
        if result["first_house_difference_arcsec"] is not None:
            require(result["first_house_difference_arcsec"]<=41,case+" discrepancy against print")
    for record in plan["text_rows"]:
        require(record["method"]==METHOD.get(record["view"],"kp_prashna"),"Unlabelled chart transfer")


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case",required=True)
    parser.add_argument("--view",choices=VIEWS,default="native")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--house",type=int,choices=range(1,13))
    group.add_argument("--body",choices=tuple(base.BODIES))
    group.add_argument("--periods",action="store_true")
    args = parser.parse_args()
    rows = read("cases.json")+read("timing/cases.json")
    row, = (r for r in rows if r["case_id"]==args.case)
    material = views(row)[args.view]
    ref = material["reference"]
    chart = material["chart"]
    if args.house:
        h = args.house
        if args.view in ("native","clock_kp"):
            value = {"宫尖":ref["逐宫宫尖与星主"][h-1],"征象星":ref["按宫查征象星"][str(h)]}
        elif args.view=="prashna":
            value = {"本盘星":ref["本盘落宫对照"][str(h)],"九分盘星":ref["九分盘落宫对照"][str(h)],
                     "宫主":ref["宫主及所在宫"][h-1]}
        elif args.view=="western":
            value = {"cusp":chart["house_cusps"][h-1],
                     "planets":[name for name,x in chart["positions"].items() if x["house_by_longitude"]==h]}
        else:
            parser.error("该信息对照不另供查表")
    elif args.body:
        body = args.body
        if args.view in ("native","clock_kp"):
            value = {"星体":ref["逐曜资料"][body],"征象宫":ref["按星查征象宫"][body]}
        elif args.view=="prashna":
            value = chart["grahas"][body]
        elif args.view=="western" and body in guide.PLANETS:
            value = {"positions":chart["positions"][body],"details":ref["planets"][body]}
        else:
            parser.error("本条件下没有该星的查表资料")
    elif args.periods:
        if "月宿分期" not in ref:
            parser.error("本条件下没有月宿分期")
        value = ref["月宿分期"]
    else:
        value = material
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__=="__main__":
    cli()
