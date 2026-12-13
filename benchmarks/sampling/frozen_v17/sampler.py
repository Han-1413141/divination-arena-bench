"""整案抽取跨术数同卷。依赖 numpy、scipy。本程序没有网络客户端。"""

from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from public_bank import (
    canonical,
    connected,
    data,
    digest,
    excluded_ids,
    need,
    object_hash,
    register,
)

HERE = Path(__file__).resolve().parent


def default_repo():
    for folder in [Path.cwd(), HERE, *HERE.parents]:
        if (folder / "editions.json").is_file() and (folder / "supplements.json").is_file():
            return folder
        legacy_fixture_source = folder / "github_release/divination-arena-bench-v1.3"
        if (legacy_fixture_source / "editions.json").is_file():
            return legacy_fixture_source
    return Path.cwd()


DEFAULT_REPO = default_repo()


class Unavailable(ValueError):
    def __init__(self, report):
        self.report = report
        super().__init__(report["reason"])


def write_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = (
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n"
    ).encode()
    if path.exists():
        need(path.read_bytes() == payload, "输出已存在且字节不同，另用新文件名")
    else:
        with path.open("xb") as out:
            out.write(payload)


def plan_pool(bank, methods, evidence, exclude, views):
    cases = bank["cases"]
    all_methods = {m for r in cases.values() for m in r["views"]}
    all_levels = {v["evidence"] for r in cases.values() for v in r["views"].values()}
    need(methods <= all_methods, "未知术数 " + str(sorted(methods - all_methods)))
    need(evidence <= all_levels, "未知证据层 " + str(sorted(evidence - all_levels)))
    valid_ids = set(cases) | {x["event"] for x in cases.values()}
    need(exclude <= valid_ids, "未识别的排除案号 " + str(sorted(exclude - valid_ids)))
    # 既发试卷的同发帖人可跨证据层。排除时取完整连通组，层内抽卷仍按本层完整来源组。
    # 一个发帖人可能代述多个事件，因此这些匿名关系不合并为同一事实。
    exclusion_group_members = set()
    if exclude:
        for group in connected(cases, include_holders=True):
            if any(cid in exclude or cases[cid]["event"] in exclude for cid in group):
                exclusion_group_members.update(group)
    groups = []
    dropped_by_exclusion = []
    dropped_by_filter = []
    for group in connected(cases):
        if exclusion_group_members.intersection(group):
            dropped_by_exclusion += group
            continue
        eligible = {
            cid: [
                m
                for m, v in sorted(cases[cid]["views"].items())
                if (not methods or m in methods)
                and (not evidence or v["evidence"] in evidence)
                and (views == "both" or (views == "derived") == v["derived"])
            ]
            for cid in group
        }
        if not all(eligible.values()):
            dropped_by_filter += group
            continue
        groups.append(eligible)
    cap = Counter()
    active_ids = []
    for g in groups:
        for c, ms in g.items():
            active_ids.append(c)
            for m in ms:
                cap[m] += len(cases[c]["qids"])
    sizes = [sum(len(cases[c]["qids"]) for c in g) for g in groups]
    reaches = 1
    for size in sizes:
        reaches |= reaches << size
    reachable = [i for i in range(reaches.bit_length()) if (reaches >> i) & 1]
    return groups, {
        "case_packets": len(active_ids),
        "event_clusters": len({cases[c]["event"] for c in active_ids}),
        "sampling_blocks": len(groups),
        "total_slot_capacity": sum(sizes),
        "possible_total_slots_without_method_quota": reachable,
        "method_slot_upper_bounds": dict(sorted(cap.items())),
        "excluded_packets_after_group_expansion": sorted(dropped_by_exclusion),
        "blocked_by_method_or_evidence": sorted(dropped_by_filter),
        "available_methods": sorted(all_methods),
        "available_evidence_levels": sorted(all_levels),
    }


