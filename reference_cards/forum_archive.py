"""图片识别的文字改编。仅打开给定案号的公开资料。"""
import argparse
import json

import bench
from reference_cards.recorded_forum import explain_unit


def packet(archive, case):
    unit = bench.Edition(archive).paper(case)
    result = {**unit, "reference": explain_unit(unit)}
    bench.public_only(result)
    return result


def lookup(unit, path):
    bench.check(isinstance(path, list), "路径须为 JSON 数组")
    value = unit
    for part in path:
        if isinstance(value, dict):
            bench.check(type(part) is str and part in value, "本案无此字段")
        else:
            bench.check(isinstance(value, list) and type(part) is int and 0 <= part < len(value), "本案无此索引")
        value = value[part]
    return value


def main(archive):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", required=True)
    parser.add_argument("--path", help="给定 JSON 路径只读取该字段")
    args = parser.parse_args()
    unit = packet(archive, args.case)
    print(json.dumps(unit if args.path is None else lookup(unit, json.loads(args.path)), ensure_ascii=False, indent=2))
