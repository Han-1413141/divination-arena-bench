"""只读载入已发行的 72 宗 Vera Sibilla，占例题面与外置评分分开。"""
from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path


_HERE = Path(__file__).resolve().parent
_PUBLIC = _HERE.parents[1]
if _HERE.name == "field28_sibilla_bridge":
    _PUBLIC = _HERE.parents[2] / "github_release" / "divination-arena-bench-source-data"

# 只固定原卷的公开文件。第一批逐案摘要在已固定的清单中。
_BOOKS = {1: ('field_editions/italian-sibilla',
     {'commitment.json': '013fe51756dd0b97a5bc981ec759ff0b41d8e08d0da5e82201323752512f6ed0',
      'manifest.json': '32ab4245452b3ed7e0ec5dea2fed23989c098fd4c638d326e25ea868c2c42518'}),
 10: ('field_round10/europe',
      {'commitment.json': 'f36e25ebfa7bb75874d0609dd7c9d9c4ef3afa7fd9997532d8019908d41adceb',
       'paper.json': '0ad51e2a53ab07c337d7fba6dabe8bca25a32a5a7e1a6ebf5be540ed39452281',
       'card_reference.json': '25f7ea1f4e2fa832abf76028c7918668a052d7614557bd9a009c0c74cb69ba71'}),
 12: ('field_round12/europe',
      {'commitment.json': 'e06db014cc7bbcac653271721d169677a6f5f92f17dd982ea28ba099d11ed495',
       'papers.json': 'd55179150c06a905c5414faaf67d0e7051cd69d76031fbfd8d9427123df3254c',
       'card_reference.json': '52595e7501821188c6a6237767da0d67d781953e7ec8004cdd595a27178f63a3'}),
 15: ('field_round15/europe',
      {'commitment.json': '1f4cdff90e5e18da5f1a627d780162b989792057b507c3db94fd777d8fb177b2',
       'cases.jsonl': '3fb47b7bda27f4137f527d81a480144ceec96e2e2ef925551b637de6ba29e1b0',
       'manifest.json': 'b4a1965332ca500da190847e9548ddea7ced201465ee925df4517d5f3c7ebd63',
       'card_meanings.json': 'e4c5f7a38bbef4800fd46eef323ad37ff3efbd5391628b2e89efe3b2251b6480'}),
 24: ('field_round24',
      {'commitment.json': 'c3c8dbc2109fc4bf456c6f89d9734e4b7a95e0e99f3927bebbb856af0b7904f1',
       'cases.json': '5cac18f184c146650e6ec731c9462d8517894de4fd6dfb073d35ff02542eff86'}),
 25: ('field_round25',
      {'commitment.json': 'a7bbc6e38dab8d8878896387ca2f0954a785a3e132a9b79e41c109419eb910ef',
       'cases.json': 'b7f52c4e2afc1555617c17e5bfe27336d226d460d1306e6bd8e874d96b452176'})}


def _unique(items):
    doc = {}
    for name, value in items:
        if name in doc:
            raise ValueError("JSON 对象含重复字段")
        doc[name] = value
    return doc


def _checked(path: Path, expected: str, prefix: bytes = b""):
    raw = path.read_bytes()
    if not hmac.compare_digest(hashlib.sha256(prefix + raw).hexdigest(), expected):
        raise ValueError(f"{path.name} 的摘要不符")
    if path.suffix == ".jsonl":
        return [json.loads(line, object_pairs_hook=_unique) for line in raw.splitlines()]
    return json.loads(raw, object_pairs_hook=_unique)


def _read(number, name):
    directory, hashes = _BOOKS[number]
    return _checked(_PUBLIC / directory / name, hashes[name])


def _packet(identifier, question, chart, reference, options):
    if isinstance(options, list):
        options = dict(zip("ABCD"[:len(options)], options, strict=True))
    if list(options) != list("ABCD"[:len(options)]) or not 2 <= len(set(options.values())) == len(options):
        raise ValueError("选项重复或标签不符")
    return dict(case_id=identifier, method="vera_sibilla", question=question,
                chart=chart, reference=reference, options=options)


def _first():
    for entry in _read(1, "manifest.json")["cases"]:
        path = _PUBLIC / _BOOKS[1][0] / entry["path"]
        unit = _checked(path, entry["sha256"])
        form = unit["form"]
        question, = form["questions"]
        if unit["method"] != "vera_sibilla" or unit["case_id"] != entry["id"] or question["id"] != "Q1":
            raise ValueError("首批题号或牌种不符")
        chart = unit["chart"]
        reference = chart.pop("reference_cards")
        yield _packet(entry["id"], form["context"] + "\n" + question["prompt"],
                      chart, reference, question["options"])


