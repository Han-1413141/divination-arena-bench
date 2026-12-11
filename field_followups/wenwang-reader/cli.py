"""离线显示同一匿名案例的原记、纳甲重排及逐爻差异。"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLIC_DATA = ("case.json", "reported.json", "derived.json", "comparison.json")


def read(name):
    return json.loads((HERE / name).read_bytes())


def emit(value):
    print(json.dumps(value, ensure_ascii=False, indent=2))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_panel(view):
    if view == "reported":
        return read("reported.json")
    if view == "derived":
        return read("derived.json")
    return read("comparison.json")


def paper(view):
    case = read("case.json")
    return {
        "case": case["case"], "context": case["context"], "question": case["question"],
        "draws": case["draws"], "view": view, "chart": read_panel(view),
    }


def line(position):
    return {
        "position": position,
        "reported": read("reported.json")["recorded_lines_bottom_up"][position - 1],
        "derived": read("derived.json")["plate"]["lines"][position - 1],
    }


def verify():
    manifest = read("manifest.json")
    for name in PUBLIC_DATA:
        require(digest(HERE / name) == manifest["payloads"][name], f"{name} 摘要不符")
    record, original, calculated, comparison = [read(name) for name in PUBLIC_DATA]
    chart = calculated["plate"]
    require(record["case"] == comparison["case"] == "X60469722E4", "同案编号不符")
    require(len(record["draws"]) == 1 and len(record["question"]["options"]) == 2, "题面结构异常")
    require(record["draws"][0] == {"side":"本例","base_hex":"中孚","changed_hex":"涣","moving_lines":[1]}, "原卦不同")
    require(original["hexagram"] == {"base":61,"moving_from_bottom":[1],"changed":59}, "原读者卦不同")
    require(chart["base"]["name"] == "中孚" and chart["changed"]["name"] == "涣" and chart["moving_positions"] == [1], "重排本卦、之卦或动爻不同")
    require(original["day_pillar_used_by_reader"] == chart["input"]["day_ganzhi"] == "丁未", "取日不同")
    require(original["date_used_by_reader"] == calculated["date"] == "2018-09-12", "日期不同")
    require(all(original[k] is None for k in ["cast_date_confirmed","cast_clock_time","cast_place","month_pillar_specified_by_reader"]), "原记的缺失字段被填入")
    require(chart["input"]["hour"] is None and chart["calendar"]["hour_ganzhi"] is None, "时柱须留空")
    require(chart["input"]["month_ganzhi"] == "辛酉", "月柱不同")
    orig_parent = [r["position"] for r in original["recorded_lines_bottom_up"] if r["kin"] == "父母"]
    calc_parent = [r["position"] for r in chart["lines"] if r["kin"] == "父母"]
    require(orig_parent == [1,6] and calc_parent == [1,5], "父母爻原记或规则不同")
    require(line(6)["derived"]["kin"] == "官鬼", "上爻分歧丢失")
    require(original["other_stated_attributes"]["self_line"] == {"branch":"未","element":"土","line_number":None}, "原记世爻不同")
    require(chart["base"]["shi"] == 4 and line(4)["derived"]["branch"] == "未", "重排世爻不同")
    require(comparison["additional_events"] == comparison["additional_scored_items"] == 0 and not comparison["historical_full_chart_available"], "计数或历史盘身份不符")
    require(paper("reported")["question"] == paper("derived")["question"] == record["question"], "题面未配对")
    return {"data_files_verified": len(PUBLIC_DATA), "same_question": True, "line_checks_passed": True}


def rebuild(repo):
    import importlib.util
    from importlib.metadata import version
    from lunar_python import Solar

    evidence = read("derived.json")
    code = repo / evidence["engine"]
    require(digest(code) == evidence["engine_sha256"], "纳甲程序版本不同")
    require("lunar-python " + version("lunar-python") == evidence["calendar_library"], "历法程序版本不同")
    spec = importlib.util.spec_from_file_location("verified_najia", code)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    year, month, day = map(int, evidence["date"].split("-"))
    lunar = Solar.fromYmd(year, month, day).getLunar()
    for field, period in [("previous_jie", lunar.getPrevJie()), ("next_jie", lunar.getNextJie())]:
        require(evidence[field] == [period.getName(), period.getSolar().toYmd()], "节令日期不同")
    draw = read("case.json")["draws"][0]
    chart = module.plate(draw["base_hex"], draw["changed_hex"], lunar.getMonthInGanZhiExact(),
                         lunar.getDayInGanZhi(), year=lunar.getYearInGanZhiExact())
    require(chart == evidence["plate"], "整盘未能复现")
    paired = repo / "community_cases/raw/cases" / (read("case.json")["case"] + ".json")
    if paired.is_file():
        require(digest(paired) == digest(HERE / "case.json"), "发行题面原件摘要不同")
    return {"full_chart_reproduced":True,"paired_form_compared":paired.is_file(),"calendar_library":evidence["calendar_library"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="command", required=True)
    show = actions.add_parser("paper", help="输出同一个问题和指定盘面")
    show.add_argument("view", choices=["reported","derived"])
    lookup = actions.add_parser("lookup", help="查看指定资料或上下两侧的同一爻")
    lookup.add_argument("view", choices=["reported","derived","comparison","calendar","line"])
    lookup.add_argument("position", nargs="?", type=int, choices=range(1, 7))
    check = actions.add_parser("verify", help="核对数据摘要、同案字段和原记分歧")
    check.add_argument("--rebuild-repo", type=Path, help="从仓库目录加载已固定摘要的纳甲程序并独立重排")
    args = parser.parse_args()
    if args.command == "paper":
        emit(paper(args.view))
    elif args.command == "lookup":
        if (args.view == "line") != (args.position is not None):
            parser.error("仅 line 查询需要 1 至 6 的爻位")
        if args.view == "line":
            emit(line(args.position))
        elif args.view == "calendar":
            emit(read("derived.json")["plate"]["calendar"])
        else:
            emit(read_panel(args.view))
    else:
        checks = verify()
        if args.rebuild_repo:
            checks.update(rebuild(args.rebuild_repo.resolve()))
        emit(checks)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