def select(bank, total, methods, evidence, exclude, views, quotas, seed):
    import numpy as np
    from scipy import __version__ as scipy_version
    from scipy.optimize import milp, Bounds, LinearConstraint
    from scipy.sparse import coo_matrix

    need(isinstance(total, int) and total > 0, "总项数必须为正整数")
    need(
        all(isinstance(v, int) and v >= 0 for v in quotas.values())
        and sum(quotas.values()) <= total,
        "配额超出总量或非整数",
    )
    need(not methods or set(quotas) <= methods, "配额含未允许术数")
    groups, cap = plan_pool(bank, methods, evidence, exclude, views)
    caps = cap["method_slot_upper_bounds"]
    fail = {
        "requested": {"total": total, "quota": quotas},
        "capacity": cap,
        "status": "infeasible",
        "output_paper": None,
    }
    if total not in cap["possible_total_slots_without_method_quota"] or any(
        q > caps.get(m, 0) for m, q in quotas.items()
    ):
        raise Unavailable(
            dict(fail, reason="在整案、关联组和证据筛选下，所要求的总项数或单法配额超出可选容量。")
        )
    cases = bank["cases"]
    block_count = len(groups)
    variables = []
    constraints = []
    lower_bounds = []
    upper_bounds = []
    need(all(m in cap["available_methods"] for m in quotas), "未知配额方法")
    weights = [0.0] * block_count
    total_row = {}
    quota_rows = {m: {} for m in sorted(quotas)}

    def add_constraint(row, lower_bound, upper_bound):
        constraints.append(row)
        lower_bounds.append(lower_bound)
        upper_bounds.append(upper_bound)

    # 每一组共享一个 0/1 变量。组内每案可用视图之和等于该变量，保证整组进入或整组排除。
    for block_index, group in enumerate(groups):
        for cid, eligible_methods in group.items():
            one_view_per_case = {block_index: -1}
            size = len(cases[cid]["qids"])
            for method in eligible_methods:
                column_index = block_count + len(variables)
                variables.append((cid, method))
                one_view_per_case[column_index] = 1
                total_row[column_index] = size
                if method in quota_rows:
                    quota_rows[method][column_index] = size
                selection_digest = hashlib.sha256(
                    canonical([seed, "selection", cid, method])
                ).digest()
                weights.append(int.from_bytes(selection_digest[:4], "big") / 2**32 - 0.5)
            add_constraint(one_view_per_case, 0, 0)
    # 选中一个题包时计入该案全部计分项，分别约束整卷及每种指定术数。
    add_constraint(total_row, total, total)
    for m, row in quota_rows.items():
        add_constraint(row, quotas[m], quotas[m])
    row_indices = []
    column_indices = []
    coefficients = []
    for row_index, row in enumerate(constraints):
        for column_index, coefficient in row.items():
            row_indices.append(row_index)
            column_indices.append(column_index)
            coefficients.append(float(coefficient))
    matrix = coo_matrix(
        (coefficients, (row_indices, column_indices)), shape=(len(constraints), len(weights))
    ).tocsc()
    solution = milp(
        np.array(weights),
        integrality=np.ones(len(weights), dtype=np.int8),
        bounds=Bounds(0, 1),
        constraints=LinearConstraint(matrix, lower_bounds, upper_bounds),
        options={"mip_rel_gap": 0.0},
    )
    if solution.status == 2:
        raise Unavailable(
            dict(fail, reason="容量足够，但整案、关联组、同案视图互斥与这些术数配额联合无整数解。")
        )
    need(
        solution.success and solution.status == 0,
        "求解器未完成，未判定不可行也不生成试卷 " + str(solution.message),
    )
    chosen = {c: m for x, (c, m) in zip(solution.x[block_count:], variables) if x > 0.5}
    for g in groups:
        need(not (set(g) & chosen.keys()) or set(g) <= chosen.keys(), "关联组没有整组入选")
    ordered = sorted(chosen, key=lambda c: (object_hash([seed, "presentation", c]), c))
    rows = []
    by_method = Counter()
    for cid in ordered:
        case = cases[cid]
        method = chosen[cid]
        view = case["views"][method]
        rows.append(
            {
                "case": cid,
                "event_id": case["event"],
                "source_blocks": case["source_blocks"],
                "method": method,
                "qids": case["qids"],
                "source_method": case["base_method"],
                **{
                    k: view[k]
                    for k in [
                        "path",
                        "sha256",
                        "evidence",
                        "derived",
                        "manifest",
                        "printed_qids",
                        "questions_sha256",
                    ]
                },
            }
        )
        by_method[method] += len(case["qids"])
    need(
        sum(by_method.values()) == total and all(by_method[k] == v for k, v in quotas.items()),
        "求解结果没有满足所请求数量",
    )
    need(len(ordered) == len(set(ordered)), "一案入选多个视图")
    contract = {
        "bank_version": bank["version"],
        "public_metadata_sha256": bank["commitments"],
        "seed": seed,
        "total": total,
        "requested_quota": dict(sorted(quotas.items())),
        "allowed_methods": sorted(methods),
        "allowed_evidence_levels": sorted(evidence),
        "view_policy": views,
        "excluded_ids": sorted(exclude),
        "solver": "scipy.optimize.milp",
        "scipy_version": scipy_version,
        "numpy_version": np.__version__,
        "sampler_sha256": digest(Path(__file__)),
        "reader_sha256": digest(HERE / "public_bank.py"),
    }
    out = {
        "schema": "research-offline-paper/1",
        "contract": contract,
        "cases": rows,
        "count": {
            "packet_count": len(rows),
            "independent_event_clusters": len({r["event_id"] for r in rows}),
            "sampling_blocks": sum(bool(set(g) & chosen.keys()) for g in groups),
            "scored_slots": sum(by_method.values()),
            "printed_questions": sum(len(r["printed_qids"]) for r in rows),
            "by_method": dict(sorted(by_method.items())),
        },
        "semantics": "一个题包最多选一个术数视图。计分项以案号和题号共同标识，重复测量按事件组披露；同一来源组不拆开。",
    }
    out["paper_sha256"] = object_hash(out)
    return out


