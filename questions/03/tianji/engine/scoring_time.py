"""对要求单一应期的题，按持有人提供的月份、日期和相对日核对。"""
from datetime import date
import re


BRANCH = r"[子丑寅卯辰巳午未申酉戌亥]"
STEM = r"[甲乙丙丁戊己庚辛壬癸]"
TOKEN = rf"{STEM}?{BRANCH}"
PART = re.compile(rf"({TOKEN})([月日])")
CIVIL = re.compile(r"(?:(\d{4})[-/.年])?(\d{1,2})[-/.月](\d{1,2})[日号]?")
ALTERNATIVE = re.compile(r"或(?!许|可|然)|二选一|任选|备选")
LIST_SEPARATOR = r"(?:、|,|/|和|与|及|至|到|~|—)"
BRANCH_RANGE = re.compile(rf"({TOKEN})([月日]?)\s*({LIST_SEPARATOR})\s*({TOKEN})([月日])")
DAY_RANGE = re.compile(rf"\d{{1,2}}[日号]?\s*{LIST_SEPARATOR}\s*(?:\d{{1,2}}月)?\d{{1,2}}[日号]")


def single_prediction(text, rule, accepted):
    """返回真、假或待盲审。已列出的多选不按其中某个选项给分。"""
    if text in accepted:
        return True
    if text in rule.get("rejected", []):
        return False
    civil = CIVIL.fullmatch(text)
    if civil:
        target = date.fromisoformat(rule["civil_date"])
        year, month, day = civil.groups()
        try:
            return date(int(year or target.year), int(month), int(day)) == target
        except ValueError:
            return False
    relative = re.fullmatch(r"(?:第([0-9]+)[天日]|起卦(?:后|后的)([0-9]+)[天日]|([0-9]+)[天日]后|([0-9]+)天|([0-9]+))", text)
    if relative:
        offset = next(value for value in relative.groups() if value is not None)
        return int(offset) == rule["days_after_cast"]
    if ALTERNATIVE.search(text) or DAY_RANGE.search(text):
        return False
    for match in BRANCH_RANGE.finditer(text):
        first, first_unit, _, second, second_unit = match.groups()
        different = first[-1] != second[-1] or (len(first) == len(second) == 2 and first != second)
        if (first_unit or second_unit) == second_unit and different:
            return False

    # 月支、日支可并列。忽略分隔符后必须能解释整段文字，否则保留给盲审。
    compact = re.sub(r"[\s、,，()（）]+", "", text)
    fields = PART.findall(compact)
    if not fields or "".join(symbol + unit for symbol, unit in fields) != compact:
        return None
    expected = {"月": rule["month_ganzhi"], "日": rule["day_ganzhi"]}
    for symbol, unit in fields:
        if symbol != expected[unit] and symbol != expected[unit][-1]:
            return False
    return True
