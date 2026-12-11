"""Issue one character-divination paper with independently sourced glyph references."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unicodedata
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from method_support.recorded_practices import build

FIELDS = {"kTotalStrokes", "kAlternateTotalStrokes", "kRSUnicode", "kCangjie", "kMandarin",
          "kCantonese", "kDefinition", "kSimplifiedVariant", "kTraditionalVariant"}
OPERATORS = {"⿰": (2,"左右"),"⿱": (2,"上下"),"⿲": (3,"左中右"), "⿳": (3,"上中下"),
             "⿴": (2,"全包围"),"⿵": (2,"上包围"),"⿶": (2,"下包围"),"⿷": (2,"左包围"),
             "⿸": (2,"左上包围"),"⿹": (2,"右上包围"),"⿺": (2,"左下包围"),"⿻": (2,"交叠")}
SOURCE_FILES = {
    "Unihan-17.0.0.zip": "f7a48b2b545acfaa77b2d607ae28747404ce02baefee16396c5d2d7a8ef34b5e",
    "ids-20240112.txt": "7466c8bd9151f1db5ef247fcbf84d7de4b36a6ec741e793c54972aa3dcbc0af4",
}
REFERENCE = HERE / "glyph_reference.json"
REFERENCE_HASH = HERE / "glyph_reference.sha256"
ORDERS = {"original": "exam.json", "alternate": "exam_swapped.json"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return sha256(data).hexdigest()


def styled(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def read(path):
    return json.loads(path.read_bytes())


def parse_components(description):
    def parse(start):
        if start >= len(description):
            raise ValueError("IDS ended inside an operator")
        operator = description[start]
        if operator not in OPERATORS:
            check(unicodedata.name(operator, "").startswith(("CJK UNIFIED IDEOGRAPH", "CJK COMPATIBILITY IDEOGRAPH")),
                  "Unexpected component in this version")
            return {"部件": operator}, start + 1
        count, name = OPERATORS[operator]
        elements, cursor = [], start + 1
        for _ in range(count):
            node, cursor = parse(cursor)
            elements.append(node)
        return {"结构": name, "部件顺序": elements}, cursor

    result, end = parse(0)
    check(end == len(description), "Residual or unknown IDS fields")
    return result


def radical(value):
    number, count = value.split(".")
    info = {"部首序号": int(number.rstrip("'")), "部外笔画": int(count), "原码": value}
    info["部首"] = unicodedata.normalize("NFKC", chr(0x2F00 + info["部首序号"] - 1))
    return info


def dictionary_rows(characters, unihan_archive, ids_path):
    by_code = {f"U+{ord(glyph):04X}": glyph for glyph in characters}
    fields = {code: {} for code in by_code}
    with zipfile.ZipFile(unihan_archive) as source:
        for file in source.namelist():
            if not (file.startswith("Unihan_") and file.endswith(".txt")):
                continue
            for line in source.read(file).decode("utf-8").splitlines():
                row = line.split("\t")
                if len(row) == 3 and row[0] in fields and row[1] in FIELDS:
                    fields[row[0]][row[1]] = row[2]

    structures = {}
    for line in ids_path.read_text("utf-8-sig").splitlines():
        row = line.split("\t")
        if len(row) == 3 and row[0] in fields:
            check(row[1] == by_code[row[0]] and row[0] not in structures, "IDS identity mismatch")
            structures[row[0]] = row[2]
    check(structures.keys() == fields.keys(), "Missing decompositions in selected source release")
    output = {}
    for code, props in fields.items():
        original = by_code[code]
        mask = {"Unicode": code, "普通话": props["kMandarin"].split(), "粤语": props["kCantonese"].split(),
                "部首与笔画": [radical(r) for r in props["kRSUnicode"].split()],
                "字典总笔画": [int(item) for item in props["kTotalStrokes"].split()],
                "仓颉": props["kCangjie"], "Unihan英文短释": props["kDefinition"],
                "IDS": structures[code], "结构树": parse_components(structures[code])}
        for name, key in (("简体对应", "kSimplifiedVariant"), ("繁体对应", "kTraditionalVariant")):
            if key in props:
                mask[name] = [chr(int(target, 16)) for target in re.findall(r"U\+([A-F0-9]+)", props[key])]
        if "kAlternateTotalStrokes" in props:
            mask["并列笔画来源"] = props["kAlternateTotalStrokes"]
        output[original] = mask
    return output


def rebuild(unihan_archive, ids_path):
    labels = {case["plate"]["原字"] for case in read(HERE / "exam.json")}
    files = dict(zip(SOURCE_FILES, (unihan_archive, ids_path), strict=True))
    for name, path in files.items():
        check(sha(path.read_bytes()) == SOURCE_FILES[name], f"Unexpected upstream edition: {name}")
    return {"edition": "wordtell-character-reference-1", "source_sha256": SOURCE_FILES,
            "characters": dictionary_rows(labels, unihan_archive, ids_path)}


def issue(case, order):
    selected = next(row for row in read(HERE / ORDERS[order]) if row["id"] == case)
    glyph = selected["plate"]["原字"]
    observed = build("character_divination", {"character": glyph, "form": "typed"})
    raw = REFERENCE.read_bytes()
    check(sha(raw) == REFERENCE_HASH.read_text("ascii").strip(), "Glyph reference digest changed")
    reference = json.loads(raw)
    check(reference["source_sha256"] == SOURCE_FILES and glyph in reference["characters"], "Original glyph not indexed")
    output = dict(selected)
    output["plate"] = {**selected["plate"], "原始字形": observed["chart"], "字形查阅": reference["characters"][glyph]}
    return output


def score(paper, opening, choice):
    commitment = read(HERE / "commitment.json")
    key = read(opening)
    answers = key["outcomes"]
    data = json.dumps(answers, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    salt = bytes.fromhex(key["salt"])
    check(len(salt) == 32 and sha(salt + data) == commitment["digest"], "Answer opening changed")
    choices = paper["options"]
    outcome = answers[paper["id"]]
    check(outcome in choices.values(), "Expected answer is not a candidate")
    choice = choices.get(choice, choice)
    if choice in ("", "弃答"):
        state = "abstained"
    elif choice in choices.values():
        state = "correct" if choice == outcome else "incorrect"
    else:
        state = "invalid"
    return {"case_id": paper["id"], "state": state}


def verify():
    cases = [row["id"] for row in read(HERE / "exam.json")]
    check(len(cases) == len(set(cases)) == 5, "Unexpected character case roster")
    for case in cases:
        original, alternate = (issue(case, order) for order in ORDERS)
        old = original.pop("options")
        new = alternate.pop("options")
        check(list(old.values()) == list(new.values())[::-1] and original == alternate, "Choice order changed the glyph or question")
        current = original["plate"]
        check(current["原字"] in read(REFERENCE)["characters"] and current["字形查阅"]["字典总笔画"], "Missing glyph facts")
    return {"cases": len(cases), "orders": 2, "reference_sha256": sha(REFERENCE.read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("verify")
    freeze = actions.add_parser("rebuild-reference")
    freeze.add_argument("--unihan", type=Path, required=True)
    freeze.add_argument("--ids", type=Path, required=True)
    for verb in ("paper", "lookup", "score"):
        action = actions.add_parser(verb)
        action.add_argument("--case", required=True)
        action.add_argument("--order", choices=ORDERS, default="original")
        if verb == "score":
            action.add_argument("--opening", type=Path, required=True)
            action.add_argument("--choice", required=True)
    args = parser.parse_args()
    if args.action == "verify":
        result = verify()
    elif args.action == "rebuild-reference":
        result = rebuild(args.unihan, args.ids)
    else:
        result = issue(args.case, args.order)
        if args.action == "lookup":
            result = result["plate"]["字形查阅"]
        elif args.action == "score":
            result = score(result, args.opening, args.choice.strip())
    sys.stdout.buffer.write(styled(result))


if __name__ == "__main__":
    main()
