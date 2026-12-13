"""离线同卷抽取。--include-prashna 允许同一原案改用印度卜问预排盘。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from public_bank import data, digest, excluded_ids, need, object_hash, register
from sampler import DEFAULT_REPO, Unavailable, audit, plan_pool, select, write_new


SUPPLEMENT = "prashna_pairs/manifest.json"
METHOD = "jyotish_prashna"
SOURCE_METHOD = "western_horary"
SOURCE_BLOCK = "WH-01"


def read_public_file(base, relative, expected=None):
    base = Path(base).resolve()
    target = (base / relative).resolve()
    need(target.is_relative_to(base) and target.is_file(), "缺少或越界的公开文件 " + str(relative))
    sha = digest(target)
    need(expected is None or sha == expected, "公开文件字节与冻结摘要不符 " + str(relative))
    return target, data(target), sha


def add_prashna(bank):
    """保留原题号、事件和题主组，只向原案登记一种可选盘面。"""
    root = Path(bank["root"])
    need(bank["version"] in {"1.4.0", "1.5.0", "1.6.0", "1.7.0", "1.8.0"}, "印度卜问附卷适用 v1.4.0 至 v1.8.0")
    _, manifest, sha = read_public_file(root, SUPPLEMENT)
    need(manifest["method"] == METHOD, "变体清单的方法标识不符")
    pairs = manifest["pairs"]
    need(isinstance(pairs, list) and len(pairs) == manifest["case_count"], "变体清单案数不符")
    expected_ids = {
        case["id"]
        for case in bank["cases"].values()
        if case["base_method"] == SOURCE_METHOD and SOURCE_BLOCK in case["source_blocks"]
    }
    need(
        {r["event_id"] for r in pairs} == expected_ids and len(pairs) == len(expected_ids),
        "变体须完整对应原发行版 WH-01 中的两个独立案件",
    )
    total = 0
    for row in pairs:
        case = bank["cases"][row["event_id"]]
        original_view = case["views"][SOURCE_METHOD]
        need(
            row["source_cluster"] == SOURCE_BLOCK
            and row["source_cluster"] in case["source_blocks"],
            "同案变体与原来源组不符",
        )
        need(row["method"] == METHOD and row["qids"] == case["qids"], "变体题号或术数不符")
        need(
            row["source_path"] == original_view["path"]
            and row["source_sha256"] == original_view["sha256"],
            "变体未绑定该案的公开原件",
        )
        _, original, _ = read_public_file(root, row["source_path"], row["source_sha256"])
        path, derived, packet_sha = read_public_file(
            root / "prashna_pairs", row["path"], row["sha256"]
        )
        need(derived["case_id"] == case["id"] and derived["method"] == METHOD, "变体盘案号不符")
        need(
            derived["form"] == original["form"]
            and object_hash(derived["form"]) == row["form_sha256"],
            "变体未保留整份原题面或计分条件",
        )
        need(
            isinstance(derived["chart"], dict)
            and derived["chart"]
            and derived["chart"] != original["chart"],
            "缺少可区别于西洋盘的印度卜问盘",
        )
        need(METHOD not in case["views"], "重复的印度卜问视图")
        case["views"][METHOD] = {
            "method": METHOD,
            "path": path.relative_to(root).as_posix(),
            "sha256": packet_sha,
            "evidence": "derived_same_event",
            "derived": True,
            "manifest": SUPPLEMENT,
            "printed_qids": original_view["printed_qids"],
            "questions_sha256": original_view["questions_sha256"],
        }
        total += len(row["qids"])
    need(total == manifest["scored_slots"], "附卷计分项数量不符")
    # 仅显式启用时绑定附卷。旧版两份历史试卷的承诺完全不依赖该目录。
    bank["commitments"][SUPPLEMENT] = sha
    bank["commitments"]["@reader/prashna_sampler.py"] = digest(Path(__file__))
    return bank


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("action", choices=["capacity", "sample", "verify"])
    parser.add_argument("--root", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--include-prashna", action="store_true", help="增加同案印度卜问的备选视图")
    parser.add_argument("--methods", nargs="+", default=[])
    parser.add_argument("--evidence", nargs="+", default=[])
    parser.add_argument("--views", choices=["original", "derived", "both"])
    parser.add_argument("--exclude", type=Path, action="append", default=[])
    parser.add_argument("--total", type=int)
    parser.add_argument("--quota", action="append", default=[])
    parser.add_argument("--seed")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--paper", type=Path)
    args = parser.parse_args()
    bank = register(args.root)
    if args.action == "verify":
        need(args.paper is not None, "请提供冻结试卷 --paper")
        paper = data(args.paper)
        contract = paper["contract"]
        if contract["sampler_sha256"] == digest(Path(__file__).with_name("sampler.py")):
            from derived_methods import extend, requested_by_paper

            extend(bank, requested_by_paper(paper))
        result = audit(bank, paper)
    else:
        methods = set(args.methods)
        evidence = set(args.evidence)
        views = args.views or ("both" if args.include_prashna else "original")
        if args.include_prashna:
            need(
                views != "original",
                "启用印度变体时请选择 derived 或 both；原题请省略 --include-prashna",
            )
            from derived_methods import extend

            extend(bank, ["prashna"])
        excluded = excluded_ids(args.exclude)
        if args.action == "capacity":
            _, result = plan_pool(bank, methods, evidence, excluded, views)
        else:
            raw = [value.split("=", 1) for value in args.quota]
            need(all(len(pair) == 2 for pair in raw), "配额格式为 方法=整数")
            quotas = {key: int(size) for key, size in raw}
            need(len(quotas) == len(raw), "同一方法重复指定配额")
            total = args.total if args.total is not None else sum(quotas.values())
            need(args.seed and args.out, "请提供 --seed 和 --out")
            paper = select(bank, total, methods, evidence, excluded, views, quotas, args.seed)
            write_new(args.out, paper)
            result = {
                "file_sha256": digest(args.out),
                "paper_sha256": paper["paper_sha256"],
                **paper["count"],
            }
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Unavailable as exc:
        print(json.dumps(exc.report, ensure_ascii=False, indent=2))
        sys.exit(2)
    except (KeyError, ValueError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
