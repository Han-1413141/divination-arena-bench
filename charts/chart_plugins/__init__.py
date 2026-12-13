"""可独立使用的赛前资料排盘及规范化入口。"""

import json
from functools import lru_cache
from importlib import import_module
from pathlib import Path

_JUDGE_FIELDS = frozenset(
    {
        "answer",
        "answers",
        "gold",
        "ground_truth",
        "actual_outcome",
        "champion_answer",
        "winner_answer",
        "reference_answer",
        "verdict",
        "答案",
        "标准答案",
        "赛后揭晓",
        "冠军原答",
    }
)


def _check_observations(value):
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).casefold() in _JUDGE_FIELDS:
                raise ValueError("排盘输入包含赛后结果或裁判专用字段")
            _check_observations(child)
    elif isinstance(value, list):
        for child in value:
            _check_observations(child)


@lru_cache(maxsize=1)
def registry():
    path = Path(__file__).with_name("public_registry.json")
    return json.loads(path.read_bytes())


def build(method, inputs):
    entry = next((row for row in registry()["methods"] if row["id"] == method), None)
    if entry is None:
        raise ValueError("公开版没有登记此方法")
    if not isinstance(inputs, dict):
        raise ValueError("输入须为单个 JSON 对象")
    _check_observations(inputs)
    module = import_module("." + entry["module"], __name__)
    try:
        chart = module.build(method, inputs)
    except (KeyError, IndexError, TypeError) as error:
        raise ValueError("原始字段、观测次序或类型与所选方法不符") from error
    return {"method": method, "level": entry["level"], "chart": chart}
