"""中国术数中的历史规则和档案索引。只处理题面已有的观测与历日。"""
from importlib import import_module
import json
from pathlib import Path

_FAMILIES = {
    "bamboo": ("cn.shuzi","cn.xingde"),
    "dunhuang": ("cn.nici","cn.lai","cn.wuyin"),
    "bone_cal": ("cn.bahui","cn.congchen","cn.chickenbone","cn.scapula"),
    "weather_animals": ("cn.fengjiao","cn.birdcall","cn.phenology"),
}
_MODULES = {method: family for family, methods in _FAMILIES.items() for method in methods}
METHODS = tuple(sorted(_MODULES))

def describe(method):
    if type(method) is not str or method not in _MODULES:
        raise ValueError("未知术数目录 ID")
    manifest = Path(__file__).with_name("integration.json")
    return json.loads(manifest.read_text(encoding="utf-8"))["methods"][method]

def build(method, inputs):
    """以单个稳定目录 ID 返回可查询的盘面，拒绝未定义输入。"""
    if type(method) is not str or method not in _MODULES:
        raise ValueError("未知术数目录 ID")
    if type(inputs) is not dict:
        raise ValueError("术数输入必须为 JSON 对象")
    module = import_module("." + _MODULES[method], __package__)
    chart = module.build(method,inputs)
    return {"method":method, **chart}
