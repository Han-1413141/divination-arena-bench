"""Issue a single frozen case with precomputed data and optional attached stimulus."""

from __future__ import annotations

import argparse
import base64
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from bench import Edition

PLAN = HERE / "forms_manifest.json"
SEED = "field-v0.11.0-option-order-1"
JP_VIEWS = ("yizhan", "xiaochengtu", "yilin", "meihua_single")


def read(relative):
    return json.loads((HERE / relative).read_bytes())


def freeze_hash(value):
    return sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8")).hexdigest()


def checked(path, expected):
    data = (HERE / path).read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen data differs: {path}")
    return data


def source_index():
    index = {}

    def add(case_id, source, method, data, views=None):
        if case_id in index:
            raise ValueError(f"Duplicate case ID: {case_id}")
        index[case_id] = {"source": source, "method": method, "data": data, "views": views or (method,)}

    for case_id, row in read("astro/manifest.json")["questions"].items():
        add(case_id, "astro", row["method"], row)
    for row in read("cards/public/manifest.json")["case_rows"]:
        add(row["case_id"], "cards", row["method"], row)
    for row in read("rare/exam.json"):
        add(row["id"], "rare", row["method"], row)
    row = read("contests/original.json")
    add(row["id"], "contests", "daliuren", row)
    for case_id, row in read("europe/papers.json").items():
        add(case_id, "europe", "french_cartomancy", row)
    for row in read("english_yi/manifest.json")["case_rows"]:
        available = tuple(row["views"])
        add(row["case_id"], "english_yi", "yizhan", row, available)
    jp = {}
    for view in JP_VIEWS:
        path = f"japan/public/{view}/original/manifest.json"
        if (HERE / path).is_file():
            jp[view] = {row["id"]: row for row in read(path)["cases"]}
    for case_id, row in jp["yizhan"].items():
        add(case_id, "japan", "yizhan", row, tuple(view for view in jp if case_id in jp[view]))
    return index


def options_list(options):
    if isinstance(options, dict):
        return [options[letter] for letter in sorted(options)]
    return options


@lru_cache(maxsize=8)
def japanese_edition(path):
    return Edition(path)


