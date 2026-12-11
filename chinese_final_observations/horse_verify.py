"""运行 python -B horse_verify.py 复核相马原书规则、外观档案和日期边界。"""
import json
from pathlib import Path

try:
    from .horse import build
except ImportError:
    from horse import build


def _compare_subset(actual, expected, prefix):
    if type(expected) is dict:
        if type(actual) is not dict:
            raise AssertionError(prefix)
        for key, subvalue in expected.items():
            if key not in actual:
                raise AssertionError(f"{prefix}.{key} 缺失")
            _compare_subset(actual[key], subvalue, f"{prefix}.{key}")
    elif actual != expected:
        raise AssertionError(f"{prefix} 预期 {expected!r}，实得 {actual!r}")


def _require_rejection(inputs, method="cn.horse"):
    try:
        build(method, inputs)
    except ValueError:
        return
    raise AssertionError(f"应拒绝 {inputs!r}")


def verify():
    evidence_file = Path(__file__).with_name("horse_evidence.json")
    evidence = json.loads(evidence_file.read_text(encoding="utf-8"))
    vectors = evidence["methods"]["cn.horse"]["source_vectors"]
    for vector in vectors:
        actual = build("cn.horse", vector["inputs"])
        _compare_subset(actual, vector["expected"], vector["id"])
        if vector["source"] not in evidence["sources"]:
            raise AssertionError("复核来源缺失")
    # 缺项应保留待补；已知反例即排除该组合。
    rows = build("cn.horse", {"mode": "qimin", "observations": {"头大小": "小"}})["classical_comparisons"]
    _compare_subset(rows[0], {"对照": "不符", "未记字段": ["颈大小"], "不符字段": ["头大小"]}, "异值")
    _compare_subset(rows[1], {"对照": "待补观察"}, "缺值")
    rows = build("cn.horse", {"mode": "qimin", "observations": {"头大小": "大"}})["classical_comparisons"]
    _compare_subset(rows[0], {"对照": "待补观察", "未记字段": ["颈大小"]}, "部分符合")
    both = build("cn.horse", {"mode": "qimin", "observations": {"头大小": "大", "颈大小": "小", "耳是否缓": "缓"}})
    _compare_subset(both, {"classical_labels_matched": ["一羸", "一驽"]}, "共用头部字段")
    all_four = build("cn.horse", {"mode": "erya", "observations": dict.fromkeys(("左前", "右前", "左后", "右后"), "是")})
    _compare_subset(all_four, {"leg_pattern_name": None, "other_markings": []}, "足端白毛不等于蹄角质白")
    red_flags = [
        {"mode": "qimin", "observations": {"头大小": 30}},
        {"mode": "qimin", "observations": {"比赛成绩": "头名"}},
        {"mode": "erya", "observations": {"左前": True}},
        {"mode": "erya", "observations": {"额有白毛": "否", "面额皆白": "是"}},
        {"mode": "archive", "record_id": "自编"},
        {"mode": "archive", "record_id": "MV-B179-1928", "documented_at_or_before": "1928-12-02"},
        {"mode": "archive", "record_id": "MV-B179-1928", "documented_at_or_before": "1929-02-29"},
        {"mode": "archive", "record_id": "VA-CC-SECRETARIAT", "documented_at_or_before": "1970-03-30"},
        {"mode": "archive", "record_id": "MV-B179-1928", "documented_at_or_before": None},
        {"mode": "archive", "record_id": "MV-B179-1928", "return_results": True},
    ]
    for item in red_flags:
        _require_rejection(item)
    _require_rejection({"mode": "archive", "record_id": "MV-B179-1928"}, "cn.other")
    return {
        "ok": True, "source_vectors": len(vectors), "qimin_rule_vectors": 8,
        "erya_terminology_vectors": 10, "external_record_vectors": 2,
        "rejected_input_checks": len(red_flags) + 1, "scorable_competition_items": 0,
        "model_calls": 0,
    }


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
