"""Verify the public chart files or score elapsed times against a separately held key."""

import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def unique_fields(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError(f"重复字段 {name}")
        result[name] = value
    return result


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_fields)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(manifest):
    counts = Counter()
    for case_id, record in manifest["cases"].items():
        layer = record["layer"]
        directory = (ROOT / layer / case_id).resolve()
        if not directory.is_relative_to(ROOT):
            raise ValueError(f"题包目录越界 {case_id}")
        expected = {f"{layer}/{case_id}/{name}.json" for name in ("case", "aspects", "transitions")}
        if set(record["files"]) != expected:
            raise ValueError(f"三份公开文件未配齐 {case_id}")
        for name, sha in record["files"].items():
            if digest(ROOT / name) != sha:
                raise ValueError(f"文件摘要不符 {name}")
        chart = load(directory / "case.json")
        if chart["case_id"] != case_id:
            raise ValueError(f"案号不符 {case_id}")
        counts[layer] += 1
    if counts != manifest["layers"]:
        raise ValueError("分层题量与清单不符")
    return dict(counts)


def classify(answer, rule):
    if not isinstance(answer, dict) or set(answer) != {"elapsed", "unit"} or answer["unit"] != rule["unit"]:
        return "invalid", False
    value = answer["elapsed"]
    if value is None:
        return "abstain", False
    if type(value) not in (int, float) or value < 0 or (isinstance(value, float) and not math.isfinite(value)):
        return "invalid", False
    return "valid", value == rule["expected"]


def grade(answers, rules, manifest):
    if set(rules) != set(manifest["cases"]):
        raise ValueError("评分册案号与冻结题卷不一致")
    if not isinstance(answers, dict) or set(answers) - set(rules):
        raise ValueError("答卷根节点须按已登记案号索引")
    groups = {}
    for case_id, rule in rules.items():
        layer = manifest["cases"][case_id]["layer"]
        if layer != rule["layer"]:
            raise ValueError(f"评分册分层与公开题卷不符 {case_id}")
        group = groups.setdefault(layer, Counter())
        status, correct = classify(answers[case_id], rule) if case_id in answers else ("missing", False)
        group["fixed_N"] += 1
        group["exact_count"] += int(correct)
        group[status] += 1
    fields = ["fixed_N", "exact_count", "valid", "missing", "abstain", "invalid"]
    result = {}
    for layer, counts in groups.items():
        result[layer] = {field: counts[field] for field in fields}
        result[layer]["accuracy"] = counts["exact_count"] / counts["fixed_N"]
        result[layer]["coverage"] = counts["valid"] / counts["fixed_N"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("verify")
    scorer = sub.add_parser("score")
    scorer.add_argument("--key", type=Path, required=True)
    scorer.add_argument("--answers", type=Path, required=True)
    args = parser.parse_args()
    manifest = load(ROOT / "manifest.json")
    result = verify(manifest)
    if args.action == "score":
        if digest(args.key) != manifest["key_sha256"]:
            raise ValueError("隔离评分册与冻结的 SHA-256 不一致")
        result = grade(load(args.answers), load(args.key), manifest)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
