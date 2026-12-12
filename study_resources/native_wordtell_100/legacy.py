"""现代测字旧卷入口。公开读卷与本地裁判分开调用。"""
from __future__ import annotations

import hashlib
import hmac
import json
from pathlib import Path
import re


_PUBLIC = Path(__file__).resolve().parents[2]
# 固定原卷目录、测字题数与 commitment.json 的 SHA-256。
_ROUNDS = {
    9: ("wordtell", 5, "d11fb1d7fa93ba8e24f95a4c3c2aaab112dbe7461e145ad600524015d7e0fd4a"),
    10: ("rare", 12, "722938d2723b8516d5ed1dfde784eeb7c435dfcc34a750565b94e85fab1c7a2a"),
    11: ("rare", 8, "b6f5aa9f8067b95a67eb4751ecbc2526d6ac900642b5ddfd0bdeea1a440d3f00"),
}


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 对象存在重复键")
        result[key] = value
    return result


def _read(path: Path, expected: str | None = None):
    data = path.read_bytes()
    if expected is not None and not hmac.compare_digest(hashlib.sha256(data).hexdigest(), expected):
        raise ValueError(f"{path.name} 的 SHA-256 与冻结记录不符")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)


def _book(number: int):
    section, count, digest = _ROUNDS[number]
    folder = _PUBLIC / f"field_round{number}" / section
    proof = _read(folder / "commitment.json", digest)
    if proof["algorithm"] != "SHA-256(salt bytes || sorted compact UTF-8 answer JSON)":
        raise ValueError("答案承诺算法不匹配")

    forms = []
    for stem in ("exam", "exam_swapped"):
        rows = _read(folder / f"{stem}.json", proof[f"{stem}_sha256"])
        index = {row["id"]: row for row in rows}
        if len(index) != len(rows):
            raise ValueError(f"第 {number} 批 {stem} 存在重复题号")
        forms.append(index)
    original, swapped = forms
    if original.keys() != swapped.keys():
        raise ValueError("原卷和换序卷题号不同")
    words = [key for key, row in original.items() if row["method"] == "测字"]
    if set(words) != {f"F{number:02}-WD-{i:03}" for i in range(1, count + 1)}:
        raise ValueError(f"第 {number} 批测字题号不符")
    return words, forms, proof["digest"]


def legacy() -> list[dict]:
    """按第九至十一批的原题顺序返回公开题面，不读取来源索引与裁判目录。"""
    cases = []
    for number in _ROUNDS:
        words, forms, _ = _book(number)
        original = forms[0]
        for case_id in words:
            row = original[case_id]
            cases.append({
                "case_id": case_id,
                "method": "wordtell",
                "question": row["question"],
                "chart": row["plate"],
                "reference": "原字为论坛电子输入，未提供手写字迹。",
                "options": row["options"],
            })
    return cases


def private_grades(judge: Path) -> dict[str, str]:
    """裁判传入项目根下的 judge 目录，核验三份完整原册后返回测字题的选项文字。"""
    sources = Path(judge).resolve(strict=True).parent / "sources" / "github_publication"
    grades = {}
    for number in _ROUNDS:
        words, forms, expected = _book(number)
        key = _read(sources / f"field{number:02}_rare" / "judge" / "key.json")
        if not isinstance(key, dict) or set(key) != {"salt", "outcomes"}:
            raise ValueError("外置答案文件须含 salt 和 outcomes")
        salt, outcomes = key["salt"], key["outcomes"]
        if not isinstance(salt, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", salt):
            raise ValueError("盐须为 64 个十六进制字符")
        if not isinstance(outcomes, dict):
            raise ValueError("outcomes 须为题号到选项文字的对象")
        encoded = json.dumps(
            outcomes, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        digest = hashlib.sha256(bytes.fromhex(salt) + encoded).hexdigest()
        if not hmac.compare_digest(digest, expected):
            raise ValueError(f"第 {number} 批外置答案与加盐承诺不符")
        for form in forms:
            if outcomes.keys() != form.keys():
                raise ValueError("外置答案与题卷题号不匹配")
            for case_id, answer in outcomes.items():
                if answer not in form[case_id]["options"].values():
                    raise ValueError("答案不属于对应题目的选项文字")
        grades.update({case_id: outcomes[case_id] for case_id in words})
    return grades
