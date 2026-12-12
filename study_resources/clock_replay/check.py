"""Reproduce released observations without access to private rules or answer files."""
from collections import Counter
from datetime import datetime
from importlib.metadata import version
from pathlib import Path
import argparse
import json
from plates import build, ROOT, taiyi, lr

RELEASE = ROOT / "field_round17"


def read(path):
    return json.loads(path.read_bytes())


def check(ok, message):
    if not ok:
        raise ValueError(message)


def as_civil(value):
    dt = datetime.fromisoformat(value)
    check(dt.tzinfo is None, "Clock already has an explicit zone")
    return dt.isoformat(timespec="seconds") + "+08:00"


def previous():
    directory = ROOT / "field_round16"
    previous = read(directory / "time/validation.json")["cases"]
    counts = Counter()
    for row in read(directory / "liuren/exam.json"):
        case = row["id"]
        native = row["native_chart"]
        earth = native.get("earth_branch")
        civil = as_civil(row["chart_lookup"]["cast_local_time"])
        result = build(civil, earth, native["month_general"] if earth else None)
        charts = result["charts"]
        check(result["taiyi_check"] == previous[case]["taiyi_source_check"], "Different collation")
        if earth:
            jk = charts.pop("jinkoujue")
            human, noble, general, ground = jk["four_positions"]
            check(human["value"] == native["human_stem"] and ground["value"] == earth and
                  jk["xunkong"] == native["void_branches"] and jk["used_position"] == native["use_line"],
                  f"Four-position chart differs: {case}")
            for target, name in [(noble, "noble_spirit"), (general, "general_spirit")]:
                check(native[name] == {"name": target["name"], "pillar": target["stem"] + target["value"]},
                      f"Spirit differs: {case}")
            counts["jinkoujue"] += 1
        expected = read(directory / "time/charts" / (case + ".json"))
        check(charts == expected["charts"], "Reconstruction mismatch: " + case)
        counts.update(charts.keys())
    check(sum(counts.values()) == 46 and counts["jinkoujue"] == 3, "Wrong chart count")
    return counts


def rebuild():
    rows = read(RELEASE / "qimen.json")
    result = {}
    for row in rows:
        chart = row["chart"]
        case = row["case_id"]
        outputs = build(as_civil(chart["公历时刻"]))
        check(outputs["pillars"] == [chart["四柱"][k] for k in "年月日时"], "Clock conflict: " + case)
        check(sorted(r["宫数"] for r in chart["九宫"]) == list(range(1, 10)), "Missing palace")
        computed = outputs["charts"]["qimen_time"]
        outputs.update(original_school=chart.get("起局法"), original_ju=chart["局数"],
                       same_bureau_number=computed["ju"] == chart["局数"],
                       clock_role="announced_event" if case == "F17Q002" else "recorded_chart")
        result[case] = outputs
    check(len(result) == 14 and {c for c, v in result.items() if not v["same_bureau_number"]} ==
          {"F17Q003", "F17Q004"}, "Unexpected bureau numbers")
    return result


def boundaries():
    counts = Counter()
    for qi in ("冬至", "夏至"):
        for offset in range(72):
            result = taiyi(lr.DAYS[offset // 12], lr.BRANCHES[offset % 12], qi)
            check(result["bureau"] == offset + 1, "Bureau changed")
            blocked = result["source_check"]["formal_core_chart_blocked"]
            check(("sky_eye" in result) != blocked, "Incomplete source used for an eligible chart")
            counts[blocked] += 1
    check(counts == {False: 76, True: 68}, "Collation coverage changed")
    for args in [("2026-05-02T10:00:00",), ("2026-05-02T23:01:00+08:00",),
                 ("2026-05-02T10:00:00+08:00", "子", None)]:
        try:
            build(*args)
        except ValueError:
            continue
        raise ValueError("Invalid time or missing earth-branch input accepted")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    check(version("lunar-python") == "1.4.8", "Use the chart_plugins environment")
    boundaries()
    counts = previous()
    rows = rebuild()
    path = RELEASE / "clock.json"
    if args.freeze:
        with path.open("xb") as file:
            file.write((json.dumps(rows, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode())
    check(rows == read(path), "Published structured time panels differ")
    print("Field 16", dict(counts), "Field 17", dict(Counter(m for row in rows.values() for m in row["charts"])))
