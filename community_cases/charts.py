"""同一问事只使用该案保存的卦及已明确的历法字段。"""
from functools import lru_cache
import json
from pathlib import Path
from engine.paipan import plate
from engine.yizhan import plate_yizhan
from engine.yi_rules import rebuild

def methods(draws, native):
    available = ["yizhan", "xiaochengtu", "yilin"]
    if native == "liuyao":
        available.append("liuyao")
    if all(len(draw["moving_lines"]) == 1 for draw in draws):
        available.append("meihua_single")
    return available

@lru_cache(maxsize=1)
def yilin_pairs():
    path=Path(__file__).resolve().parent / "raw/yilin_passages.json"
    return json.loads(path.read_bytes())["pairs"]

def make(draw, method):
    before, after = draw["base_hex"], draw["changed_hex"]
    moving, calendar = draw["moving_lines"], draw.get("calendar", {})
    if method == "liuyao":
        if not calendar.get("day_ganzhi") or not calendar.get("month_branch"):
            raise ValueError("本例没有纳甲所需的实录日月")
        return plate(before, after, calendar.get("month_ganzhi") or calendar["month_branch"],
                     calendar["day_ganzhi"], year=calendar.get("year"), hour=calendar.get("hour"))
    if method == "yizhan":
        return plate_yizhan({"base_hex":before, "changed_hex":after, "moving_lines":moving})
    built = rebuild(before, after, calendar.get("month_branch"))
    if built["moving_positions"] != moving:
        raise ValueError("原动爻与本变两卦不符")
    if method=="yilin":
        a,b=built["yilin_pair"]
        ref=yilin_pairs()[f"{a:02}-{b:02}"]
        if (ref["base_hex"],ref["changed_hex"],ref["chapter_row"])!=(before,after,built["yilin_location"]["chapter_row"]):
            raise ValueError("易林题栏与本卦变卦不符")
        return {key:ref[key] for key in ("base_hex","changed_hex","king_wen","chapter_row","printed_target","reference_passage","source_leaf","original_notes")}
    if method not in {"xiaochengtu", "meihua_single"} or not built[method]:
        raise ValueError("本盘不具备此法所需的输入")
    return built[method]

