"""实际公开题面上的换序检查、整组排除与独立合成千题检验，不打开真实答案。"""

from __future__ import annotations
import argparse
from collections import Counter
import importlib.util
import json
from pathlib import Path
import tempfile
from public_bank import connected, data, digest, excluded_ids, need, object_hash, register
from sampler import DEFAULT_REPO, HERE, Unavailable, audit, plan_pool, select, write_new


def option_checks(repo, paper):
    spec = importlib.util.spec_from_file_location("v13_public_scorer", repo / "bench.py")
    score = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(score)
    counts = Counter()
    for row in paper["cases"]:
        doc = data(repo / row["path"])
        for q in doc["form"]["questions"]:
            raw = q.get("options") or []
            implicit = not raw and q.get("kind") == "binary"
            opts = ["是", "否"] if implicit else raw
            if len(opts) < 2:
                continue
            need(len({score.normalize(v) for v in opts}) == len(opts), "选项经规范化后不唯一")
            counts[
                "binary_added_for_diagnostic_only" if implicit else "explicit_options_questions"
            ] += 1
            for offset in range(len(opts)):
                shifted = opts[offset:] + opts[:offset]
                temp = {**q, "options": shifted}
                for expected in opts:
                    # 逐一轮换假定正确内容，每个选项等次数充当测试标记，不涉及真实答案。
                    rubric = {"field": q["id"], "kind": "choice", "expected": expected}
                    for i, content in enumerate(shifted):
                        label = chr(65 + i)
                        pair = (
                            score.grade_slot(rubric, {q["id"]: label}, {q["id"]: temp}),
                            score.grade_slot(rubric, {q["id"]: content}, {q["id"]: temp}),
                        )
                        need(
                            pair == (content == expected, content == expected),
                            "内容评分不随本卷字母正确解析",
                        )
                        counts["letter_and_content_comparisons"] += 1
                counts["separately_rotated_forms"] += 1
    return dict(counts)


