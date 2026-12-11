"""在同一答手和关联事件整组保留的条件下，复现卢恩问事卷与历年冻结卷。"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from public_bank import data, digest, need, register
from sampler import audit, plan_pool, write_new


HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EDITION = "supplements/runes-followup"
LEVEL = "ordinary_rune_followup_directional"
OLD_PAPERS = {
    "v13": ("real100.json",),
    "v14": ("v14_loading_example.json", "prashna_example.json"),
    "v15": ("v15_loading_example.json",),
    "v16": ("v16_loading_example.json",),
    "v17": ("v17_profile_example.json",),
}


def replay_historical(directories):
    proofs = {}
    for version, directory in directories.items():
        for filename in OLD_PAPERS[version]:
            packet = HERE / filename
            # v1.3 题库先于跨版本出卷器发布；历史百题示例随之后的版本公开。
            published = directory / "sampling" / filename
            if not published.exists() and "v17" in directories:
                published = directories["v17"] / "sampling" / filename
            if published.exists():
                need(packet.read_bytes() == published.read_bytes(), "历史示例文件与公开 tag 不符 " + filename)
            process = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(HERE / "sampler.py"),
                 "verify", "--root", str(directory), "--paper", str(packet)],
                capture_output=True, text=True, encoding="utf8", check=True,
            )
            proofs[filename] = json.loads(process.stdout)["paper_sha256"]
    # v1.7 为十二宗独立档案发布了另一式试卷。此卷与常规题目分开核对。
    if "v17" in directories:
        name = "v17_horary_archive_example.json"
        packet = HERE / name
        need(packet.read_bytes() == (directories["v17"] / "sampling" / name).read_bytes(),
             "历史档案卷文件与公开 tag 不符")
        result = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(HERE / "horary_archive.py"),
             "verify", "--paper", str(packet)], capture_output=True, text=True, encoding="utf8", check=True,
        )
        proofs[name] = json.loads(result.stdout)["paper_sha256"]
    return proofs


def check_runes():
    paper = data(HERE / "v18_runes_followup.json")
    bank = register(ROOT)
    need(bank["version"] == "1.8.0", "请使用 v1.8 公开题库")
    edition = data(ROOT / EDITION / "manifest.json")
    ids = {row["id"] for row in edition["cases"]}
    count = audit(bank, paper)
    need(len(ids) == 7 and ids == {row["case"] for row in paper["cases"]}, "七份原盘应全部入卷")
    need(count["scored_slots"] == 8 and count["independent_event_clusters"] == 6,
         "独立事实、同一题主关联事件或题号数不符")
    for entry in paper["cases"]:
        need(entry["evidence"] == LEVEL and entry["method"] == "runes" and not entry["derived"],
             "本卷只接收本层原始卢恩记录")
    kwargs = (bank, {"runes"}, {LEVEL})
    groups, capacity = plan_pool(*kwargs, set(), "original")
    slot_sizes = sorted(sum(len(bank["cases"][cid]["qids"]) for cid in g) for g in groups)
    need(slot_sizes == [1, 7] and capacity["possible_total_slots_without_method_quota"] == [0, 1, 7, 8],
         "同一供盘者的六份七项不得拆开")
    for group in groups:
        seen = next(iter(group))
        _, rest = plan_pool(*kwargs, {seen}, "original")
        need(set(group).issubset(rest["excluded_packets_after_group_expansion"]),
             "既发一案没有排除整个供盘组")
    role_file = "forms/v18_rune_roles.json"
    source_roles = data(ROOT / role_file)["cross_stratum_exclusion_blocks"]
    need(bank["commitments"][role_file] == digest(ROOT / role_file), "应冻结跨卷历史角色登记")
    linked = []
    for holder, members in source_roles.items():
        earlier = sorted(set(members) - ids)
        new = sorted(set(members) & ids)
        if earlier and new:
            _, after = plan_pool(*kwargs, {earlier[0]}, "original")
            need(set(members) <= set(after["excluded_packets_after_group_expansion"]),
                 "旧卷已有同人案例时仍能派其新题")
            linked.append({"holder_group": holder, "earlier_cases": len(earlier),
                           "new_cases": len(new), "remaining_score_items": after["total_slot_capacity"]})
    # 跨法转换不能新增原题或事实。执行检查时也会验证全部新增印度问盘的原始题面承诺。
    variants = register(ROOT, extra_views=["geomancy", "prashna"])
    _, original_capacity = plan_pool(bank, set(), set(), set(), "original")
    _, all_capacity = plan_pool(variants, set(), set(), set(), "both")
    for field in ("case_packets", "event_clusters", "total_slot_capacity"):
        need(original_capacity[field] == all_capacity[field], "不同术数的同案派生盘放大题数")
    return {"release": bank["version"], "source_register_sha256": digest(ROOT / role_file),
            "paper": count, "available_score_counts": capacity["possible_total_slots_without_method_quota"],
            "cross_stratum_exclusions_tested": linked,
            "bank": {f: original_capacity[f] for f in ("case_packets", "event_clusters", "total_slot_capacity")},
            "model_requests": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in OLD_PAPERS:
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = check_runes()
    result["historical_papers_verified"] = replay_historical({
        version: getattr(args, version) for version in OLD_PAPERS if getattr(args, version) is not None
    })
    if args.out:
        write_new(args.out, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
