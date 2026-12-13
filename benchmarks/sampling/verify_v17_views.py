"""以当前公开原案验证普通查盘、两种地占顺序与同案抽取。收齐旧发行包时验证历版冻结卷。"""

from __future__ import annotations
import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import assist
import bench
from geomancy_pairs.run import checked_view, source_edition
from public_bank import register, data, need
from sampler import audit, plan_pool, select, write_new


def check_astroland(bank):
    from method_support import native_horary

    strata = {
        "ordinary_horary_prospective_migrated_forum": 2,
        "ordinary_horary_retrospective_withheld_outcome": 5,
    }
    reported = {}
    for level, expected in strata.items():
        cases = [
            case
            for case in bank["cases"].values()
            if case["base_method"] == "western_horary"
            and case["views"]["western_horary"]["evidence"] == level
        ]
        need(len(cases) == expected, "Astroland 来源层数目不符 " + level)
        _, capacity = plan_pool(bank, {"western_horary"}, {level}, set(), "original")
        need(capacity["case_packets"] == expected, "此层被逐案删减或串入其他来源 " + level)
        draw = select(bank, expected, {"western_horary"}, {level}, set(), "original", {}, "horary-v17")
        need(
            {row["case"] for row in draw["cases"]} == {case["id"] for case in cases},
            "分层出卷内容或数量不符",
        )
        systems = {"Regiomontanus", "Placidus", "EqualAsc"}
        for case in cases:
            cid = case["id"]
            session = assist.CaseSession(cid, "western_horary")
            unit = session.paper()
            need(set(session.lookup(["chart", "分宫"])) == systems, "分宫不完整")
            precision = session.lookup(["chart", "时间地点精度与落宫"])
            need(precision["格点数"] == 27, "起盘精度的时空试算表未随题提供")
            need(
                set(session.lookup(["reference", "分宫与落宫"])) == systems, "当前案查盘说明漏宫制"
            )
            for name in systems:
                house = native_horary.lookup(unit, "houses", name + ":7")
                reference = session.lookup(["reference", "分宫与落宫", name, "7"])
                need(
                    house == reference
                    and house["宫头"] == session.lookup(["chart", "分宫", name, "宫头", "7"]),
                    "查询结果与当前冻结星盘不符",
                )
            indian_session = assist.CaseSession(cid, "jyotish_prashna")
            need(indian_session.lookup(["form"]) == unit["form"], "印度派生盘改写了原判定题")
            branches = indian_session.lookup(["chart", "site_time_sensitivity", "configurations"])
            need(
                sum(len(item["grid_points"]) for item in branches) == 27,
                "原案印度盘缺少时地分支",
            )
        reported[level] = {
            "case_packets": len(cases),
            "scored_slots": capacity["total_slot_capacity"],
            "paper_sha256": draw["paper_sha256"],
            "sampling_blocks": capacity["sampling_blocks"],
            "house_systems": sorted(systems),
        }
    role_file = data(ROOT / "forms/v17_horary_source_roles.json")
    members = role_file["cross_stratum_exclusion_blocks"]["HW-V17-F2"]
    need(len(members) == 4, "两层共同的发帖人原有四案")
    _, separate = plan_pool(bank, {"western_horary"}, set(), {members[0]}, "original")
    need(
        set(members) <= set(separate["excluded_packets_after_group_expansion"]),
        "给出既发单案后，同一发帖者在另一证据层仍能被抽到",
    )
    prospective = sorted(
        row["id"] for row in bank["cases"].values()
        if row["views"][row["base_method"]]["evidence"] == "ordinary_horary_prospective_migrated_forum"
    )
    _, remainder = plan_pool(
        bank, {"western_horary"}, {"ordinary_horary_retrospective_withheld_outcome"},
        set(prospective), "original",
    )
    need(remainder["case_packets"] == 3, "去除事前已用发帖人后尚余三宗封题事件")
    reported["cross_stratum_holder_exclusion"] = {
        "retrospective_cases_after_excluding_prospective_paper": remainder["case_packets"],
        "thread_opener_group": "HW-V17-F2",
        "excluded_case_ids_for_one_previously_used_case": sorted(members),
    }
    archive = data(ROOT / "archives/western-horary-retrospective/manifest.json")
    archive_ids = {case["id"] for case in archive["cases"]}
    need(len(archive_ids) == 12 and archive_ids.isdisjoint(bank["cases"]), "档案混入常规出卷目录")
    reported["archive_cases_outside_sampler"] = len(archive_ids)
    from horary_archive import make_paper

    archive_paper = make_paper("archive-12")
    need(
        {r["case"] for r in archive_paper["cases"]} == archive_ids
        and not archive_paper["included_in_regular_or_champion_denominator"],
        "档案专卷的判分分母或案例不符",
    )
    for cid in archive_ids:
        try:
            assist.CaseSession(cid, "jyotish_prashna")
        except ValueError:
            continue
        raise AssertionError("后见档案进入常规查盘")
    reported["archive_prashna_paper"] = archive_paper["paper_sha256"]
    reported["forum_prashna_views_checked"] = sum(strata.values())
    return reported


