"""从标准输入或本地JSON读取一个命例，输出一个指定盘。"""
import argparse
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from birth_support import adapter

def read(file):
    return json.loads(sys.stdin.buffer.read() if file=="-" else Path(file).read_bytes())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("list")
    for name in ("chart","lookup"):
        p=sub.add_parser(name)
        p.add_argument("--case",required=True,help="仅一案的JSON路径，或 - 表示标准输入")
        p.add_argument("--method",required=True,choices=sorted(adapter.CATALOG))
        p.add_argument("--catalog",help="可选，本地已核版本的条文目录")
        if name=="chart":
            p.add_argument("--with-pillars",action="store_true",help="附同案例已允许使用的出生四柱辅助资料")
        if name=="lookup":
            p.add_argument("--field",action="append",required=True,help="按层给出键或从0起的列表下标")
    p=sub.add_parser("article")
    p.add_argument("--edition",required=True);p.add_argument("--number",type=int,required=True);p.add_argument("--catalog")
    args=parser.parse_args()
    if args.action=="list":return adapter.list_methods()
    catalog=read(args.catalog) if args.catalog else None
    if args.action=="article":return adapter.lookup_article(args.edition,args.number,catalog)
    case=read(args.case)
    result=adapter.chart(case,args.method,catalog)
    if getattr(args,"with_pillars",False):
        supported={"yizhangjing","chenggu","dading_birth","tieban_tianyuan","heluo_lishu","shaozi_chentuan"}
        if args.method not in supported:raise ValueError("附出生四柱仅适用于已声明的生辰方法")
        common_case=dict(case,observations=[r for r in case["observations"]
                         if args.method in r["allowed_methods"] and "birth_pillars" in r["allowed_methods"]])
        common=adapter.chart(common_case,"birth_pillars")
        if common["status"]=="ok":
            result["supplemental_birth_pillars"]={"input_sources":common["input_sources"],"chart":common["chart"]}
        else:
            result["supplemental_birth_pillars"]={"status":"missing_input","missing":common["missing"]}
    if args.action=="lookup" and result["status"]=="ok":
        item=result["chart"]
        for k in args.field:
            if isinstance(item,dict):
                if k not in item:raise ValueError("本术数盘内没有所给路径")
                item=item[k]
            elif isinstance(item,list) and k.isascii() and k.isdigit() and int(k)<len(item):
                item=item[int(k)]
            else:raise ValueError("盘中没有此项")
        return {k:result[k] for k in ("case_id","method","input_sources","status")} | {"field":args.field,"value":item}
    return result

if __name__=="__main__":
    try:
        obj=main()
    except (ValueError,KeyError,TypeError,OSError) as e:
        print(json.dumps({"status":"invalid_input","detail":str(e)},ensure_ascii=False),file=sys.stderr)
        raise SystemExit(2)
    print(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False))
