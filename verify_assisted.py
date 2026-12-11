"""核对每份已发表的单案辅助卷和冻结首测的辅助条件摘要。"""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path

import assist
import bench
from paired import Paired

ROOT = Path(__file__).resolve().parent
FROZEN = ROOT / "forms" / "assisted100.json"


def pilot_form():
    file = ROOT / "forms/pilot100.json"
    pilot = bench.read(file)
    rows = []
    for item in pilot["cases"]:
        session = assist.CaseSession(item["case"], item["method"])
        rows.append({"case": item["case"], "method": item["method"], "qids": item["qids"],
                     "source_case_sha256": item["sha256"], "assisted_paper_sha256": session.sha256})
    return {"edition": assist.EDITION, "status": "prepared_only", "source_form_sha256": bench.bytes_hash(file.read_bytes()),
            "cases": rows, "event_count": len(rows), "question_count": sum(len(row["qids"]) for row in rows)}


def all_cases():
    for case, edition in assist.editions().items():
        yield "original_or_annex", edition.index[case]["method"], case
    for method in bench.read(ROOT / "paired/index.json")["methods"]:
        for case in Paired(method).index:
            yield "paired", method, case
    for case in bench.read(ROOT / "jp_views/manifest.json")["pairs"]:
        for method in case["derived"]:
            yield "jp_views", method, case["event_id"]
    for method, profile in bench.read(ROOT / "geomancy_pairs/manifest.json")["profiles"].items():
        for case in profile["cases"]:
            yield "geomancy_pairs", method, case
    for row in bench.read(ROOT / "prashna_pairs/manifest.json")["pairs"]:
        yield "prashna_pairs", row["method"], row["event_id"]
    for row in bench.read(ROOT / "horary_prashna_v17/manifest.json")["pairs"]:
        if row["layer"] in ("forum_prospective", "forum_retrospective"):
            yield "horary_prashna_v17_forum", row["method"], row["event_id"]


def verify_all():
    counts = {}
    for layer, method, case in all_cases():
        session = assist.CaseSession(case, method)
        bench.check(session.lookup(["reference"]), "缺当前盘的辅助说明")
        bench.check(session.lookup(["form", "questions"]), "缺实际问题")
        counts.setdefault(layer, Counter())[method] += 1
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create-pilot", action="store_true", help="仅在首次冻结时写入，已有文件会拒绝覆盖")
    parser.add_argument("--all", action="store_true", help="逐案打开所有盘")
    args = parser.parse_args()
    form = pilot_form()
    if args.create_pilot:
        with FROZEN.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(form, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    else:
        bench.check(form == bench.read(FROZEN), "辅助版首测的选题或资料发生变化")
    counts = verify_all() if args.all else {}
    print(json.dumps({"pilot_cases": form["event_count"], "pilot_slots": form["question_count"],
                      "frozen_sha256": bench.bytes_hash(FROZEN.read_bytes()), "verified_views": counts},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
