"""组织者按稳定程序 ID 和已登记的实现，对一份事前输入离线排盘。"""
from __future__ import annotations

import argparse
from importlib import import_module
from importlib.util import find_spec
import json
from pathlib import Path
import sys

import bench

ROOT = Path(__file__).resolve().parent
CATALOG = ROOT / "method_support" / "catalog.json"


def routes(method=None):
    """按实际出盘实现列目录。只读取已公开的程序，不从门类名称推断可用性。"""
    published = bench.read(CATALOG)["published_interfaces"]
    if method is not None:
        if method not in published:
            raise ValueError(f"未登记稳定程序 ID {method!r}。可运行 chart.py list 查看。")
        published = {method: published[method]}
    result = {}
    for code, first in published.items():
        providers = {}
        for details in (first, *first.get("additional_routes", [])):
            provider = details["entry_point"]
            if provider in providers:
                raise ValueError(f"目录重复登记 {code} 的实现 {provider}")
            providers[provider] = {key: value for key, value in details.items() if key != "additional_routes"}
        result[code] = providers
    return result


def _selected(method, provider):
    available = routes(method)[method]
    choices = "、".join(available)
    if provider is None:
        if len(available) != 1:
            raise ValueError(f"{method} 有多个实现，请指定 --provider。可选 {choices}")
        provider = next(iter(available))
    if provider not in available:
        raise ValueError(f"{method} 未登记实现 {provider!r}。可选 {choices}")
    return provider, available[provider]


def _builder(module_name, function_name):
    """模块与函数只能来自发行清单，在本次发行的源文件中解析。"""
    if not isinstance(module_name, str) or not all(part.isidentifier() for part in module_name.split(".")):
        raise ValueError("登记的 builder_module 不是 Python 模块名")
    if not isinstance(function_name, str) or not function_name.isidentifier() or function_name.startswith("_"):
        raise ValueError("登记的 builder_function 不是公开函数名")
    path = ROOT.joinpath(*module_name.split("."))
    candidates = {p.resolve() for p in (path.with_suffix(".py"), path / "__init__.py")
                  if p.is_file() and p.resolve().is_relative_to(ROOT)}
    if not candidates:
        raise ValueError(f"发行目录缺少登记模块 {module_name}")
    spec = find_spec(module_name)
    if spec is None or not spec.origin or Path(spec.origin).resolve() not in candidates:
        raise ValueError(f"登记模块未解析到本发行仓库 {module_name}")
    function = getattr(import_module(module_name), function_name, None)
    if not callable(function):
        raise ValueError(f"登记模块 {module_name} 不提供可调用的 {function_name}")
    return function


def _cards(method, data):
    from reference_cards import card_entry, explain_unit, resolve_method

    if "method" in data and resolve_method(data["method"]) != resolve_method(method):
        raise ValueError("单案 JSON 的牌系与选定程序 ID 不一致")
    if "chart" in data:
        if not isinstance(data["chart"], dict):
            raise ValueError("单案牌阵的 chart 必须是对象")
        return explain_unit({**data, "method": method})
    if ("name" not in data or set(data) - {"name", "method", "orientation", "deck"}
            or not isinstance(data["name"], str) or not data["name"].strip()):
        raise ValueError("牌义参考须给原牌名 name，或给含 chart 的已成单案牌阵")
    return card_entry(method, data["name"], data.get("orientation"), data.get("deck"))


def build(method, data, provider=None):
    """运行单一实现，result 原样保存其盘面、缺项、版本及其他原生字段。"""
    chosen, details = _selected(method, provider)
    return _invoke(method, data, chosen, details)


def _invoke(method, data, chosen, details):
    if not isinstance(data, dict):
        raise ValueError("排盘输入须为一个单案 JSON 对象")
    bench.public_only(data)
    if "builder_module" in details or "builder_function" in details:
        function = _builder(details.get("builder_module", chosen), details.get("builder_function", "build"))
        result = function(method, data)
    elif chosen == "birth_support":
        from birth_support.adapter import chart
        result = chart(data, method)
    elif chosen == "reference_cards":
        result = _cards(method, data)
    elif chosen == "method_support.astragal":
        from method_support.astragal import chart
        result = chart(data)
    else:
        result = _builder(chosen, "build")(method, data)
    return {"method": method, "provider": chosen, "result": result}


def query(packet, fields):
    """从同案已生成的 result 逐层取值。字典键按原文，列表下标从零开始。"""
    if isinstance(fields, (str, bytes)) or not fields:
        raise ValueError("请以逐层字段名或列表下标指定查询路径")
    current = packet["result"]
    path = []
    for component in fields:
        if not isinstance(component, (int, str)) or isinstance(component, bool):
            raise ValueError("路径只接受字段名或非负下标")
        key = str(component)
        path.append(key)
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif (isinstance(current, list) and key.isascii() and key.isdecimal()
              and int(key) < len(current)):
            current = current[int(key)]
        else:
            raise ValueError("本盘未提供路径 " + " / ".join(path))
    return {"method": packet["method"], "provider": packet["provider"], "field": path, "value": current}


def _read_input(source):
    if source != "-":
        return bench.read(source)
    return json.loads(sys.stdin.buffer.read().decode("utf-8-sig"), object_pairs_hook=bench.unique_object,
                      parse_constant=lambda value: bench.reject("JSON 含非有限数值"))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    listing = commands.add_parser("list", help="列出每个稳定程序 ID 的所有实现和输入要求")
    listing.add_argument("method", nargs="?")
    for name in ("build", "query"):
        command = commands.add_parser(name)
        ids = command.add_mutually_exclusive_group(required=True)
        ids.add_argument("id", nargs="?", help="稳定程序 ID")
        ids.add_argument("--method", help="稳定程序 ID")
        command.add_argument("--provider", help="目录中登记的 entry_point")
        command.add_argument("--input", default="-", help="单案 UTF-8 JSON 文件，默认从标准输入读取")
        if name == "query":
            command.add_argument("--field", action="append", required=True, help="逐层指定字段或从0起的列表下标")
    args = parser.parse_args(argv)
    if args.action == "list":
        return routes(args.method)
    method = args.method or args.id
    chosen, details = _selected(method, args.provider)
    packet = _invoke(method, _read_input(args.input), chosen, details)
    return query(packet, args.field) if args.action == "query" else packet


if __name__ == "__main__":
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, TypeError, KeyError, OSError, ImportError) as exc:
        print(json.dumps({"status": "error", "detail": str(exc)}, ensure_ascii=False), file=sys.stderr)
        raise SystemExit(2)

