"""Recompute European geomancy shield charts from the source's four Mothers."""

import argparse
import json
from pathlib import Path


FIGURES = {
    "1111": "Via",
    "1112": "Cauda Draconis",
    "1121": "Puer",
    "1122": "Fortuna Minor",
    "1211": "Puella",
    "1212": "Amissio",
    "1221": "Carcer",
    "1222": "Laetitia",
    "2111": "Caput Draconis",
    "2112": "Conjunctio",
    "2121": "Acquisitio",
    "2122": "Rubeus",
    "2211": "Fortuna Major",
    "2212": "Albus",
    "2221": "Tristitia",
    "2222": "Populus",
}


def make_shield(mothers):
    if len(mothers) != 4 or any(figure not in FIGURES for figure in mothers):
        raise ValueError("四母必须是四个合法的四行点形。")
    positions = list(mothers) + ["".join(row) for row in zip(*mothers)]
    pairs = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12), (13, 14), (1, 15)]
    for first, second in pairs:
        left, right = positions[first - 1], positions[second - 1]
        positions.append("".join("2" if a == b else "1" for a, b in zip(left, right)))
    return positions


def original_seed_to_marks(value):
    if not isinstance(value, int) or not 0 <= value <= 15:
        raise ValueError("四母编码必须是 0 至 15 的整数。")
    return "".join("1" if value & (1 << row_index) else "2" for row_index in range(4))


def make_chart(source_seeds):
    if len(source_seeds) != 4:
        raise ValueError("盘面必须提供四个原始编码。")
    mothers = [original_seed_to_marks(value) for value in source_seeds]
    marks = make_shield(mothers)
    roles = (
        [f"母{i}" for i in range(1, 5)]
        + [f"女{i}" for i in range(1, 5)]
        + [f"侄{i}" for i in range(1, 5)]
        + ["右证人", "左证人", "裁判", "调解者"]
    )
    shield = [
        {"position": i, "role": role, "marks": mark, "figure": FIGURES[mark]}
        for i, (role, mark) in enumerate(zip(roles, marks), start=1)
    ]
    return {
        "tradition": "欧洲地占（Western geomancy）盾盘与顺序布宫",
        "input": {
            "source_mother_encoding": list(source_seeds),
            "four_mothers_in_cast_order": [
                {"marks": mark, "figure": FIGURES[mark]} for mark in mothers
            ],
        },
        "shield": shield,
        "houses_h1_to_h12": [position["figure"] for position in shield[:12]],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "files",
        nargs="*",
        type=Path,
        default=[Path(__file__).resolve().parent / "release" / "cases.jsonl"],
    )
    args = parser.parse_args()
    count = 0
    for file in args.files:
        for line in file.read_text(encoding="utf-8").splitlines():
            case = json.loads(line)
            chart = case["chart"]
            if chart != make_chart(chart["input"]["source_mother_encoding"]):
                raise ValueError(f"{case['case_id']} 的盘面与四母编码不符")
            count += 1
    print(f"{count} 张盾盘及十二宫全部复算一致。")


if __name__ == "__main__":
    main()
