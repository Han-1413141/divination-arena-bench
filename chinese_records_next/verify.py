"""运行所有离线验证并计算发布文件摘要。"""
import hashlib
import importlib
import json
from pathlib import Path

if not __package__:
    import sys
    package_path = Path(__file__).resolve().parent
    sys.path.insert(0,str(package_path.parent))
    __package__ = package_path.name
from . import METHODS, build, describe

HERE = Path(__file__).resolve().parent

def _json(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def verify(*, compare_frozen=True):
    if not __debug__:
        raise RuntimeError("请取消 Python 的 -O 参数后再验证")
    manifest = _json("integration.json")
    examples = _json("examples.json")
    assert set(METHODS) == set(manifest["methods"]) == set(examples)
    checks = {
        family: importlib.import_module("." + family + "_verify",__package__).verify()
        for family in ("bamboo","dunhuang","bone_cal","weather")
    }
    sources = {}
    fixtures = set()
    for method in METHODS:
        spec = describe(method)
        assert spec["entry_id"] == method and spec["new_scored_event_questions"] == 0
        assert spec["human_champion_accuracy"] is None
        assert all(url.startswith("https://") or url.startswith("http://") for url in spec["source_pages"])
        assert (HERE / spec["tests"]).is_file()
        evidence = sources.setdefault(spec["source_records"],_json(spec["source_records"]))
        referenced = evidence["methods"][method]["sources"]
        assert [evidence["sources"][label]["url"] for label in referenced] == spec["source_pages"]
        assert not fixtures.intersection(spec["fixture_ids"])
        fixtures.update(spec["fixture_ids"])
        assert build(method, examples[method])["method"] == method
        try:
            build(method, {**examples[method], "actual_outcome":"不可接受"})
        except ValueError:
            pass
        else:
            raise AssertionError((method,"接受了事后字段"))
    assert all(check["ok"] for check in checks.values())
    public_files = manifest["public_allowlist"]
    assert len(public_files) == len(set(public_files))
    # Git 可按操作系统转换换行；白名单全是 UTF-8 文本，在 LF 规范下核验同一份公开内容。
    checksums = {name: hashlib.sha256((HERE / name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()
                 for name in sorted(public_files) if name != "validation.json"}
    receipt_path = HERE / "validation.json"
    if compare_frozen and receipt_path.is_file():
        saved = _json("validation.json")
        assert saved.get("file_sha256") == checksums, "文件与冻结回执不符"
    return {"ok":True,"status":"passed","methods":len(METHODS),"source_vectors":len(fixtures),
            "input_examples_checked":len(examples),"methods_rejecting_extra_outcome_field":len(METHODS),
            "formal_event_questions":0,"human_champion_accuracy":None,"model_requests":0,
            "checks":checks,"sha256_convention":"UTF-8 file bytes, CRLF normalized to LF","file_sha256":checksums}

if __name__ == "__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
