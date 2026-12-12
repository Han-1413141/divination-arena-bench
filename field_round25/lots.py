"""Reproduce the two numbered systems and annotate the exact recorded text."""
from functools import lru_cache
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"


def label(system, number):
    if type(number) is not int or number < 1:
        raise ValueError("Invalid lot number")
    if system == "六十甲子签":
        if number > 60:
            raise ValueError("Invalid jiazi number")
        group, slot = divmod(number - 1, 6)
        return STEMS[group] + BRANCHES[2 * slot + group % 2]
    if system == "雷雨师关帝百签":
        if number > 100:
            raise ValueError("Invalid Guandi number")
        group, slot = divmod(number - 1, 10)
        return STEMS[group] + STEMS[slot]
    return None


@lru_cache(maxsize=1)
def entries():
    return json.loads((HERE / "lines.json").read_bytes())


def annotate(lots, reference):
    if not lots:
        raise ValueError("Missing draw")
    annotated = []
    for position, item in enumerate(lots, 1):
        sequence = item["verse"]
        system = item["lot_system"]
        if not sequence or (system in ("六十甲子签", "雷雨师关帝百签") and len(sequence) != 4):
            raise ValueError("Incomplete reading")
        calculated = label(system, item["lot_number"])
        printed = item.get("stem_branch")
        if printed and calculated and printed != calculated:
            raise ValueError("Number and source label differ")
        rows = []
        for line_number, text in enumerate(sequence, 1):
            entry = entries()[text]
            if not entry["meaning"] or not entry["keywords"] or any(
                    not term or term not in text or not gloss for term, gloss in entry["keywords"].items()):
                raise ValueError("Unbound word or missing meaning: " + text)
            rows.append(dict(行号=line_number, 原句=text, 释义=entry["meaning"], 词语=entry["keywords"]))
        row = dict(列次=position, 签系=system, 编号=item["lot_number"], 逐句=rows)
        if calculated:
            row["按签系编号复核"] = calculated
        annotated.append(row)
    return dict(判定范围=reference, 签文对照=annotated,
                说明="依所录次序列出。不同签系的编号独立。释义只解释字句，判断现实结果时请结合题意。")
