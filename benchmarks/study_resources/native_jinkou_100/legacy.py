"""金口诀历史原课。仅 private_grades 访问外置裁判目录。"""
from __future__ import annotations

import hashlib
import hmac
import json
import re
from pathlib import Path


_HERE = Path(__file__).resolve().parent
_PUBLIC = _HERE.parents[1]
if _HERE.name == "field31_jinkou_legacy":
    _PUBLIC = _HERE.parents[2] / "github_release" / "divination-arena-bench-source-data"
_BOOKS = {10: ('field_round10/rare',
      {'commitment.json': '722938d2723b8516d5ed1dfde784eeb7c435dfcc34a750565b94e85fab1c7a2a',
       'exam.json': '4821e8574f08012a5c9c0de41249ff447718e2d9f2453697f929a925c4d6780d',
       'exam_swapped.json': '616901d4a353133e0761a6830b1316fc6e2c7924575e2e62df5fa8f4906a5677'}),
 13: ('field_round13/rare',
      {'commitment.json': 'c6f4bac6b6d85104636839304d34872cad8a5d30f24e7541dda7a601abaf4e04',
       'exam.json': '7b557bd98176c70d867fe528f3676f02cff2366983e948f7554fc8a9d3e72432',
       'exam_swapped.json': 'acd4ec5b795c00b6ec51dbba64932e06b92f92205f430e766a54b33ba31f8c15'}),
 16: ('field_round16',
      {'commitment.json': '6a6c882bbe0acfdd74a2f0897f0998ecdc252d472666a0794e6de21c1cc41d44',
       'liuren/exam.json': 'f2e17284ae853e6926e81f878521836e3b6d5c62ff99d3f22a095880d97e46a2',
       'manifest.json': 'a75144d6307b630afc701f825a0d3d7457c42e94a9f25eeb6f83fe9b19299c7e'}),
 20: ('field_round20',
      {'cases.json': 'ac3ed38d48358936984078da7ab95de57f1ce73b78a0cb63bb1407e93014f3ea',
       'commitment.json': '4852e0a9b330572cbd2be88ea88a92b2fe3de9e0ba78edd6773332440f4a4bb8',
       'manifest.json': '6bd6a9f52157f4e3a2265e90986b58c697f726bd9a064da0209522f7fc0b0fa2'}),
 21: ('field_round21',
      {'cases.json': '07c5740801ef869ee20ded2bb4ba941c854043fbfdca62431f04e026b212d32c',
       'commitment.json': '0bbbf2ced6a2a334192dc2cd5a9be31411041420bfc7f2aef907a5172a425de7',
       'manifest.json': '75e51bc1a8e59e13ed5874b22dc72155bb4c487919b87116cc89e100fc6fe8ba'}),
 22: ('field_round22',
      {'cases.json': '3120bbca35f46efbd53e95e12f50a5b622b8e69bfffa706b44d512a09acb7889',
       'commitment.json': '040d0ea808ae693635a84d1588372e5982c9c329b18c208f13c117720547a6df',
       'manifest.json': 'bd22191be65a77935b0f7ec6595ad31b749bdf060a9519a030125fe98f0f1e6d'}),
 24: ('field_round24',
      {'cases.json': '5cac18f184c146650e6ec731c9462d8517894de4fd6dfb073d35ff02542eff86',
       'commitment.json': 'c3c8dbc2109fc4bf456c6f89d9734e4b7a95e0e99f3927bebbb856af0b7904f1',
       'manifest.json': 'b95648d3f0b6a6045e4a147d2becb4c79802a09e719abe411341294eb2c0df87'})}
_SOURCE_HASH = "d2c67742644cbc1995e04f885ce6760adad235a9870df657cba9b7ec1e23f71b"


def _unique(pairs):
    result = {}
    for name, value in pairs:
        if name in result:
            raise ValueError("JSON 字段重复")
        result[name] = value
    return result


def _compact(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def _check(raw, expected):
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected):
        raise ValueError("文件或题面与原卷摘要不符")


def _read(path, expected):
    raw = path.read_bytes()
    _check(raw, expected)
    return json.loads(raw, object_pairs_hook=_unique)


def _public(number, name):
    directory, checksums = _BOOKS[number]
    return _read(_PUBLIC / directory / name, checksums[name])


def _spirit(text):
    return {"pillar": text[:2], "name": text[2:].strip("（）")}


def _early(number, row):
    plate = row["plate" if number == 10 else "原载盘"]
    chart = dict(human_stem=plate["人元"], noble_spirit=_spirit(plate["贵神"]),
                 general_spirit=_spirit(plate["将神"]), earth_branch=plate["地分"])
    ref = dict(cast_local_time=None, time_zone=None, precision="hour_branch",
               time_zone_basis="原卷未确认起课时区，未补分钟。",
               recorded_earth_branch=plate["地分"], derived_fields=[])
    if number == 10:
        pillars = plate["四柱（年、月、日、时）"]
        general = plate["月将"]
        chart["void_branches"] = plate["日空"]
        ref.update(recorded_plate=plate, recorded_day_night=plate["昼夜"],
                   month_general_basis=plate["月将口径"],
                   recorded_noble_rule=plate["天乙贵人"] + "，" + plate["贵人顺逆"])
    else:
        info = row["input"]
        date, time = info["时间"].split()
        pillars = info.get("干支", "").split()
        general = info["月将"]
        ref.update(recorded_input=info, recorded_plate=plate, recorded_date=date,
                   recorded_time=time, day_stem=info["日干"], hour_branch=info["时支"],
                   earth_branch_basis=info["地分依据"],
                   rule_checks=row["可独立复算字段"])
        if time.endswith("点多"):
            ref["precision"] = "approximate_hour"
        if not pillars:
            ref["recorded_convention"] = "原载兼用奇门遁甲，原卷日干按公历计算，未载完整四柱和月将。"
    if pillars:
        chart["pillars"] = dict(zip(("year", "month", "day", "hour"), pillars, strict=True))
        ref["pillars"] = chart["pillars"].copy()
    if general:
        ref["month_general"] = chart["month_general"] = general
    return dict(case_id=row["id"], method="jinkoujue", chart=chart, reference=ref,
                question=row["question" if number == 10 else "prompt"], options=row["options"])


