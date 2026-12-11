"""公开发布前的双版本核验；只读取对应发行包的公开目录、题包和自己的示例卷。"""

from pathlib import Path
import argparse
import json
import tempfile
import tokenize
from public_bank import data, digest, need, register
from sampler import HERE, audit, plan_pool, write_new


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--v13", type=Path, required=True)
    parser.add_argument("--v14", type=Path, required=True)
    args = parser.parse_args()
    editions = {}
    for key, source, file in [
        ("1.3.0", args.v13, "real100.json"),
        ("1.4.0", args.v14, "v14_loading_example.json"),
    ]:
        bank = register(source)
        need(bank["version"] == key, "传入的发行目录版本错误")
        _, capacity = plan_pool(bank, set(), set(), set(), "original")
        editions[key] = {
            "main_catalog_sha256": digest(source / "editions.json"),
            "supplement_catalog_sha256": digest(source / "supplements.json"),
            "packet_count": capacity["case_packets"],
            "event_clusters": capacity["event_clusters"],
            "original_scored_slots": capacity["total_slot_capacity"],
            "sampling_blocks": capacity["sampling_blocks"],
            "example": audit(bank, data(HERE / file)),
            "example_bytes_sha256": digest(HERE / file),
        }
    added_blocks = "forms/v14_source_blocks.json"
    bank_v14 = register(args.v14)
    paper_v14 = data(HERE / "v14_loading_example.json")
    block_hash = digest(args.v14 / added_blocks)
    need(
        paper_v14["contract"]["public_metadata_sha256"].get(added_blocks) == block_hash,
        "v1.4 示例没有绑定新案源组",
    )
    source_blocks = data(args.v14 / added_blocks)["blocks"]
    related_probes = {}
    for name, ids in source_blocks.items():
        if len(ids) < 2:
            continue
        _, capacity = plan_pool(bank_v14, {"tarot"}, set(), {ids[0]}, "original")
        filtered = set(capacity["excluded_packets_after_group_expansion"])
        need(set(ids) <= filtered, "排除单案后可拆开同题主组 " + name)
        related_probes[name] = len(ids)
    editions["1.4.0"]["v14_source_blocks_sha256"] = block_hash
    editions["1.4.0"]["v14_source_block_count"] = len(source_blocks)
    editions["1.4.0"]["nonsingleton_v14_groups_reject_partial_selection"] = related_probes
    with tempfile.TemporaryDirectory() as fixture:
        root = Path(fixture)
        for first, second, reason in [
            ("1.3.0", "1.4.0", "版本不一致"),
            ("9.9.0", "9.9.0", "仅接受"),
        ]:
            (root / "editions.json").write_text(json.dumps({"version": first}), encoding="utf8")
            (root / "supplements.json").write_text(json.dumps({"version": second}), encoding="utf8")
            try:
                register(root)
            except ValueError as exc:
                need(reason in str(exc), "未因预期版本门槛拒绝")
            else:
                raise AssertionError("错误的公开目录版本意外获准")
    semicolons = {}
    for name in ["public_bank.py", "sampler.py", "verify_sampler.py", "verify_versions.py"]:
        with (HERE / name).open("rb") as source:
            semicolons[name] = sum(
                t.type == tokenize.OP and t.string == ";"
                for t in tokenize.tokenize(source.readline)
            )
    need(not any(semicolons.values()), "主实现中还有分号复合语句")
    doc = {
        "verified_versions": editions,
        "mismatched_catalog_versions_rejected": True,
        "unregistered_version_rejected": True,
        "semicolon_operator_counts": semicolons,
        "official_requests": 0,
    }
    write_new(HERE / "version_validation.json", doc)
    print(json.dumps(doc, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
