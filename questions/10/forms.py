"""Issue one precomputed paper from modern field edition 10."""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from bench import Edition

JAPANESE_VIEWS = ("yizhan", "xiaochengtu", "yilin", "meihua_single")
ORDER_SEED = "field-v0.10.0-option-order-1"
SCHEDULE = HERE / "forms_manifest.json"


def read(path):
    return json.loads(path.read_bytes())


def encoded(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def parse_source_cases():
    cases = {}

    def add(case_id, method, group, metadata=None):
        if case_id in cases:
            raise ValueError(f"Duplicate source case ID: {case_id}")
        cases[case_id] = {"group": group, "method": method, "metadata": metadata}

    for group, file, methods in (
        ("cards", "cards/public/manifest.json", "case_rows"),
        ("japan", "japan/public/yizhan/original/manifest.json", "cases"),
        ("rare", "rare/exam.json", None),
    ):
        data = read(HERE / file)
        for case in data[methods] if methods else data:
            add(case.get("case_id", case.get("id")), case["method"], group, case)
    for case_id, case in read(HERE / "astro/manifest.json")["questions"].items():
        add(case_id, case["method"], "astro", case)
    case = read(HERE / "europe/paper.json")
    add(case["case_id"], case["method"], "europe", case)
    return cases


def read_frozen(path, expected):
    data = path.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen source file changed: {path.name}")
    return json.loads(data)


def paper(case_id, case, view, physical_form):
    details = None
    folder = HERE / case["group"]
    metadata = case["metadata"]
    if case["group"] == "cards":
        entry = metadata["forms"][physical_form]
        data = read_frozen(folder / "public" / entry["path"], entry["sha256"])
        question, context = data["question"]["prompt"], data["context"]
        options, chart = data["question"]["options"], data["chart"]
    elif case["group"] == "japan":
        order = "original" if physical_form == "A" else "reordered"
        data = Edition(folder / "public" / view / order).paper(case_id)
        context, chart = data["form"]["context"], data["chart"]
        item, = data["form"]["questions"]
        question, options = item["prompt"], item["options"]
    elif case["group"] == "rare":
        path = folder / ("exam.json" if physical_form == "A" else "exam_swapped.json")
        data = next(row for row in read(path) if row["id"] == case_id)
        question, context, options, chart = data["question"], "", list(data["options"].values()), data["plate"]
        if "原字" in chart:
            entries = read(folder / "glyph_lookup.json")["characters"]
            characters = [chart["原字"]]
            if "同帖对照问题" in chart:
                characters.append(chart["同帖对照问题"]["原字"])
            details = {character: entries[character] for character in characters}
    elif case["group"] == "europe":
        question, context, options = metadata["question_zh"], "", metadata["forms"][physical_form]
        chart = metadata["cards_left_to_right"]
        details = read(folder / "card_reference.json")
    else:
        data = read_frozen(folder / "papers" / f"{case_id}.json", metadata["sha256"])
        question, context, chart = data["form"]["stem"], data["form"]["context"], data["chart"]
        options = data["form"]["options"] if physical_form == "A" else data["form"]["options"][::-1]
    if len(options) < 2 or any(not isinstance(option, str) for option in options) or len(set(options)) != len(options):
        raise ValueError(f"Invalid option text: {case_id}")
    payload = {
        "case_id": case_id,
        "method": view,
        "context": context,
        "question": question,
        "options": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", options)),
        "chart": chart,
    }
    if details is not None:
        payload["reference"] = details
    return payload


def schedule(cases):
    by_method = defaultdict(list)
    for case_id, case in cases.items():
        by_method[case["method"]].append(case_id)
    entries = []
    for method, ids in sorted(by_method.items()):
        ordered = sorted(ids, key=lambda case_id: sha256(f"{ORDER_SEED}:{case_id}".encode("utf-8")).digest())
        for index, case_id in enumerate(ordered):
            case = cases[case_id]
            views = JAPANESE_VIEWS if case["group"] == "japan" else (method,)
            base, reversed_order = ("B", "A") if index % 2 else ("A", "B")
            entry = {"case_id": case_id, "native_method": method, "group": case["group"], "views": {}}
            for view in views:
                main = paper(case_id, case, view, base)
                alternate = paper(case_id, case, view, reversed_order)
                main_options, alternate_options = main.pop("options"), alternate.pop("options")
                if set(main_options.values()) != set(alternate_options.values()) or main_options == alternate_options:
                    raise ValueError(f"Rotation failed or changed the available answers: {case_id}/{view}")
                if main != alternate:
                    raise ValueError(f"Rotation changed the original question or chart: {case_id}/{view}")
                entry["views"][view] = {
                    "baseline": {"physical_form": base, "sha256": sha256(encoded({**main, "options": main_options})).hexdigest()},
                    "reordered": {"physical_form": reversed_order,
                                  "sha256": sha256(encoded({**alternate, "options": alternate_options})).hexdigest()},
                }
            entries.append(entry)
    return {
        "edition": "field-v0.10.0",
        "order_seed": ORDER_SEED,
        "native_cases": len(cases),
        "method_counts": dict(sorted(Counter(case["method"] for case in cases.values()).items())),
        "rows": sorted(entries, key=lambda row: row["case_id"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="task", required=True)
    commands.add_parser("verify")
    commands.add_parser("freeze")
    commands.add_parser("list")
    for name in ("paper", "lookup"):
        command = commands.add_parser(name)
        command.add_argument("--case", required=True)
        command.add_argument("--view")
        command.add_argument("--form", choices=("baseline", "reordered"), default="baseline")
    args = parser.parse_args()
    cases = parse_source_cases()
    if args.task in ("verify", "freeze"):
        frozen = schedule(cases)
        if args.task == "freeze":
            with SCHEDULE.open("x", encoding="utf-8", newline="\n") as handle:
                json.dump(frozen, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
        if read(SCHEDULE) != frozen:
            raise SystemExit("Forms differ from the frozen assignment.")
        answer = {"cases": len(cases), "views": sum(len(row["views"]) for row in frozen["rows"])}
    elif args.task == "list":
        answer = read(SCHEDULE)
    else:
        indexed = {row["case_id"]: row for row in read(SCHEDULE)["rows"]}
        if args.case not in indexed:
            parser.error("未知案号")
        record = indexed[args.case]
        default_view = "yizhan" if record["group"] == "japan" else record["native_method"]
        view = args.view or default_view
        if view not in record["views"]:
            parser.error("该案没有此术数的预排盘")
        spec = record["views"][view][args.form]
        answer = paper(args.case, cases[args.case], view, spec["physical_form"])
        if sha256(encoded(answer)).hexdigest() != spec["sha256"]:
            parser.error("题面与冻结版不符")
        if args.task == "lookup":
            answer = {key: value for key, value in answer.items() if key in ("case_id", "method", "chart", "reference")}
    print(json.dumps(answer, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