def audit(bank, paper):
    saved = dict(paper)
    claimed = saved.pop("paper_sha256")
    need(object_hash(saved) == claimed, "卷摘要改变")
    contract = paper["contract"]
    if contract["sampler_sha256"] != digest(Path(__file__)) or contract["reader_sha256"] != digest(
        HERE / "public_bank.py"
    ):
        archive_names = {"1.3.0": "frozen_v13", "1.4.0": "frozen_v14", "1.5.0": "frozen_v15", "1.6.0": "frozen_v16"}
        need(contract["bank_version"] in archive_names, "没有与该卷承诺匹配的程序版本")
        need(contract["bank_version"] == bank["version"], "复现旧卷须提供当次公开版本的 --root")
        archive = HERE / archive_names[contract["bank_version"]]
        script = "prashna_sampler.py" if "prashna_pairs/manifest.json" in contract["public_metadata_sha256"] else "sampler.py"
        need(
            (archive / "sampler.py").is_file()
            and (archive / "public_bank.py").is_file()
            and digest(archive / "sampler.py") == contract["sampler_sha256"]
            and digest(archive / "public_bank.py") == contract["reader_sha256"],
            "没有与该卷承诺匹配的程序版本",
        )
        with tempfile.TemporaryDirectory(prefix="public_exam_verify_") as work:
            location = Path(work) / "paper.json"
            write_new(location, paper)
            # 子进程从冻结副本所在目录导入旧版读取器，分别核对当时的生成代码、种子、公布题包与整份卷。
            result = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-X",
                    "utf8",
                    str(archive / script),
                    "verify",
                    "--root",
                    bank["root"],
                    "--paper",
                    str(location),
                ],
                capture_output=True,
                text=True,
                encoding="utf8",
            )
            need(result.returncode == 0, "旧卷复现失败 " + result.stderr.strip())
            return json.loads(result.stdout)
    need(
        contract["public_metadata_sha256"] == bank["commitments"]
        and contract["bank_version"] == bank["version"],
        "上游公开分卷已变化",
    )
    regenerated = select(
        bank,
        contract["total"],
        set(contract["allowed_methods"]),
        set(contract["allowed_evidence_levels"]),
        set(contract["excluded_ids"]),
        contract["view_policy"],
        contract["requested_quota"],
        contract["seed"],
    )
    need(regenerated == paper, "无法按冻结输入完整复现")
    return {"verified": True, "paper_sha256": claimed, **paper["count"]}


def main():
    p = argparse.ArgumentParser(__doc__)
    p.add_argument("action", choices=["capacity", "sample", "verify"])
    p.add_argument("--root", type=Path, default=DEFAULT_REPO)
    p.add_argument("--methods", nargs="+", default=[])
    p.add_argument("--evidence", nargs="+", default=[])
    p.add_argument("--views", choices=["original", "derived", "both"])
    p.add_argument("--include-view", action="append", choices=["geomancy", "prashna"], default=[],
                   help="显式纳入一组同案变体，可重复。默认只抽原盘。")
    p.add_argument("--exclude", type=Path, action="append", default=[])
    p.add_argument("--total", type=int)
    p.add_argument("--quota", action="append", default=[], help="术数=计分项数，可重复")
    p.add_argument("--seed")
    p.add_argument("--out", type=Path)
    p.add_argument("--paper", type=Path)
    args = p.parse_args()
    if args.action == "verify":
        need(args.paper is not None, "请给 --paper")
        paper = data(args.paper)
        if paper["contract"]["sampler_sha256"] == digest(Path(__file__)):
            from derived_methods import requested_by_paper
            bank = register(args.root, extra_views=requested_by_paper(paper))
        else:
            # 旧卷由与其摘要匹配的生成器按原目录重放，不能先加入新视图导致旧承诺改变。
            bank = register(args.root)
        result = audit(bank, paper)
    else:
        args.views = args.views or ("both" if args.include_view else "original")
        need(not (args.include_view and args.views == "original"), "原盘卷请省略 --include-view")
        bank = register(args.root, extra_views=args.include_view)
        excl = excluded_ids(args.exclude)
        if args.action == "capacity":
            _, result = plan_pool(bank, set(args.methods), set(args.evidence), excl, args.views)
        else:
            pairs = [s.split("=", 1) for s in args.quota]
            need(all(len(x) == 2 for x in pairs), "配额格式为 方法=整数")
            quotas = {k: int(v) for k, v in pairs}
            need(len(quotas) == len(pairs), "同一方法重复指定配额")
            total = sum(quotas.values()) if args.total is None and quotas else args.total
            need(args.seed and args.out, "请指定 --seed 和 --out")
            paper = select(
                bank,
                total,
                set(args.methods),
                set(args.evidence),
                excl,
                args.views,
                quotas,
                args.seed,
            )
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
    except (ValueError, OSError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
