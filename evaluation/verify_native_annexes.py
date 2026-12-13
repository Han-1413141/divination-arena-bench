"""Verify the 11 v1.3 original event packets and their single-case reference bundles."""
import json
from pathlib import Path

import assist
import bench

ROOT = Path(__file__).resolve().parent
ANNEXES = {"supplements/daliuren-recorded": ("daliuren_recorded", 9),
           "supplements/western-horary": ("western_horary", 2)}

def freeze_inputs():
    rows = []
    for path, (method, count) in ANNEXES.items():
        edition = bench.Edition(ROOT / path)
        bench.check(len(edition.index) == count, "原课或卜问案数有变")
        for case_id, case in edition.index.items():
            bench.check(case["method"] == method, "实录题归类有变")
            session = assist.CaseSession(case_id, method)
            bench.check(session.lookup(["chart"]) == edition.unit(case_id)["chart"], "辅助接口改变了原盘")
            rows.append({"case_id": case_id, "method": method, "edition": path,
                         "manifest_sha256": edition.sha256, "packet_sha256": case["sha256"],
                         "assisted_paper_sha256": session.sha256, "qids": case["qids"]})
    return {"version": "1.3.0", "case_count": len(rows), "scored_slots": sum(len(r["qids"]) for r in rows),
            "assisted_digest": "SHA-256 of canonical UTF-8 JSON as implemented by bench.digest", "cases": rows}

def verify():
    frozen = bench.read(ROOT / "forms/v13_assisted_inputs.json")
    bench.check(frozen == freeze_inputs(), "新增附卷的冻结输入有变")
    cases = {r["case_id"] for r in frozen["cases"]}
    index = {row["root"]: row for row in bench.read(ROOT / "supplements.json")["editions"]}
    refs = bench.read(ROOT / "results/international_human_reference.json")["by_edition"]
    commitments = bench.read(ROOT / "forms/extended_scorebook_commitments.json")["editions"]
    for path, (method, count) in ANNEXES.items():
        item = index[path]
        book = commitments[path]
        bench.check(item["manifest_sha256"] == refs[path]["manifest_sha256"] == book["manifest_sha256"], "分卷摘要未对齐")
        bench.check(book["case_count"] == count and book["commitment"] == item["scorebook_commitment"], "私有评分册承诺未对齐")
    groups = bench.read(ROOT / "forms/v13_source_blocks.json")["blocks"]
    membership = [c for members in groups.values() for c in members]
    bench.check(set(membership) == cases and len(membership) == len(cases), "来源分组遗漏或重复")
    bench.check(sorted(len(g) for g in groups.values()) == [1, 1, 2, 7], "来源分组规模不同")
    return {"cases": len(cases), "scored_slots": frozen["scored_slots"],
            "source_blocks": len(groups), "assisted_inputs_checked": len(frozen["cases"])}

if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
