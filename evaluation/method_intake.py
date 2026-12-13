"""组织者离线登记多种传统共用的事前资料，按每种方法逐项交付其允许使用的字段。"""
from __future__ import annotations

import argparse
from datetime import datetime
import json
from pathlib import Path

import bench

CATALOG = Path(__file__).resolve().parent / "method_support" / "catalog.json"


def resolve(term, catalog):
    entries = {item["id"]: item for item in catalog["entries"]}
    if term in entries:
        return entries[term]
    lookup = term.casefold()
    interface_owners = [row for row in entries.values()
                        if any(key.casefold() == lookup for key in row["public_interface_ids"])]
    if len(interface_owners) == 1:
        return interface_owners[0]
    matches = {row["id"] for row in catalog["name_index"] if row["name"].casefold() == lookup}
    matches.update(row["id"] for row in interface_owners)
    matches.update(row["id"] for row in entries.values()
                   if any(s["method"].casefold() == lookup for s in row["scored_sets"]))
    bench.check(bool(matches), "目录中未登记此名称")
    bench.check(len(matches) == 1, "这个名称涉及多个流派，请指定目录 ID：" + "、".join(sorted(matches)))
    return entries[matches.pop()]


def timestamp(value):
    bench.check(isinstance(value, str), "事前资料须附带时区的时间")
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    bench.check(instant.utcoffset() is not None, "资料时点没有时区")
    return instant


def template(item):
    return {"tradition": item["id"], "name": item["name"], "profile": item["input_profile"],
            "required_inputs": item["required_inputs"], "prepared_fields": item["prepared_fields"],
            "interpretive_material": item["interpretive_material"], "accuracy_task": item["accuracy_task"],
            "public_interface_ids": item["public_interface_ids"]}


def material(bundle, item):
    case = bundle["case_id"]
    bench.check(isinstance(case, str) and bench.ID.fullmatch(case), "需要匿名案号")
    cutoff = timestamp(bundle["information_cutoff"])
    required = item["required_inputs"]
    binding = bundle["bindings"][item["id"]]
    bench.check(set(binding).issubset(required), "包含该方法未登记的材料")
    facts, missing = {}, []
    for field in required:
        if field not in binding:
            missing.append(field)
            continue
        ref = binding[field]
        record = bundle["observations"][ref]
        bench.check(record["case_id"] == case, "原始资料属于另一案例")
        bench.check(record["role"] == "pre_event_input" and record.get("source_ref"),
                    "资料未登记来源和事前输入用途")
        bench.check(record.get("subject_visible") is True, "资料未登记给受试模型使用")
        bench.check(timestamp(record["available_at"]) <= cutoff, "资料出现于截止时点之后")
        bench.check(field in record["permitted_bindings"].get(item["id"], []),
                    "本方法未获该用途的资料，不能跨角色复用")
        value = record["value"]
        bench.public_only(value)
        bench.check(value is not None and value != "" and value != [] and value != {},
                    "已绑定的观测缺少值")
        facts[field] = value
    return {"case_id": case, "tradition": item["id"], "name": item["name"], "facts": facts,
            "missing_fields": missing, "all_required_observations_supplied": not missing,
            "prepared_fields": item["prepared_fields"], "interpretive_material": item["interpretive_material"],
            "public_interface_ids": item["public_interface_ids"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("list")
    sub.add_parser("describe").add_argument("method")
    gather = sub.add_parser("prepare")
    gather.add_argument("method")
    gather.add_argument("bundle", type=Path)
    args = parser.parse_args()
    catalog = bench.read(CATALOG)
    if args.action == "list":
        result = [{"id": row["id"], "name": row["name"]} for row in catalog["entries"]]
    else:
        item = resolve(args.method, catalog)
        result = template(item) if args.action == "describe" else material(bench.read(args.bundle), item)
        if args.action == "describe":
            result["interfaces"] = {key: catalog["published_interfaces"][key]
                                    for key in item["public_interface_ids"]}
            result["scored_sets"] = item["scored_sets"]
            result["case_view_routes"] = item["case_view_routes"]
            result["selected_interface"] = next(
                ({"id": key, **details} for key, details in result["interfaces"].items()
                 if key.casefold() == args.method.casefold()), None)
            result["matching_scored_sets"] = [
                group for group in item["scored_sets"] if group["method"].casefold() == args.method.casefold()
            ]
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
