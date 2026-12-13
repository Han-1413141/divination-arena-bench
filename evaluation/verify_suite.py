"""Verify independent editions, case-level hashes, and the declared number of distinct events."""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from bench import Edition, check, read

ROOT = Path(__file__).resolve().parent

def verify_suite():
    catalog = read(ROOT / "editions.json")
    all_cases = set()
    grouped = {}
    totals = Counter()
    for spec in catalog["editions"]:
        edition_dir = (ROOT / spec["root"]).resolve()
        check(edition_dir.is_relative_to(ROOT), "题卷路径越界")
        edition = Edition(edition_dir)
        check(edition.sha256 == spec["manifest_sha256"], "清单摘要变化")
        report = edition.verify()
        inventory = {p.resolve() for p in (edition_dir / "data").rglob("*.json")}
        check(inventory == edition.paths, "题目目录与清单不一致")
        check(not (all_cases & set(edition.index)), "分卷案号重叠")
        all_cases.update(edition.index)
        totals.update(report["counts"])
        for method, numbers in report["by_method"].items():
            if numbers["cases"]:
                grouped.setdefault(method, Counter()).update(numbers)
    check(dict(totals) == catalog["totals"], "题数或案例数量与总目不一致")
    check(grouped == catalog["by_method"], "术数分母与总目不符")
    return {"editions":len(catalog["editions"]), "counts":dict(totals),"by_method":grouped}

if __name__ == "__main__":
    print(json.dumps(verify_suite(), ensure_ascii=False, indent=2))
