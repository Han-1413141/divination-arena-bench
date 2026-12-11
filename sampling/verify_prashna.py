"""核验两种卜问盘的选取、事件分组和旧卷摘要。只用公开资料。"""

from __future__ import annotations

import argparse
from copy import deepcopy
import json
from pathlib import Path

from prashna_sampler import METHOD, SOURCE_METHOD, SOURCE_BLOCK, SUPPLEMENT, add_prashna
from public_bank import data, digest, need, register
from sampler import HERE, Unavailable, audit, plan_pool, select, write_new


def verify(root, old_release=None):
    original = register(root)
    _, base_capacity = plan_pool(original, set(), set(), set(), "both")
    raw_reference = data(HERE / "v14_loading_example.json")
    need(
        SUPPLEMENT not in raw_reference["contract"]["public_metadata_sha256"],
        "早期原卷承诺发生变化",
    )
    original_proof = audit(original, raw_reference)
    bank = add_prashna(deepcopy(original))
    _, optional_capacity = plan_pool(bank, set(), set(), set(), "both")
    for field in ("total_slot_capacity", "case_packets", "event_clusters", "sampling_blocks"):
        need(base_capacity[field] == optional_capacity[field], "增加视图改变原库容量 " + field)
    paper = data(HERE / "prashna_example.json")
    verified = audit(bank, paper)
    need(len(paper["cases"]) == 2 and verified["scored_slots"] == 2, "印度盘题数不符")
    originals = select(
        original, 2, {SOURCE_METHOD}, set(), set(), "original", {}, "same-events-native"
    )
    paired = {
        row["case"]: (row["event_id"], row["qids"], row["questions_sha256"])
        for row in originals["cases"]
    }
    for row in paper["cases"]:
        need(
            paired[row["case"]] == (row["event_id"], row["qids"], row["questions_sha256"]),
            "两种盘题面不一致",
        )
        need(
            row["method"] == METHOD and row["source_method"] == SOURCE_METHOD and row["derived"],
            "盘面出处不符",
        )
        need(SOURCE_BLOCK in row["source_blocks"], "未保持原来源组")
    mixed = select(
        bank,
        2,
        {METHOD, SOURCE_METHOD},
        set(),
        set(),
        "both",
        {METHOD: 1, SOURCE_METHOD: 1},
        "mixed-same-source",
    )
    need(len({r["case"] for r in mixed["cases"]}) == 2, "同一事件被选入两个视图")
    for amount in [1, 3]:
        try:
            select(bank, amount, {METHOD, SOURCE_METHOD}, set(), set(), "both", {}, "invalid-size")
        except Unavailable as exc:
            need(
                exc.report["capacity"]["possible_total_slots_without_method_quota"] == [0, 2],
                "聚类容量不符",
            )
        else:
            raise ValueError("整组被拆分或多视图重复计数")
    _, excluded = plan_pool(
        bank, {METHOD, SOURCE_METHOD}, set(), {paper["cases"][0]["case"]}, "both"
    )
    need(excluded["total_slot_capacity"] == 0, "排除原案后变体仍可入卷")
    output = {
        "source_manifest_sha256": bank["commitments"][SUPPLEMENT],
        "available_native_or_derived_total_slots": base_capacity["total_slot_capacity"],
        "new_independent_events": 0,
        "new_independent_score_slots": 0,
        "native_and_derived_share_events_and_questions": True,
        "source_block": SOURCE_BLOCK,
        "admissible_subset_sizes": [0, 2],
        "mixed_method_draw": mixed["count"],
        "v14_original_example": original_proof,
        "variant_example": verified,
        "model_requests": 0,
        "private_answers_read": 0,
    }
    if old_release is not None:
        output["v13_original_example"] = audit(register(old_release), data(HERE / "real100.json"))
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--root", type=Path, default=HERE.parent)
    parser.add_argument("--v13-root", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    stats = verify(args.root, args.v13_root)
    if args.out:
        write_new(args.out, stats)
    print(json.dumps(stats, ensure_ascii=False, indent=2))