def run(historical_roots):
    paper = data(HERE / "v17_profile_example.json")
    bank = register(ROOT, extra_views=["geomancy", "prashna"])
    replay = audit(bank, paper)
    raw = register(ROOT)
    _, cap = plan_pool(bank, set(), set(), set(), "both")
    _, base = plan_pool(raw, set(), set(), set(), "both")
    for field in ["total_slot_capacity", "case_packets", "event_clusters", "sampling_blocks"]:
        need(base[field] == cap[field], "派生盘改变原题容量 " + field)
    from derived_methods import FORUM_LEVELS

    for layer, expected in (("forum_prospective", 2), ("forum_retrospective", 5)):
        draw = select(
            bank, expected, {"jyotish_prashna"}, {FORUM_LEVELS[layer]}, set(), "derived", {}, "indic-v17",
        )
        need(
            all(r["derived"] and r["source_method"] == "western_horary" for r in draw["cases"])
            and draw["count"]["independent_event_clusters"] == expected,
            "印度问盘分层抽卷与原事件不符",
        )
    registry = bench.read(ROOT / "geomancy_pairs/manifest.json")
    source = source_edition()
    budget = {}
    actual_order_checks = 0
    checked_geo_packets = 0
    for method, size in [("western_15", 15), ("islamic_16", 16)]:
        scored = 0
        for cid, row in registry["profiles"][method]["cases"].items():
            for order, digest_field in [("primary", "paper_sha256"), ("rotated", "rotated_sha256")]:
                reference = checked_view(source, registry, cid, method, order)
                session = assist.CaseSession(cid, method, order)
                need(bench.digest(reference) == row[digest_field], "原配对清单摘要不符")
                need(
                    session.lookup(["chart"]) == reference["chart"]
                    and session.lookup(["form"]) == reference["form"],
                    "查案与配对题面不符",
                )
                need(len(session.lookup(["chart", "figures"])) == size, "图位数不符")
                if order == "primary":
                    frozen = data(ROOT / bank["cases"][cid]["views"][method]["path"])
                    need(frozen == reference, "可抽取题包与单案辅助信息不一致")
                for q in reference["form"]["questions"]:
                    options = q.get("options", [])
                    for index, content in enumerate(options):
                        need(
                            bench.content(chr(65 + index), q) == bench.normalize(content),
                            "换序后内容不能正确解码",
                        )
                        actual_order_checks += 1
                checked_geo_packets += 1
            scored += len(row["qids"])
        budget[method] = scored
    additions = data(ROOT / "forms/v17_source_blocks.json")["blocks"]
    new_case = "RWCE2130AFE1E3"
    source_group = next(members for members in additions.values() if new_case in members)
    _, without_new = plan_pool(bank, set(), set(), {new_case}, "both")
    need(
        set(source_group).issubset(without_new["excluded_packets_after_group_expansion"]),
        "新六爻来源组被拆分",
    )
    new_case_views = sorted(bank["cases"][new_case]["views"])
    need("liuyao" in new_case_views and len(new_case_views) >= 5, "新增案尚未登记原盘及四种视图")
    prashna_ids = []
    for row in data(ROOT / "prashna_pairs/manifest.json")["pairs"]:
        cid = row["event_id"]
        session = assist.CaseSession(cid, "jyotish_prashna")
        source_packet = data(ROOT / bank["cases"][cid]["views"]["jyotish_prashna"]["path"])
        need(
            session.lookup(["chart"]) == source_packet["chart"]
            and session.lookup(["form"]) == source_packet["form"],
            "印度预排盘与同案摘要不符",
        )
        prashna_ids.append(cid)
    need(
        len({r["case"] for r in paper["cases"]}) == len(paper["cases"])
        and all(r["derived"] and r["evidence"] == "derived_same_event" for r in paper["cases"]),
        "同一案例重复使用视图",
    )
    need(
        not any("champion" in k or "human_score" in k for r in paper["cases"] for k in r),
        "派生试卷不应携带人类得分",
    )
    proof = {}
    for token, dirname in historical_roots.items():
        files = {
            "1.3": ["real100.json"],
            "1.4": ["v14_loading_example.json", "prashna_example.json"],
            "1.5": ["v15_loading_example.json"],
            "1.6": ["v16_loading_example.json"],
        }[token]
        for name in files:
            invocation = [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(HERE / "sampler.py"),
                "verify",
                "--root",
                str(dirname),
                "--paper",
                str(HERE / name),
            ]
            result = subprocess.run(
                invocation,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf8",
                check=True,
            )
            proof[name] = json.loads(result.stdout)["paper_sha256"]
    return {
        "release": bank["version"],
        "astroland_evidence_groups": check_astroland(raw),
        "new_liuyao_case": new_case,
        "new_liuyao_identified_views": new_case_views,
        "v17_source_group_size": len(source_group),
        "derived_example": replay,
        "six_original_geomancy_events": len(source.index),
        "geomancy_score_items_per_profile": budget,
        "geomancy_assisted_ordered_views_verified": checked_geo_packets,
        "option_label_content_checks": actual_order_checks,
        "prashna_source_event_ids": prashna_ids,
        "no_score_from_historical_reader_transferred": True,
        "extra_independent_scored_items": 0,
        "original_scored_item_capacity": base["total_slot_capacity"],
        "historical_papers_verified": proof,
        "provider_requests": 0,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    for version in ("1.3", "1.4", "1.5", "1.6"):
        parser.add_argument("--v" + version.replace(".", ""), type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    paths = {
        v: h
        for v in ("1.3", "1.4", "1.5", "1.6")
        if (h := getattr(args, "v" + v.replace(".", ""))) is not None
    }
    result = run(paths)
    if args.out:
        write_new(args.out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
