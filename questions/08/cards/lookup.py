import argparse
import json
from pathlib import Path

PUBLIC = Path(__file__).resolve().parent / "public"


def main():
    parser = argparse.ArgumentParser(description="查询当前题目的原始牌序和辅助牌义")
    parser.add_argument("case_id")
    parser.add_argument("--form", choices=("A", "B", "C"), default="A")
    args = parser.parse_args()
    manifest = json.loads((PUBLIC / "manifest.json").read_bytes())
    row = next((item for item in manifest["case_rows"] if item["case_id"] == args.case_id), None)
    if row is None:
        parser.error(f"未知题目 {args.case_id}")
    packet = json.loads((PUBLIC / row["forms"][args.form]["path"]).read_bytes())
    print(json.dumps({"case_id": args.case_id, "method": packet["method"], "chart": packet["chart"]},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
