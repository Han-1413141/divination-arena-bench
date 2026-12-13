"""相马、太素脉法、身体征兆占的历史资料与事前观测。"""
from importlib import import_module
from pathlib import Path
import json

MODULES = {"cn.horse":"horse","cn.taisu":"taisu","cn.bodyomens":"bodyomens"}
METHODS = tuple(sorted(MODULES))

def describe(method):
    if type(method) is not str or method not in MODULES:
        raise ValueError("未知术数")
    return json.loads(Path(__file__).with_name("integration.json").read_text(encoding="utf-8"))["methods"][method]

def build(method,inputs):
    if type(method) is not str or method not in MODULES or type(inputs) is not dict:
        raise ValueError("须给术数 ID 与该项的观察或档案索引")
    module = import_module("." + MODULES[method],__package__)
    return {"method":method,**module.build(method,inputs)}
