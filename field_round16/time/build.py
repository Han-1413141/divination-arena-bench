"""Rebuild or extract chart-only packets for Field Round 16."""
import argparse
from collections import Counter
from datetime import datetime, timedelta
import hashlib
from importlib.metadata import version
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CASE_IDS = [f"F16-LR-{i:02d}" for i in range(1, 7)] + [f"F16-JK-{i:02d}" for i in range(1, 4)]
METHODS = ("daliuren", "xiaoliuren", "meihua_time", "qimen_time", "taiyi")
GENERALS = dict(zip("贵蛇朱合勾青空虎常玄阴后", "贵人 螣蛇 朱雀 六合 勾陈 青龙 天空 白虎 太常 玄武 太阴 天后".split()))
GENERALS.update(雀="朱雀", 龙="青龙")
PILLARS = ("year", "month", "day", "hour")
CLOCK_COHORT = "under_assumed_utc08"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def styled(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def locate_exam(root):
    roots = [root] if root else [HERE.parent, *HERE.parents]
    for base in roots:
        for relative in ("liuren/exam.json", "field16_liuren/exam.json",
                         "field_round16/liuren/exam.json", "sources/github_publication/field16_liuren/exam.json"):
            path = base / relative
            if path.is_file():
                return path
    raise FileNotFoundError("Use --root with the repository or field_round16 root.")


def load_rules(root):
    checkouts = [root] if root else HERE.parents
    for checkout in checkouts:
        source = checkout / "sources/github_publication/time_new_normalized/build.py"
        if source.is_file():
            break
    else:
        raise FileNotFoundError("Use --rules-root with the research checkout containing time_new_normalized/build.py.")
    sys.path.insert(0, str(checkout))
    spec = importlib.util.spec_from_file_location("field16_clock_rules", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return checkout, module


def mismatch(left, right):
    return [i for i, pair in enumerate(zip(left, right, strict=True), start=1) if pair[0] != pair[1]]


def lr_comparison(board, native):
    native_positions = native["heaven_plate_by_earth_branch"]
    plate = board["heaven_earth"]
    lessons = board["lessons"]
    original_lessons = native["four_lessons"]
    transmissions = board["transmissions"]
    original_transmissions = native["three_transmissions"]
    return {
        "void_matches": board["xunkong"] == native["void_branches"],
        "different_plate_branches": [row["earth"] for row in plate if row["heaven"] != native_positions[row["earth"]]["branch"]],
        "different_plate_generals": [row["earth"] for row in plate if row["general"] != GENERALS[native_positions[row["earth"]]["deity"]]],
        "different_lesson_branches": mismatch([(row["lower"], row["upper"]) for row in lessons],
                                              [(row["lower"], row["upper"]) for row in original_lessons]),
        "different_lesson_generals": mismatch([row["general"] for row in lessons],
                                              [GENERALS[row["deity"]] for row in original_lessons]),
        "different_transmission_branches": mismatch([row["branch"] for row in transmissions],
                                                     [row["pillar_or_branch"][-1] for row in original_transmissions]),
        "different_transmission_generals": mismatch([row["general"] for row in transmissions],
                                                     [GENERALS[row["deity"]] for row in original_transmissions]),
        "different_transmission_hidden_stems": mismatch([row["hidden_stem"] for row in transmissions],
                                                        [row["pillar_or_branch"][:-1] or None for row in original_transmissions]),
    }


def native_check(original_method, native, lookup, clock_board, rules):
    day, hour, month = [lookup["pillars"][key] for key in ("day", "hour", "month")]
    base = dict(day_gz=day, hour_branch=hour[1], month_general=lookup["month_general"])
    if original_method == "daliuren":
        result = lr_comparison(clock_board, native)
        matches = []
        for noble_rule in ("liuren_daquan", "xingli_kaoyuan"):
            for day_night in ("day", "night"):
                chart = rules.ts.build("daliuren", dict(base, noble_rule=noble_rule, day_night=day_night, month_branch=month[1]))["chart"]
                comparison = lr_comparison(chart, native)
                if comparison["void_matches"] and not any(value for key, value in comparison.items() if key != "void_matches"):
                    matches.append({"noble_rule": noble_rule, "day_night": day_night})
        return {"uniform_rule_comparison": result, "matching_noble_settings_for_diagnosis_only": matches}
    chart = rules.ts.build("jinkoujue", dict(base, earth_branch=lookup["recorded_earth_branch"]))["chart"]
    human, noble, general, earth = chart["four_positions"]
    return {"using_recorded_month_general_and_earth_branch": {
        "human_stem": human["value"] == native["human_stem"],
        "noble_spirit": {"pillar": noble["stem"] + noble["value"], "name": noble["name"]} == native["noble_spirit"],
        "general_spirit": {"pillar": general["stem"] + general["value"], "name": general["name"]} == native["general_spirit"],
        "earth_branch": earth["value"] == native["earth_branch"],
        "used_line": chart["used_position"] == native["use_line"],
        "void_branches": chart["xunkong"] == native["void_branches"],
    }}


def build(args):
    exam = locate_exam(args.root)
    checkout, rules = load_rules(args.rules_root)
    require(version("lunar-python") == "1.4.8", "lunar-python==1.4.8 required")
    rows = {row["id"]: row for row in read(exam)}
    require(set(rows) == set(CASE_IDS), "Unexpected case set")
    counts = Counter()
    audit = {}
    for case_id in CASE_IDS:
        row = rows[case_id]
        lookup, native = row["chart_lookup"], row["native_chart"]
        pillars = [lookup["pillars"][key] for key in PILLARS]
        require(lookup["pillars"] == native["pillars"] and lookup["month_general"] == native["month_general"],
                f"{case_id}: inconsistent lookup and chart transcription")
        dt = datetime.fromisoformat(lookup["cast_local_time"])
        civil = dt.isoformat(timespec="seconds") + "+08:00"
        c = rules.ts.calendar({"civil_datetime": civil})
        q = rules.yq._calendar(civil)
        require(q["ganzhi"] == pillars and c["day_gz"] == pillars[2] and c["hour_branch"] == pillars[3][1],
                f"{case_id}: printed/calendar pillars or day boundary conflict")
        boards, omitted, leap = rules.generate({
            "four_pillars": pillars,
            "civil_datetime_as_printed": lookup["cast_local_time"],
            "lunar_month_day_as_printed": None,
        })
        require(set(boards) | set(omitted) == set(METHODS), f"{case_id}: incomplete method inventory")
        chart_only = {method: rules.redact_board(method, board) for method, board in boards.items()}
        for method in ("xiaoliuren", "meihua_time"):
            if leap:
                chart_only[method]["leap_month_rule"] = "沿用同名月份的月序数"
        payload = {"case_id": case_id, "cohort": CLOCK_COHORT, "charts": chart_only}
        data = styled(payload)
        counts.update(chart_only.keys())
        path = HERE / "charts" / f"{case_id}.json"
        put(path, data, args.check)
        yang = c["qi"] in ("冬至", "大寒", "雨水", "春分", "谷雨", "小满")
        taiyi_dun = "阳" if yang else "阴"
        if "taiyi" in boards:
            taiyi_check = boards["taiyi"]["source_check"]
        else:
            taiyi_check = rules.ts.build("taiyi", {"count_mode": "hourly", "day_gz": c["day_gz"],
                                                  "hour_branch": c["hour_branch"], "dun": taiyi_dun})["chart"]["source_check"]
        audit[case_id] = {
            "original_method": row["method"], "recorded_cast_minute": lookup["cast_local_time"],
            "source_cast_timezone": None, "source_cast_location": None,
            "utc_offset_hypothesis": "+08:00", "four_pillars_recorded_and_reproduced": pillars,
            "day_pillar_at_midnight_and_23h_boundaries_agrees": True,
            "previous_solar_term": q["term"], "previous_midterm": c["qi"],
            "lunar_year": c["lunar_year"], "lunar_year_branch": q["lunar_year_branch"],
            "lunar_month": c["lunar_month"], "lunar_day": c["lunar_day"], "lunar_leap_month": leap,
            "month_general_recorded": lookup["month_general"], "month_general_at_midterm": c["month_general"],
            "month_general_matches": lookup["month_general"] == c["month_general"],
            "native_clock_note": native.get("time_note"),
            "native_comparison": native_check(row["method"], native, lookup, boards["daliuren"], rules),
            "taiyi_dun": taiyi_dun, "taiyi_source_check": taiyi_check, "omitted": omitted,
            "chart_path": path.relative_to(HERE).as_posix(), "chart_sha256": digest(data),
        }
        if (dt.hour, dt.minute) == (22, 59):
            next_minute = (dt + timedelta(minutes=1)).isoformat(timespec="seconds") + "+08:00"
            after = rules.ts.calendar({"civil_datetime": next_minute})
            audit[case_id]["next_minute_boundary_diagnostic"] = {
                "civil_time": next_minute,
                "midnight_day_pillar": after["day_gz"],
                "23h_four_pillars": rules.yq._calendar(next_minute)["ganzhi"],
            }
    rule_files = ("sources/github_publication/time_new_normalized/build.py",
                  "sources/github_publication/time_transfers/export_normalized.py",
                  "chart_plugins/three_styles.py", "chart_plugins/yi_qimen.py")
    report = {
        "schema": "field16-time-v1", "strict_cases": [], "assumed_utc08_cases": CASE_IDS,
        "source_time_basis": "九宗公开首帖和主卷原盘有公历分钟及四柱。首帖未见明确采用的时区或起课地。论坛 GMT+8 仅作统一换算假设。",
        "method_counts": dict(counts),  "views": sum(counts.values()), "lunar_python_version": "1.4.8",
        "rule_versions": rules.LABEL, "rules_sha256": {name: digest((checkout / name).read_bytes()) for name in rule_files},
        "cases": audit,
    }
    put(HERE / "validation.json", styled(report), args.check)
    print(f"{len(CASE_IDS)} cases, {sum(counts.values())} charts, {counts['taiyi']} Taiyi; strict 0")


def put(path, raw, check):
    if check:
        require(path.read_bytes() == raw, f"Frozen file differs: {path.name}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


def verify_frozen():
    report = read(HERE / "validation.json")
    counts = Counter()
    for case_id, row in report["cases"].items():
        chart_path = HERE / row["chart_path"]
        require(digest(chart_path.read_bytes()) == row["chart_sha256"], f"Hash differs: {case_id}")
        packet = read(chart_path)
        require(set(packet) == {"case_id", "cohort", "charts"} and packet["case_id"] == case_id
                and packet["cohort"] == CLOCK_COHORT and set(packet["charts"]) == set(METHODS) - set(row["omitted"]),
                f"Chart payload differs: {case_id}")
        counts.update(packet["charts"].keys())
        require(all("://" not in styled(chart).decode("utf-8") for chart in packet["charts"].values()),
                f"Unexpected URL: {case_id}")
    require(dict(counts) == report["method_counts"] and sum(counts.values()) == report["views"], "Counts differ")
    print(f"{len(report['cases'])} frozen chart files checked, {report['views']} charts")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--rules-root", type=Path)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="recalculate and compare byte for byte")
    group.add_argument("--verify", action="store_true", help="verify frozen hashes without the rules checkout")
    group.add_argument("--case", choices=CASE_IDS, help="print chart-only JSON from a frozen file")
    parser.add_argument("--method", choices=METHODS)
    args = parser.parse_args()
    if args.method and not args.case:
        parser.error("--method requires --case")
    if args.case:
        packet = read(HERE / "charts" / f"{args.case}.json")
        if args.method:
            if args.method not in packet["charts"]:
                parser.error(f"{args.method} is unavailable for {args.case}")
            packet = {"case_id": args.case, "cohort": packet["cohort"],
                      "method": args.method, "chart": packet["charts"][args.method]}
        print(styled(packet).decode("utf-8"), end="")
    elif args.verify:
        verify_frozen()
    else:
        build(args)


if __name__ == "__main__":
    main()

