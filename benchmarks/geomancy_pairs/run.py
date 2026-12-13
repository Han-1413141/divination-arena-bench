"""从同一宗西非地占原问的四母构造指定传承的预排盘。"""

import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import bench
import chart
from order_check import rotated_question


SOURCE = ROOT / "supplements/west-african-geomancy"
SOURCE_SHA = "a9fe94d1aabf316bbb3e3ee21d43286b91384281b0bbfafe9446a55081c4d220"
TITLES = {"western_15": "西方地占十五图盾盘", "islamic_16": "伊斯兰地占十六图（刊行图 1）"}


def source_edition():
    source = bench.Edition(SOURCE)
    bench.check(source.sha256 == SOURCE_SHA, "原始题包与冻结来源不符")
    return source


def paper(source, case_id, profile, order="primary"):
    bench.check(profile in TITLES and order in ("primary", "rotated"), "未知读盘条件或选项顺序")
    original = source.paper(case_id)
    mothers = [house["marks"] for house in original["chart"]["houses"][:4]]
    form = deepcopy(original["form"])
    if "西非地占盘" in form.get("instructions", ""):
        form["instructions"] = form["instructions"].replace("西非地占盘", TITLES[profile])
    if order == "rotated":
        for question in form["questions"]:
            if question.get("options"):
                variant = rotated_question(source, case_id, question["id"])["paper"]
                question["options"] = next(q["options"] for q in variant["form"]["questions"] if q["id"] == question["id"])
    if profile == "western_15":
        disk = chart.build("geomantic_shield", {"mothers": mothers}, provider="method_support.world_charts")
        figures = disk["result"]["chart"]["figures"]
        glossary = bench.read(HERE / "western_figures.json")["figures"]
        for figure in figures:
            entry = glossary[figure["dot_rows"]]
            bench.check(figure["name"].lower() == entry["latin_name"].lower(), "十六图图名字义与盘位不符")
            figure["chinese_name"] = entry["chinese_name"]
            figure["meaning"] = entry["gloss_zh"]
            figure["attribution"] = entry["attribution_zh"]
        definition = "母序依次为一至四。四女分别从各母的顶行至底行横读。两图同位点数相加，奇数归一、偶数归二。"
    else:
        inputs = [[int(mark) for mark in mother] for mother in mothers]
        figures = chart.build("is.raml", {"mothers": inputs})["result"]["figures"]
        names = bench.read(HERE / "arabic_zanati_1952_by_marks.json")["figures"]
        comparative = {row["code_4_top_to_bottom"]: row["ar_printed_readings"]
                       for row in bench.read(HERE / "tannery_1920.json")["rows"]}
        for figure in figures:
            code = "".join(map(str, figure["marks"]))
            entry = names[code]
            figure["names_in_1920_comparative_table"] = comparative[code]
            figure["name_comparison_1952"] = {"unambiguous_name": entry["single_supported_name"],
                                             "readings": [{"name": c["name_ar"], "printed_pages": c["observed_pages"]}
                                                          for c in entry["candidates"]]}
        definition = ("四母从第一至第四输入，每图从顶到底读点。第五图取第四至第一母的底行，其后依次向上取行。"
                      "图十六合第一图与第十五图。图名对照分列 1920 年学术比较表和 1952 年开罗刊本。"
                      "后者各页有分歧时列候选，唯一图名留空。")
    return {"case_id": case_id, "profile": profile, "tradition": TITLES[profile], "form": form,
            "chart": {"mothers_top_down": mothers, "construction": definition, "figures": figures}}


def register(source):
    profiles = {}
    event_groups = bench.read(ROOT / "forms/supplement_clusters.json")
    source_blocks = bench.read(ROOT / "forms/v15_source_blocks.json")["blocks"]
    associations = {
        case_id: {"event_group": event_groups[case_id], "source_blocks": sorted(
            group for group, members in source_blocks.items() if case_id in members)}
        for case_id in source.index
    }
    for profile, label in TITLES.items():
        cases = {}
        for case_id, record in source.index.items():
            view = paper(source, case_id, profile)
            rotated = paper(source, case_id, profile, "rotated")
            cases[case_id] = {"original_case_sha256": record["sha256"], "qids": record["qids"],
                              "paper_sha256": bench.digest(view), "rotated_sha256": bench.digest(rotated)}
        profiles[profile] = {"title": label, "cases": cases, "score_items": sum(len(v["qids"]) for v in cases.values())}
    return {"version": "1.0", "original_manifest_sha256": source.sha256,
            "distinct_source_events": len({row["event_group"] for row in associations.values()}),
            "source_associations": associations, "profiles": profiles, "historical_readers_observed_using_these_profiles": 0}


