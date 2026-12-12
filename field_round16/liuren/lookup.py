"""按案例编号读取大六壬、金口诀和小六壬的原盘。"""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read_questions(*, supplemental=False):
    filename = "supplemental_exam.json" if supplemental else "exam.json"
    return json.loads((ROOT / filename).read_text(encoding="utf-8"))


def lookup_native_chart(case_id):
    for supplemental in (False, True):
        for case in read_questions(supplemental=supplemental):
            if case["id"] == case_id:
                return {
                    "id": case_id,
                    "method": case["method"],
                    "native_chart": case["native_chart"],
                    "chart_lookup": case["chart_lookup"],
                }
    raise KeyError(case_id)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id")
    args = parser.parse_args()
    try:
        result = lookup_native_chart(args.case_id)
    except KeyError:
        parser.error(f"未找到案号 {args.case_id}")
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