def render(case_id, record, view, physical):
    d = record["data"]
    context, reference, media = "", None, None
    source = record["source"]
    if source == "japan":
        order = "original" if physical == "A" else "reordered"
        model = japanese_edition(HERE / "japan/public" / view / order).paper(case_id)
        form = model["form"]
        item, = form["questions"]
        prompt, context, options, chart = item["prompt"], form["context"], item["options"], model["chart"]
    elif source == "cards":
        choice = d["forms"][physical]
        model = json.loads(checked("cards/public/" + choice["path"], choice["sha256"]))
        context, chart = model["context"], model["chart"]
        prompt, options = model["question"]["prompt"], model["question"]["options"]
        stimulus = model.get("mask", {})
        if stimulus.get("asset"):
            media_data = checked("cards/public/" + stimulus["asset"], stimulus["sha256"])
            media = {"media_type": "image/png", "sha256": stimulus["sha256"],
                     "base64": base64.b64encode(media_data).decode("ascii")}
        elif stimulus.get("description"):
            reference = {"original_mask_description": stimulus["description"]}
    elif source == "astro":
        model = json.loads(checked(f"astro/papers/{case_id}.json", d["sha256"]))
        form = model["form"]
        prompt, context, chart = form["stem"], form["context"], model["chart"]
        options = form["options"] if physical == "A" else form["options"][::-1]
    elif source == "europe":
        prompt, options, chart = d["question_zh"], d["forms"][physical], d["cards_left_to_right"]
        mapping = read("europe/card_reference.json")
        names = {card["card"] if isinstance(card, dict) and "card" in card else card for card in chart}
        reference = {name: meaning for name, meaning in mapping.items() if name in names}
    elif source == "contests":
        model = d if physical == "A" else read("contests/shuffled.json")
        prompt, options, chart = model["question"], model["options"], model["chart"]
        context = {"问事者年命地支": model["birth_year_branch"]}
    elif source == "rare":
        model = d if physical == "A" else next(r for r in read("rare/exam_swapped.json") if r["id"] == case_id)
        prompt, options, chart = model["question"], model["options"], model["plate"]
        if "原字" in chart:
            dictionary = read("rare/glyph_lookup.json")["characters"]
            reference = {chart["原字"]: dictionary[chart["原字"]]}
    else:
        entry = d["views"][view][physical]
        model = json.loads(checked("english_yi/" + entry["path"], entry["sha256"]))
        prompt, options, chart = model["question"], model["options"], model["chart"]
        reference = model.get("reference")

    selected = options_list(options)
    if len(selected) < 2 or any(not isinstance(option, str) for option in selected) or len(set(selected)) != len(selected):
        raise ValueError(f"Invalid option text in {case_id}")
    paper = {"case_id": case_id, "method": view, "question": prompt, "chart": chart,
             "options": dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", selected))}
    if context:
        paper["context"] = context
    if reference:
        paper["reference"] = reference
    if media:
        paper["media"] = [media]
    return paper


def make_plan(index):
    partition = defaultdict(list)
    for case_id, record in index.items():
        partition[record["method"]].append(case_id)
    rows = []
    for method, ids in sorted(partition.items()):
        case_order = sorted(ids, key=lambda case_id: sha256(f"{SEED}:{case_id}".encode("utf-8")).digest())
        for position, case_id in enumerate(case_order):
            record = index[case_id]
            row = {"case_id": case_id, "source": record["source"], "native_method": method, "views": {}}
            for view in record["views"]:
                physical = ("A", "B") if position % 2 == 0 else ("B", "A")
                baseline, alternate = (render(case_id, record, view, form) for form in physical)
                a, b = baseline["options"], alternate["options"]
                if a == b or set(a.values()) != set(b.values()):
                    raise ValueError(f"Options did not rotate faithfully: {case_id}/{view}")
                if {k: v for k, v in baseline.items() if k != "options"} != {
                    k: v for k, v in alternate.items() if k != "options"
                }:
                    raise ValueError(f"The question or chart changed under option rotation: {case_id}/{view}")
                row["views"][view] = {
                    "baseline": {"physical_form": physical[0], "sha256": freeze_hash(baseline)},
                    "reordered": {"physical_form": physical[1], "sha256": freeze_hash(alternate)},
                }
            rows.append(row)
    return {
        "edition": "field-v0.11.0", "order_seed": SEED, "cases": len(rows),
        "view_count": sum(len(row["views"]) for row in rows),
        "groups": dict(sorted(Counter(row["source"] for row in rows).items())),
        "rows": sorted(rows, key=lambda row: row["case_id"]),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="operation", required=True)
    for operation in ("freeze", "verify", "list"):
        commands.add_parser(operation)
    for operation in ("paper", "lookup"):
        command = commands.add_parser(operation)
        command.add_argument("--case", required=True)
        command.add_argument("--view")
        command.add_argument("--form", choices=("baseline", "reordered"), default="baseline")
    args = parser.parse_args()
    index = source_index()
    if args.operation in ("verify", "freeze"):
        rebuilt = make_plan(index)
        if args.operation == "freeze":
            with PLAN.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(rebuilt, f, ensure_ascii=False, sort_keys=True, indent=2)
                f.write("\n")
        require_plan = read(PLAN.name)
        if require_plan != rebuilt:
            parser.error("与冻结出卷计划不一致")
        value = {k: v for k, v in rebuilt.items() if k != "rows"}
    elif args.operation == "list":
        value = read(PLAN.name)
    else:
        rows = {row["case_id"]: row for row in read(PLAN.name)["rows"]}
        if args.case not in rows:
            parser.error("未知案号")
        row = rows[args.case]
        view = args.view or row["native_method"]
        if view not in row["views"]:
            parser.error("本案无此术数的原盘或换盘")
        chosen = row["views"][view][args.form]
        value = render(args.case, index[args.case], view, chosen["physical_form"])
        if freeze_hash(value) != chosen["sha256"]:
            parser.error("题材、盘面或选项与冻结内容不符")
        if args.operation == "lookup":
            value = {k: v for k, v in value.items() if k in ("case_id", "method", "chart", "reference")}
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