def synth_bank(repo, n=1200):
    def emit(path, obj):
        f = repo / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf8")
        return digest(f)

    cases = []
    alts = []
    blocks = {}
    cluster = {}
    for i in range(n):
        cid = f"SYN{i:04d}"
        method = ["synthetic_a", "synthetic_b"][i % 2]
        qids = ["Q1", "Q2"] if i % 11 == 0 else ["Q1"]
        q = [{"id": q, "kind": "binary", "stem": "Synthetic test item " + q} for q in qids]
        f = "data/" + cid + ".json"
        sh = emit(
            f,
            {
                "case_id": cid,
                "method": method,
                "chart": {"synthetic": True},
                "form": {"questions": q},
            },
        )
        cases.append(
            {
                "id": cid,
                "method": method,
                "path": f,
                "sha256": sh,
                "question_count": len(qids),
                "qids": qids,
            }
        )
        if i % 6 == 0:
            v = "synthetic_view"
            vf = "paired/" + v + "/" + cid + ".json"
            vh = emit(
                vf,
                {
                    "case_id": cid,
                    "method": v,
                    "chart": {"synthetic_variant": True},
                    "form": {"questions": q},
                },
            )
            alts.append(
                {
                    "event_id": cid,
                    "method": v,
                    "source_sha256": sh,
                    "qids": qids,
                    "sha256": vh,
                    "path": vf,
                }
            )
        if i < 100:
            blocks.setdefault("SYN-BLOCK-" + str(i // 4), []).append(cid)
    native = {"cases": cases}
    sha = emit("manifest.json", native)
    emit(
        "editions.json",
        {
            "version": "1.3.0",
            "editions": [
                {
                    "root": ".",
                    "manifest_sha256": sha,
                    "scored_targets": sum(len(r["qids"]) for r in cases),
                    "cases": n,
                }
            ],
        },
    )
    emit("supplements.json", {"version": "1.3.0", "editions": []})
    emit("forms/supplement_clusters.json", cluster)
    emit("forms/v13_source_blocks.json", {"blocks": blocks})
    sha = emit("paired/synthetic_view/manifest.json", {"cases": alts})
    emit(
        "paired/index.json",
        {
            "methods": {
                "synthetic_view": {"manifest": "paired/synthetic_view/manifest.json", "sha256": sha}
            }
        },
    )
    emit("jp_views/manifest.json", {"pairs": []})
    return register(repo)


def run(v13_root):
    bank = register(v13_root)
    paper = data(HERE / "real100.json")
    reproduction = audit(bank, paper)
    original = excluded_ids([v13_root / "forms/pilot100.json"])
    need(len(original) == 91 and not original & {r["case"] for r in paper["cases"]}, "既发案例重现")
    full, cap = plan_pool(bank, set(), set(), set(), "both")
    outside, cap_out = plan_pool(bank, set(), set(), original, "original")
    option_result = option_checks(v13_root, paper)
    try:
        select(bank, 1, {"western_horary"}, set(), set(), "original", {}, "odd-group")
    except Unavailable as exc:
        assert exc.report["capacity"]["possible_total_slots_without_method_quota"] == [0, 2]
    else:
        raise ValueError("两案不可拆组被拆开")
    v = select(
        bank,
        8,
        {"yilin", "yizhan"},
        {"derived_same_event"},
        original,
        "derived",
        {"yilin": 4, "yizhan": 4},
        "derived-8",
    )
    need(
        len({r["event_id"] for r in v["cases"]}) == 8 and all(r["derived"] for r in v["cases"]),
        "多视图重复计作独立事件",
    )
    related = {c for c, r in bank["cases"].items() if r["event"] == "LNCFE8EB5E2AC"}
    _, blocked = plan_pool(bank, set(), set(), {sorted(related)[0]}, "both")
    need(
        related <= set(blocked["excluded_packets_after_group_expansion"]),
        "同一事件其他题包未整体排除",
    )
    with tempfile.TemporaryDirectory() as temp:
        syn = synth_bank(Path(temp))
        fixed = select(
            syn,
            1000,
            {"synthetic_a", "synthetic_b", "synthetic_view"},
            set(),
            set(),
            "both",
            {"synthetic_a": 450, "synthetic_b": 450, "synthetic_view": 100},
            "size-only-1000",
        )
        need(audit(syn, fixed)["scored_slots"] == 1000, "合成千项不能复现")
        anti = select(
            syn,
            1000,
            {"synthetic_a", "synthetic_b", "synthetic_view"},
            set(),
            set(),
            "both",
            {"synthetic_a": 450, "synthetic_b": 450, "synthetic_view": 100},
            "size-only-1000-second-seed",
        )
        need(
            fixed["paper_sha256"] != anti["paper_sha256"]
            and {r["case"] for r in fixed["cases"]} != {r["case"] for r in anti["cases"]},
            "更换种子未改变取样",
        )
    result = {
        "actual_paper": reproduction,
        "file_sha256": digest(HERE / "real100.json"),
        "actual_order_check": option_result,
        "public_v13": {
            "case_packets": cap["case_packets"],
            "scored_slots": cap["total_slot_capacity"],
            "event_clusters": cap["event_clusters"],
            "related_sampling_blocks": cap["sampling_blocks"],
            "remaining_after_pilot_excluded": {
                k: cap_out[k]
                for k in (
                    "case_packets",
                    "event_clusters",
                    "sampling_blocks",
                    "total_slot_capacity",
                    "method_slot_upper_bounds",
                )
            },
        },
        "western_horary_available_totals_after_blocking": [0, 2],
        "related_cluster_test": {"excluded_one_case_propagates_to": len(related)},
        "alternate_view_test": v["count"],
        "synthetic_size_test": {
            "synthetic_only": True,
            "source_packets": 1200,
            "source_alternate_views": 200,
            "scored_slots_selected": 1000,
            **fixed["count"],
            "digest": fixed["paper_sha256"],
            "second_seed_changes_membership": True,
        },
        "source_release_modified": False,
        "private_answer_files_read": 0,
        "api_requests": 0,
    }
    write_new(HERE / "verification_current.json", result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--v13", type=Path, default=DEFAULT_REPO)
    run(parser.parse_args().v13)
