"""Offer one Kipper record at a time with optional offline reference material."""
from copy import deepcopy
from field_round32.reference.kipper32 import assist, CARDS

VIEWS = ("native", "draw_only", "question_only")


def require(condition, text):
    if not condition:
        raise ValueError(text)


def lookup(number):
    require(type(number) == int and number in CARDS, "Unknown Kipper number")
    return dict(number=number, **CARDS[number])


def paper(row, view):
    require(view in VIEWS and row["method"] == "kipper", "Unknown condition")
    public = {key: row[key] for key in ("case_id", "method", "question")}
    if view == "question_only":
        return public
    chart = deepcopy(row["chart"])
    if view == "native":
        chart["reference"] = assist(row["chart"])
    public["chart"] = chart
    return public
