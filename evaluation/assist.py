"""给当前案例配齐预排盘与方法参考。模型端只接触冻结的单案资料。"""
from __future__ import annotations

import argparse
from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path

import bench
from paired import Paired
from shared_pillars import by_id as case_pillars

ROOT = Path(__file__).resolve().parent
EDITION = "assisted-1.2"
JP_MEANINGS = {
    "yizhan": "本卦与动爻沿用所选参与者的事前记录，之卦是动爻变化后的卦。卦辞与爻辞供逐项查看。",
    "xiaochengtu": "各宫列地盘和天盘卦，正推路径依本盘排列。中宫依本版规则留空。",
    "meihua_single": "以原卦的唯一动爻定体用，盘面附互卦、变卦和五行关系。跨节令的案例保留可行月份。",
    "yilin": "用本卦定位篇、以之卦定位栏，取该位置校录的林辞。"
}


@lru_cache(maxsize=1)
def editions():
    sources = {}
    for index_name in ("editions.json", "supplements.json"):
        for spec in bench.read(ROOT / index_name)["editions"]:
            directory = (ROOT / spec["root"]).resolve()
            bench.check(directory.is_relative_to(ROOT), "分卷路径越界")
            edition = bench.Edition(directory)
            bench.check(edition.sha256 == spec["manifest_sha256"], "分卷摘要不符")
            for case in edition.index:
                bench.check(case not in sources, "不同分卷出现相同案号")
                sources[case] = edition
    return sources


def japanese_view(case, method):
    from jp_views.query import get_paper, load_case
    paper = get_paper(load_case(method, case), "source")
    return paper, {"规则与字段": JP_MEANINGS[method]}


def case_material(case, method, order="primary"):
    """从公开清单取单案。跨术数仅使用登记过的同案盘。"""
    bench.check(isinstance(case, str) and bench.ID.fullmatch(case), "案号格式错误")
    edition = editions().get(case)
    bench.check(edition is not None, "案号没有登记")
    original = edition.index[case]["method"]

    if method in ("western_15", "islamic_16"):
        bench.check(original == "is.raml", "此案例没有登记所选地占派生盘")
        from geomancy_pairs.run import checked_view, TITLES

        registry = bench.read(ROOT / "geomancy_pairs/manifest.json")
        native = checked_view(edition, registry, case, method, order)
        return native, {
            "盘式": TITLES[method],
            "构盘": native["chart"]["construction"],
            "字段": "mothers_top_down 为从上至下的四母点形，figures 按当前传承的固定盘序列出各图。",
        }

    bench.check(order == "primary", "此方法没有登记独立的换序版单案辅助；请使用 primary")
    if original == "western_horary" and method == "jyotish_prashna":
        from prashna_pairs import CASES, case_material as prashna_material

        if case in CASES:
            return prashna_material(case)

        from horary_prashna_v17 import LAYERS, case_material as registered_prashna

        forum_sources = {ROOT / LAYERS[layer] for layer in ("forum_prospective", "forum_retrospective")}
        bench.check(edition.root in forum_sources, "当前案没有登记常用印度卜问视图")
        return registered_prashna(case)

    native_event_methods = ("daliuren_recorded", "western_horary", "is.raml")
    if original in native_event_methods or method in native_event_methods:
        bench.check(method == original, "该原生盘方法与当前案例不符")

    if original == "yizhan_recorded":
        if method in JP_MEANINGS:
            return japanese_view(case, method)
        bench.check(method == original, "这次射覆没有登记该方法的盘")
        unit = edition.paper(case)
        details = {"规则与字段": JP_MEANINGS["yizhan"], "预排周易盘": japanese_view(case, "yizhan")[0]["chart"]}
        return unit, details

    if original == method:
        unit = edition.paper(case)
    else:
        paired = Paired(method)
        bench.check(case in paired.index, "此案缺少该方法的起盘资料")
        unit = paired.paper(case)

    if method == "is.raml":
        from method_support.west_african_geomancy import explain_unit
        return unit, explain_unit(unit)

    if method in ("tarot", "petit_lenormand", "oracle_cards"):
        from reference_cards import recorded_forum
        if edition.manifest["edition"] in recorded_forum.EDITIONS:
            return unit, recorded_forum.explain_unit(unit)
        from reference_cards import explain_unit
        return unit, explain_unit(unit)

    if method == "runes" and edition.manifest["edition"] in {"practice-first-three", "rune-followup-after-v17-1"}:
        from method_support.recorded_runes import explain_unit
        return unit, explain_unit(unit)

    if method in ("runes", "western_horary"):
        from method_support.world_charts import explain_unit
        return unit, explain_unit(unit)

    from method_support.event_family import explain_unit
    reference = explain_unit(unit, method, case, topic="all")
    # The event guide also serves standalone callers. The complete single-case paper already
    # carries these original records, including the wrapper used by some early six-line charts.
    for field in ("chart", "casting", "calendar"):
        if field in unit:
            reference["facts"].pop(field, None)
    return unit, reference


class CaseSession:
    """组织者绑定案号与方法。提交给受试的查询函数只接受字段路径。"""

    def __init__(self, case, method, order="primary"):
        paper, reference = case_material(case, method, order)
        packet = {"reference_edition": EDITION, "case_id": case, "method": method,
                  "form": paper["form"], "chart": paper["chart"], "reference": reference}
        for field in ("calendar", "casting"):
            if field in paper:
                packet[field] = paper[field]
        if case in bench.read(ROOT / "components/coverage.json")["included_event_ids"]:
            packet["ten_gods"] = case_pillars(case)["chart"]
        bench.public_only(packet)
        self._packet = packet
        self.sha256 = bench.digest(packet)

    def paper(self):
        return deepcopy(self._packet)

    def lookup(self, path):
        bench.check(isinstance(path, list) and all(type(part) in (str, int) for part in path),
                    "路径须为由键名或整数下标组成的列表")
        value = self._packet
        for part in path:
            if isinstance(value, list):
                bench.check(type(part) is int and 0 <= part < len(value), "数组下标越界")
            else:
                bench.check(isinstance(value, dict) and type(part) is str and part in value,
                            "当前题包没有该字段")
            value = value[part]
        return deepcopy(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for command in ("paper", "lookup", "digest"):
        cmd = sub.add_parser(command)
        cmd.add_argument("--method", required=True, help="原盘方法或本案登记的同案方法，包括 western_15、islamic_16、jyotish_prashna")
        cmd.add_argument("--case", required=True)
        cmd.add_argument("--order", choices=("primary", "rotated"), default="primary")
        if command == "lookup":
            cmd.add_argument("path", help='JSON 字段路径，例如 ["ten_gods","pillars",0]')
    args = parser.parse_args()
    session = CaseSession(args.case, args.method, args.order)
    if args.action == "paper":
        result = session.paper()
    elif args.action == "lookup":
        result = session.lookup(json.loads(args.path))
    else:
        result = {"case_id": args.case, "method": args.method, "paper_sha256": session.sha256}
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
