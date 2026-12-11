"""离线资料、原件标识和程序边界验证。"""
import hashlib
import importlib
import json
from pathlib import Path

if not __package__:
    import sys
    package_path=Path(__file__).resolve().parent
    sys.path.insert(0,str(package_path.parent))
    __package__=package_path.name
from . import METHODS, build, describe, MODULES

HERE=Path(__file__).resolve().parent

def verify(*, compare_frozen=True):
    if not __debug__:
        raise RuntimeError("请取消 -O 后再验证")
    def read(name):
        return json.loads((HERE/name).read_text(encoding="utf-8"))
    manifest=read("integration.json")
    examples=read("examples.json")
    assert set(METHODS)==set(examples)==set(manifest["methods"])
    checks={}
    fixtures=set()
    for key in METHODS:
        family=MODULES[key]
        meta=describe(key)
        source_info=read(meta["source_records"])
        assert meta["entry_id"]==key
        assert len(meta["source_pages"]) and meta["source_pages"]==[source_info["sources"][item]["url"] for item in source_info["methods"][key]["sources"]]
        assert build(key,examples[key])["method"]==key
        try:
            build(key,{**examples[key],"actual_outcome":"事后字段"})
        except ValueError:
            pass
        else:
            raise AssertionError((key,"接收了事后字段"))
        assert not fixtures.intersection(meta["fixture_ids"])
        fixtures.update(meta["fixture_ids"])
        checks[key]=importlib.import_module("."+family+"_verify",__package__).verify()
        assert checks[key]["ok"]
    allowed=manifest["public_allowlist"]
    assert len(allowed)==len(set(allowed))
    assert set(manifest["runtime_files_without_test_evidence"]) <= set(allowed)
    assert all("evidence" not in f and "verify" not in f and "example" not in f for f in manifest["runtime_files_without_test_evidence"])
    # 在内存中提前载入模块，然后阻止 build 读取验证与来源文件，检查运行目录与证据区隔离。
    import builtins
    import io
    from unittest.mock import patch
    def allow_reader(real_open):
        def checked(file,*args,**kwargs):
            if isinstance(file,(str,Path)):
                path=Path(file).resolve()
                if path.parent==HERE and path.name not in manifest["runtime_files_without_test_evidence"]:
                    raise AssertionError(("运行时读取了题源或验证资料",path.name))
            return real_open(file,*args,**kwargs)
        return checked
    with patch("builtins.open",allow_reader(builtins.open)), patch("io.open",allow_reader(io.open)):
        for key in METHODS:
            build(key, examples[key])
        # 马匹档案与静态特征的运行库可能走不同资料路径。
        build("cn.horse",{"mode":"archive","record_id":"MV-B179-1928"})
    sums={name:hashlib.sha256((HERE/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest() for name in sorted(allowed) if name!="validation.json"}
    if compare_frozen and (HERE/"validation.json").is_file():
        assert read("validation.json")["file_sha256"]==sums,"发布文件与冻结回执不符"
    return {"ok":True,"status":"passed","methods":len(METHODS),"source_vectors":len(fixtures),
            "methods_rejecting_extra_outcome_field":len(METHODS),"runtime_examples_exclude_evidence":True,
            "new_scored_event_questions":0,"human_champion_accuracy":None,"model_requests":0,
            "checks":checks,"sha256_convention":"UTF-8 file bytes, CRLF normalized to LF","file_sha256":sums}

if __name__=="__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
