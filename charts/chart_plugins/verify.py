"""使用公开固定向量逐方法检查结构与错误处理，运行期间不访问网络。"""

import json
from collections import Counter
from pathlib import Path
from . import build, registry


def verify():
    vectors = json.loads(Path(__file__).with_name("vectors.json").read_bytes())
    entries = registry()["methods"]
    ids = [r["id"] for r in entries]
    withheld = [r["id"] for r in registry()["withheld"]]
    if len(set(ids + withheld)) != registry()["legacy_inventory_count"] or set(ids) != set(vectors):
        raise ValueError("公开目录、保留目录和测试向量数量不一致")
    try:
        build("jiaobei", {"upward_faces": [["flat", "flat"]], "extra": {"champion_answer": "ignored"}})
    except ValueError as error:
        if "裁判" not in str(error):
            raise ValueError("应由输入隔离检查拒绝嵌套的裁判字段") from error
    else:
        raise ValueError("程序接收了含裁判字段的资料")
    checks = []
    for method in ids:
        sample = vectors[method]
        positive = sample["positive"]
        chart = build(method, positive["input"])["chart"]
        for path, expected in positive["expected"].items():
            value = chart
            for part in path.split("."):
                value = value[int(part)] if isinstance(value, list) else value[part]
            if value != expected:
                raise ValueError(f"{method} 的 {path} 应为 {expected!r}，程序给出 {value!r}")
        try:
            build(method, sample["negative"]["input"])
        except ValueError:
            checks.append(
                {
                    "method": method,
                    "expected_fields": len(positive["expected"]),
                    "positive_passed": True,
                    "negative_rejected": True,
                }
            )
        else:
            raise ValueError(f"{method} 接受了应拒绝的原始资料")
    return {
        "methods_verified": len(checks),
        "withheld": len(withheld),
        "by_level": dict(Counter(e["level"] for e in entries)),
        "checks": checks,
    }
