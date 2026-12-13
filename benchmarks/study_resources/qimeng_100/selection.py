"""Choose the applicable received Zhouyi text by the Yixue Qimeng change-count rules."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from community_cases.engine.yizhan import plate_yizhan


def line_name(hexagram, position):
    digit = "九" if hexagram["bits_bottom_up"][position - 1] == "1" else "六"
    if position == 1:
        return "初" + digit
    if position == 6:
        return "上" + digit
    return digit + "二三四五"[position - 2]


def select(inputs):
    chart = plate_yizhan(inputs)
    moving = chart["moving_positions"]
    if moving is None:
        raise ValueError("必须有确切动位或之卦，不能把动位未载当成静卦")
    stable = [p for p in range(1, 7) if p not in moving]
    first, second = chart["base"], chart["changed"]
    text = chart["texts"]
    if second is None:
        raise ValueError("本卦和之卦均须可复原")

    def judgment(side):
        return dict(卦别="本卦" if side=="base" else "之卦", 卦名=chart[side]["name"],
                    所取="卦辞", 经文=text[side+"_judgment"])

    def line(side, position):
        return dict(卦别="本卦" if side=="base" else "之卦", 卦名=chart[side]["name"],
                    所取="爻辞", 爻位=position, 爻名=line_name(chart[side],position),
                    经文=text[side+"_lines"][position-1])

    count = len(moving)
    readings = []
    annotation = {}
    if count == 0:
        rule = "无动爻，取本卦卦辞，内卦为贞，外卦为悔。"
        readings = [judgment("base")]
        annotation = {"内卦为贞":first["lower"], "外卦为悔":first["upper"]}
    elif count in (1, 2):
        rule = "一爻变，取本卦动爻。" if count==1 else "二爻变，取本卦两动爻，以上位为主。"
        readings = [line("base", p) for p in reversed(moving)]
    elif count == 3:
        # The ten combinations containing the first line precede the ten without it.
        primary = "base" if 1 in moving else "changed"
        other = "changed" if primary == "base" else "base"
        rule = "三爻变，兼取两卦卦辞。本卦为贞，之卦为悔。初爻动则主贞，初爻不动则主悔。"
        annotation = {"三爻变化所属": "前十卦" if 1 in moving else "后十卦",
                      "贞":first["name"], "悔":second["name"]}
        readings = [judgment(primary), judgment(other)]
    elif count in (4, 5):
        rule = "四爻变，取之卦两不变爻，以下位为主。" if count==4 else "五爻变，取之卦唯一不变爻。"
        readings = [line("changed", p) for p in stable]
    elif text["all_moving_special"]:
        rule = "六爻全变，乾取用九，坤取用六。"
        (label, passage), = text["all_moving_special"].items()
        readings = [dict(卦别="本卦", 卦名=first["name"], 所取=label, 经文=passage)]
    else:
        rule = "六爻全变，本卦非乾坤，取之卦卦辞。"
        readings = [judgment("changed")]
    return dict(本卦=first["name"], 之卦=second["name"], 动位自下而上=moving,
                不动位自下而上=stable, 取法=rule, 主读=readings[0], 参读=readings[1:], **annotation)
