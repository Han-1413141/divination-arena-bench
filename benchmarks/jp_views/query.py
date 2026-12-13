"""从冻结文件生成单案题面或查盘。运行时仅使用本目录和 Python 标准库。"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def load_case(method, event):
    manifest = json.loads((HERE / "manifest.json").read_bytes())
    events = {r["event_id"]:r for r in manifest["pairs"]}
    if method not in manifest["method_views"] or event not in events:
        raise ValueError("方法或事件不在清单")
    ref = events[event]["derived"][method]
    file = (HERE / ref["path"]).resolve()
    if file.parent != HERE / method or file.name != event+".json":
        raise ValueError("清单路径不符")
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != ref["sha256"]:
        raise ValueError("题包哈希不符")
    unit = json.loads(raw)
    if (unit["method"],unit["case_id"]) != (method,event):
        raise ValueError("题包标识不符")
    return unit


def get_paper(unit, order):
    output = deepcopy({k:unit[k] for k in ("case_id","method","form","calendar","casting","chart")})
    # 物件与照片位置的对照按物件名称固定排序，以免这张表再重复一遍选项排列。
    output["form"]["original_scene_positions"].sort(key=lambda row:row["content"])
    if order == "rotate1":
        options = output["form"]["questions"][0]["options"]
        output["form"]["questions"][0]["options"] = options[1:]+options[:1]
    elif order != "source":
        raise ValueError("选项顺序不识别")
    return output


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("method")
    p.add_argument("event")
    p.add_argument("--order", choices=["source","rotate1"],default="source")
    p.add_argument("--section", default="paper", help="paper、form、casting、calendar、chart 或 chart 内某个字段")
    p.add_argument("--value",help="字典分区的一个键，例如 cells 的宫号")
    opt=p.parse_args()
    form=get_paper(load_case(opt.method,opt.event),opt.order)
    if opt.section == "paper":
        result=form
    elif opt.section in ("form","casting","calendar","chart"):
        result=form[opt.section]
    elif opt.section in form["chart"]:
        result=form["chart"][opt.section]
    else:
        p.error("未找到该分区")
    if opt.value is not None:
        if not isinstance(result,dict) or opt.value not in result:
            p.error("不存在该分区键")
        result=result[opt.value]
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