def _trio(number):
    item = _read(10, "paper.json") if number == 10 else _read(12, "papers.json")["F12-EU-11"]
    cards = item["cards_left_to_right"]
    chart = {"cards_left_to_right": cards}
    if "notes_zh" in item:
        chart["notes_zh"] = item["notes_zh"]
    definitions = _read(number, "card_reference.json")
    names = [c["name"] if isinstance(c, dict) else c.removesuffix(" R.") for c in cards]
    return _packet(item["case_id"], item["question_zh"], chart,
                  {name: definitions[name] for name in names}, item["forms"]["A"])


def _fifteenth():
    # 原卷在同选项数的题中按固定顺序轮换。复现原版 baseline 后再移动说明字段。
    manifest = _read(15, "manifest.json")
    meanings = _read(15, "card_meanings.json")
    rows = _read(15, "cases.jsonl")
    def sort_key(row):
        return hashlib.sha256((manifest["edition"] + row["case_id"]).encode()).hexdigest()

    count = {2: 0, 3: 0}
    for row in sorted(rows, key=sort_key):
        case_id = row["case_id"]
        chart = {k: row[k] for k in ("cut_cards", "cards") if k in row}
        names = row.get("cut_cards", []) + row["cards"]
        reference = {name: meanings["cards"][name] for name in sorted(set(names))}
        options = row["options"]
        n = len(options)
        offset = count[n] % n
        count[n] += 1
        packet = _packet(case_id, row["question_zh"], chart, reference,
                         options[offset:] + options[:offset])
        original = dict(packet, reading_order=meanings["usage_zh"])
        raw = json.dumps(original, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
        if hashlib.sha256(raw.encode()).hexdigest() != manifest["rows"][case_id]["baseline"]:
            raise ValueError("第 15 批原式题面不符")
        chart["reading_order"] = meanings["usage_zh"]
        yield packet


def _cases(number):
    if number == 1:
        return list(_first())
    if number == 15:
        return list(_fifteenth())
    if number in (10, 12):
        return [_trio(number)]
    return [row for row in _read(number, "cases.json") if row["method"] == "vera_sibilla"]


def legacy() -> list[dict]:
    """公开题面。无需来源目录、答案或网络。"""
    papers = [paper for number in _BOOKS for paper in _cases(number)]
    if len(papers) != 72 or len({r["case_id"] for r in papers}) != 72:
        raise ValueError("题号重复或题数不符")
    return papers


def _answers(number: int, judge: Path):
    proof = _read(number, "commitment.json")
    sources = judge.parent / "sources" / "github_publication"
    if number == 1:
        folder = judge / "github_publication" / "sibilla_originals_after_v18"
        nonce = (folder / "edition_nonce.bin").read_bytes()
        if len(nonce) != 32:
            raise ValueError("首批承诺随机数长度错误")
        doc = _checked(folder / "holder_key.json", proof["salted_key_sha256"], nonce)
        if doc["manifest_sha256"] != proof["manifest_sha256"] or doc["manifest_sha256"] != _BOOKS[1][1]["manifest.json"]:
            raise ValueError("首批裁判与清单不符")
        return {cid: row["Q1"]["expected"] for cid, row in doc["cases"].items()}
    if number in (10, 12):
        doc = _checked(sources / f"field{number}_europe/judge/key.json", proof["sha256"])
        if number == 10:
            return {doc["case_id"]: doc["answer"]}
        if doc["answers"].keys() != _read(12, "papers.json").keys():
            raise ValueError("第 12 批原卷题号不符")
        return {"F12-EU-11": doc["answers"]["F12-EU-11"]}
    if number == 15:
        folder = sources / "field15_europe/judge"
        opening = _checked(folder / "field15_opening.json", proof["opening_sha256"])
        if opening["input_sha256"] != _BOOKS[15][1]["cases.jsonl"]:
            raise ValueError("第 15 批题本与承诺不符")
        doc = _checked(folder / "score.json", opening["score_sha256"])
        return {cid: row["answer"] for cid, row in doc["cases"].items()}
    doc = _checked(judge / f"field{number}/opening.json", proof["opening_sha256"])
    book = _read(number, "cases.json")
    if doc["version"] != f"field-v0.{number}.0" or doc["results"].keys() != {r["case_id"] for r in book}:
        raise ValueError("原卷版本或题号不符")
    return {r["case_id"]: doc["results"][r["case_id"]] for r in book if r["method"] == "vera_sibilla"}


def private_grades(judge: Path) -> dict[str, str]:
    """只在本地裁判端调用。传入项目根下 judge 目录，返回题号到选项文字。"""
    judge = Path(judge).resolve(strict=True)
    grades = {}
    for number in _BOOKS:
        rows = _cases(number)
        answers = _answers(number, judge)
        if answers.keys() != {r["case_id"] for r in rows} or answers.keys() & grades.keys():
            raise ValueError("题号与原卷不对应")
        for row in rows:
            if answers[row["case_id"]] not in row["options"].values():
                raise ValueError("外置答案不属于原选项")
        grades.update(answers)
    if len(grades) != 72:
        raise ValueError("旧卷答案总数不符")
    return grades
