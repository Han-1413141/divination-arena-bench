"""在发行根目录运行 python -m horary_prashna_v17。"""
import argparse
import json
from pathlib import Path
from . import HERE, case_material, read, LAYERS, solve

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root",type=Path,default=HERE.parent,help="含三个西洋原卷的发行目录")
    sub=ap.add_subparsers(dest="mode",required=True)
    check=sub.add_parser("check");check.add_argument("--recompute",action="store_true")
    sub.add_parser("paper").add_argument("case")
    lookup=sub.add_parser("lookup");lookup.add_argument("case");lookup.add_argument("path",help='JSON 数组，例如 ["chart","panchanga"]')
    args=ap.parse_args(argv)
    if args.mode=="check":
        m=read(HERE/"manifest.json");seen=set();counts={k:0 for k in LAYERS}
        for r in m["pairs"]:
            c=r["event_id"]
            if c in seen:raise ValueError("重复案号")
            seen.add(c);packet,_=case_material(c,args.root)
            counts[r["layer"]]+=len(packet["form"]["questions"])
            if args.recompute and solve(read(args.root/r["source_path"]))!=packet:raise ValueError("重排与已存盘不符")
        if counts!=m["strata"] or sum(counts.values())!=m["scored_slots"] or len(seen)!=m["case_count"] or m["new_events"]!=0:
            raise ValueError("分组数或事实计分项不符")
        out={"checked":len(seen),"strata":counts,"new_events":0,"recomputed":args.recompute}
    else:
        packet,ref=case_material(args.case,args.root)
        out={**packet,"reference":ref}
        if args.mode=="lookup":
            path=json.loads(args.path)
            if type(path)!=list or not path or path[0] not in ("chart","form","reference"):raise ValueError("需要盘内字段数组")
            for key in path:
                if isinstance(out,list) and (type(key)!=int or not 0<=key<len(out)):raise ValueError("盘内数组索引不符")
                if isinstance(out,dict) and (type(key)!=str or key not in out):raise ValueError("无此公开字段")
                out=out[key]
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