def checksum_field(order):
    return "paper_sha256" if order == "primary" else "rotated_sha256"


def checked_view(source, registry, case_id, profile, order="primary"):
    entries = registry["profiles"][profile]["cases"]
    bench.check(case_id in entries, "案号不在本次配对卷")
    result = paper(source, case_id, profile, order)
    bench.check(bench.digest(result) == entries[case_id][checksum_field(order)], "派生题面与已发表摘要不符")
    return result


def score(source, registry, profile, args):
    bench.check(register(source) == registry, "计分前校验未通过")
    binding = bench.digest(registry["profiles"][profile])
    submission = bench.read(args.answers)
    bench.check(submission.get("profile") == profile and submission.get("profile_sha256") == binding and
                submission.get("order") == args.order, "答卷的读盘或选项顺序条件不符")
    for case_id, row in submission["cases"].items():
        expected = registry["profiles"][profile]["cases"].get(case_id)
        bench.check(expected and isinstance(row, dict) and row.get("paper_sha256") == expected[checksum_field(args.order)],
                    "单案答卷未绑定当时使用的盘面")
    decisions = None
    if args.decisions:
        decisions = bench.read(args.decisions)
        bench.check(decisions.get("profile") == profile and decisions.get("profile_sha256") == binding and
                    decisions.get("order") == args.order, "盲审条件不符")
    native = {"manifest_sha256": source.sha256, "cases": submission["cases"]}
    key = bench.read(args.key)
    nonce = (args.nonce or args.key.with_name("scorebook_nonce.bin")).read_bytes()
    references = bench.read(ROOT / "forms/extended_scorebook_commitments.json")["editions"].values()
    commitments = {row["commitment"] for row in references if row["manifest_sha256"] == source.sha256}
    payload = json.dumps(key, ensure_ascii=False, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    bench.check(len(nonce) == 32 and commitments == {bench.bytes_hash(nonce + bytes(1) + payload)}, "隔离评分册与公开承诺不符")
    graded = bench.score(source, native, key, decisions, method="is.raml")
    return {"profile": profile, "profile_sha256": binding, "order": args.order, "original_manifest_sha256": source.sha256,
            "score": graded["by_method"]["is.raml"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("manifest")
    commands.add_parser("verify")
    for name in ("paper", "lookup", "decode", "score"):
        command = commands.add_parser(name)
        command.add_argument("--profile", choices=TITLES, required=True)
        command.add_argument("--order", choices=("primary", "rotated"), default="primary")
        if name == "score":
            command.add_argument("--key", required=True, type=Path)
            command.add_argument("--nonce", type=Path, help="默认使用评分册同目录的 scorebook_nonce.bin")
            command.add_argument("--answers", required=True, type=Path)
            command.add_argument("--decisions", type=Path)
        else:
            command.add_argument("--case", required=True)
        if name == "lookup":
            command.add_argument("--position", type=int, required=True)
        if name == "decode":
            command.add_argument("--question", required=True)
            command.add_argument("--label", required=True)
    args = parser.parse_args()
    source = source_edition()
    if args.command == "manifest":
        result = register(source)
    else:
        registry = bench.read(HERE / "manifest.json")
        bench.check(registry["original_manifest_sha256"] == source.sha256, "配对清单来源不一致")
        if args.command == "verify":
            bench.check(register(source) == registry, "派生盘与冻结清单不符")
            result = {"distinct_events": len(source.index), "profiles": {
                k: {"score_items": v["score_items"], "profile_sha256": bench.digest(v)}
                for k, v in registry["profiles"].items()}}
        elif args.command == "score":
            result = score(source, registry, args.profile, args)
        else:
            view = checked_view(source, registry, args.case, args.profile, args.order)
            if args.command == "paper":
                result = view
            elif args.command == "decode":
                options = next((q.get("options", []) for q in view["form"]["questions"] if q["id"] == args.question), [])
                bench.check(len(args.label) == 1 and "A" <= args.label <= "Z" and
                            ord(args.label) - ord("A") < len(options), "所选问题或选项字母无效")
                result = {"content": options[ord(args.label) - ord("A")], "paper_sha256": bench.digest(view)}
            else:
                figures = view["chart"]["figures"]
                bench.check(1 <= args.position <= len(figures), "位置不在该盘范围内")
                result = figures[args.position - 1]
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