def _sixteenth(rows, plan):
    # 原版按术式、选项数各自轮换，三宗金口诀均为四选一。
    def sort_key(row):
        return hashlib.sha256((plan["version"] + row["id"]).encode()).hexdigest()

    for offset, row in enumerate(sorted(rows, key=sort_key)):
        chart = row["native_chart"]
        ref = dict(row["chart_lookup"])
        ref["time_zone_basis"] = "论坛使用东八区，起课地时区未独立确认。"
        ref["branches"] = {branch: element for element, group in
                           zip("水木火金土", ("子亥", "寅卯", "巳午", "申酉", "辰戌丑未"), strict=True)
                           for branch in group}
        ref["four_positions"] = {"人元": chart["human_stem"], "贵神": chart["noble_spirit"],
                                 "将神": chart["general_spirit"], "地分": chart["earth_branch"]}
        ref["active_position"] = ref["four_positions"][chart["use_line"]]
        choices = [row["options"][letter] for letter in "ABCD"]
        options = dict(zip("ABCD", choices[offset:] + choices[:offset], strict=True))
        packet = dict(case_id=row["id"], method=row["method"], chart=chart, reference=ref,
                      question=row["question"], options=options)
        _check(_compact(packet) + b"\n", plan["rows"][row["id"]]["forms"]["baseline"])
        yield packet


def _papers(number):
    if number in (10, 13):
        proof = _public(number, "commitment.json")
        for key in ("exam", "exam_swapped"):
            if proof[key + "_sha256"] != _BOOKS[number][1][key + ".json"]:
                raise ValueError("双卷摘要不符")
        return [_early(number, row) for row in _public(number, "exam.json")
                if row.get("method", row.get("术式")) in ("大六壬金口诀", "金口诀")]
    if number == 16:
        rows = [r for r in _public(number, "liuren/exam.json") if r["method"] == "jinkoujue"]
        return list(_sixteenth(rows, _public(number, "manifest.json")))
    return [r for r in _public(number, "cases.json") if r["method"] == "jinkoujue"]


def legacy() -> list[dict]:
    """按历史登记顺序返回 34 宗，来源字段不进入试题。"""
    sources = _read(_HERE / "sources_legacy.json", _SOURCE_HASH)
    papers = {}
    for number in _BOOKS:
        for row in _papers(number):
            case = row["case_id"]
            options = row["options"]
            if case in papers or sources[case]["release"] != f"field-v0.{number}.0":
                raise ValueError("原卷或题号不符")
            if list(options) != list("ABCD"[:len(options)]) or not 2 <= len(set(options.values())) == len(options):
                raise ValueError("选项标签或内容不符")
            papers[case] = row
    if len(papers) != 34 or papers.keys() != sources.keys():
        raise ValueError("原卷金口诀题号与索引不符")
    return [papers[case] for case in sources]


def _early_grades(judge, number, proof):
    name = "key.json" if number == 10 else "answer_key.json"
    path = judge.parent / "sources" / "github_publication" / f"field{number}_rare" / "judge" / name
    holder = json.loads(path.read_bytes(), object_pairs_hook=_unique)
    if (set(holder) != {"salt", "outcomes"} or not isinstance(holder["outcomes"], dict)
            or not re.fullmatch("[0-9a-fA-F]{64}", holder["salt"])):
        raise ValueError("加盐原件格式不符")
    outcomes = holder["outcomes"]
    _check(bytes.fromhex(holder["salt"]) + _compact(outcomes), proof["digest"])
    for name in ("exam.json", "exam_swapped.json"):
        rows = _public(number, name)
        if len(rows) != len(outcomes) or {row["id"] for row in rows} != outcomes.keys():
            raise ValueError("原卷题号不符")
        if any(outcomes[row["id"]] not in row["options"].values() for row in rows):
            raise ValueError("原卷判分内容与选项不符")
    return outcomes


def _open(judge, number):
    proof = _public(number, "commitment.json")
    if number in (10, 13):
        return _early_grades(judge, number, proof)
    plan = _public(number, "manifest.json")
    if proof["opening_sha256"] != plan["opening_sha256"]:
        raise ValueError("原卷清单与承诺不符")
    book = _read(judge / f"field{number}/opening.json", proof["opening_sha256"])
    ids = set(plan["rows"]) if number == 16 else {r["event_id"] for r in plan["text_rows"]}
    if book["version"] != f"field-v0.{number}.0" or book["results"].keys() != ids:
        raise ValueError("外置原件与原卷版本或范围不符")
    return book["results"]


def private_grades(judge: Path) -> dict[str, str]:
    """仅供本机裁判使用。核对各批原承诺，返回案号到原选项文字。"""
    judge = Path(judge).resolve(strict=True)
    papers = legacy()
    grades = {}
    for number in _BOOKS:
        book = _open(judge, number)
        for row in papers:
            case = row["case_id"]
            if not case.startswith(f"F{number}"):
                continue
            if case in grades or book.get(case) not in row["options"].values():
                raise ValueError("案号重复或原判与题面选项不符")
            grades[case] = book[case]
    if len(grades) != len(papers):
        raise ValueError("开封题数不符")
    return grades
