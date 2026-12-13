import hashlib
import hmac
import json
import re
from collections import Counter
from pathlib import Path


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("JSON 对象存在重复键")
        result[key] = value
    return result


def decode(data):
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_object)


def score(root, form, answers_path, submissions_path):
    commitment = decode((root / "commitment.json").read_bytes())
    if commitment["algorithm"] != "SHA-256(salt bytes || sorted compact UTF-8 answer JSON)":
        raise ValueError("答案承诺算法不匹配")

    forms = {}
    for name, filename, digest_field in (
        ("original", "exam.json", "exam_sha256"),
        ("swapped", "exam_swapped.json", "exam_swapped_sha256"),
    ):
        data = (root / filename).read_bytes()
        if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), commitment[digest_field]):
            raise ValueError(f"{filename} 与题卷承诺不匹配")
        rows = decode(data)
        forms[name] = {row["id"]: row["options"] for row in rows}
        if len(forms[name]) != len(rows):
            raise ValueError(f"{filename} 有重复题号")

    holder = decode(Path(answers_path).read_bytes())
    if not isinstance(holder, dict) or set(holder) != {"salt", "outcomes"}:
        raise ValueError("外置答案文件须有 salt 和 outcomes")
    salt = holder["salt"]
    outcomes = holder["outcomes"]
    if not isinstance(salt, str) or not re.fullmatch("[0-9a-fA-F]{64}", salt):
        raise ValueError("盐须为 64 个十六进制字符")
    if not isinstance(outcomes, dict):
        raise ValueError("outcomes 须为题号到选项文字的对象")
    answer_bytes = json.dumps(
        outcomes, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    digest = hashlib.sha256(bytes.fromhex(salt) + answer_bytes).hexdigest()
    if not hmac.compare_digest(digest, commitment["digest"]):
        raise ValueError("外置答案与加盐承诺不匹配")
    for options_by_id in forms.values():
        if outcomes.keys() != options_by_id.keys():
            raise ValueError("外置答案的题号集合与冻结题卷不匹配")
        if any(outcomes[case_id] not in options.values() for case_id, options in options_by_id.items()):
            raise ValueError("外置答案含有不属于对应题目的选项文字")

    submissions = decode(Path(submissions_path).read_bytes())
    options_by_id = forms[form]
    if not isinstance(submissions, dict) or submissions.keys() - options_by_id.keys():
        raise ValueError("答卷须为题号到选项的对象，且不得含未知题号")

    results = {}
    for case_id, options in options_by_id.items():
        if case_id not in submissions:
            results[case_id] = "missing"
            continue
        submitted = submissions[case_id]
        if not isinstance(submitted, str):
            results[case_id] = "invalid"
            continue
        content = options.get(submitted, submitted)
        if content not in options.values():
            results[case_id] = "invalid"
        else:
            results[case_id] = "correct" if content == outcomes[case_id] else "incorrect"
    counts = Counter(results.values())
    return {
        "form": form,
        "counts": {status: counts[status] for status in ("correct", "incorrect", "missing", "invalid")},
        "results": results,
    }
