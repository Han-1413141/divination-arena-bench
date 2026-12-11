"""用冻结资料核对四法各九盘、题面、图像位置及选项换序，仅需标准库。"""
from hashlib import sha256
import json
from pathlib import Path
from query import HERE, get_paper, load_case

TRIGRAMS=dict(zip(("111","110","101","100","011","010","001","000"),"乾兑离震巽坎艮坤"))


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(row):
    return sha256(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(",",":")).encode()).hexdigest()


def verify(root=HERE):
    data=json.loads((root/"manifest.json").read_bytes())
    events=data["pairs"]
    keyset={"yizhan","xiaochengtu","yilin","meihua_single"}
    require(len(events)==len({e["event_id"] for e in events})==data["unique_events"]==9,"事件数有误")
    require(data["method_views"]=={k:9 for k in keyset},"分法计数有误")
    permitted={"query.py","verify.py","manifest.json","README.md","RIGHTS.md","__pycache__",*keyset}
    require(not ({f.name for f in root.iterdir()}-permitted),"发现不在公开清单中的文件")
    checks=0
    for event in events:
        cid=event["event_id"]
        require(set(event["derived"])==keyset, "方法有缺")
        units={m:load_case(m,cid) for m in sorted(keyset)}
        ref=units["yizhan"]
        for unit in units.values():
            m=unit["method"]
            require(all(unit[k]==ref[k] for k in ("form","casting","calendar")),"四盘题面或起卦不一致")
            require(digest(unit["chart"])==event["derived"][m]["chart_sha256"],"盘摘要不符")
            rotated=get_paper(unit,"rotate1")["form"]
            original=get_paper(unit,"source")["form"]
            opts=original["questions"][0]["options"]
            opts2=rotated["questions"][0]["options"]
            require(len(set(opts))==len(opts) and opts2==opts[1:]+opts[:1],"换序错误")
            require(sorted(r["content"] for r in original["original_scene_positions"])==sorted(opts) and
                    rotated["original_scene_positions"]==original["original_scene_positions"], "换序改变了图中物件")
            require(event["qids"]==[original["questions"][0]["id"]]==[cid],"问题编号有误")
            checks+=1
        cast=ref["casting"]
        vals=cast["six_values"]
        require(len(vals)==6 and set(vals)<={6,7,8,9},"六爻值有误")
        b="".join("1" if n in (7,9) else "0" for n in vals)
        t="".join("1" if n in (6,7) else "0" for n in vals)
        moves=[i for i,(x,y) in enumerate(zip(b,t),1) if x!=y]
        require(len(moves)==1 and moves==cast["moving_positions"],"变爻有误")
        require((b,t)==(cast["base"]["bits_bottom_to_top"],cast["changed"]["bits_bottom_to_top"]),"本变卦逆算不合")
        yi=ref["chart"]
        require([yi[k]["bits_bottom_up"] for k in ("base","changed")]==[b,t] and yi["moving_positions"]==moves,"周易盘不合")
        small=units["xiaochengtu"]["chart"]
        positions={1:b[:3],9:b[3:],3:t[3:],7:t[:3],2:b[1:4],4:b[2:5],6:t[1:4],8:t[2:5]}
        require(small["center"] is None and set(small["cells"])=={str(k) for k in positions},"小成图宫数有误")
        require(all(small["cells"][str(k)]["sky"]==TRIGRAMS[tri] for k,tri in positions.items()),"八宫天盘不合")
        forest=units["yilin"]["chart"]
        i,j=[cast[key]["king_wen_number"] for key in ("base","changed")]
        row=1 if i==j else j+1 if j<i else j
        require(forest["hexagram_pair_numbers"]==[i,j] and forest["chapter_row"]==row and forest["reference_passage"] and
                forest["six_values_bottom_up"]==vals,"易林篇栏不合")
        plum=units["meihua_single"]["chart"]
        side="upper" if moves[0]<=3 else "lower"
        n=t if b in ("000000","111111") else b
        require(plum["moving_position"]==moves[0] and plum["roles"]["body"]["half"]==side and
                plum["roles"]["body"]["trigram"]==TRIGRAMS[b[3:] if side=="upper" else b[:3]] and
                plum["mutual"]["bits_bottom_up"]==n[1:4]+n[2:5],"梅花体用或互卦不合")
    for m in keyset:
        require({p.name for p in (root/m).iterdir()}=={e["event_id"]+".json" for e in events},"方法目录有额外或缺少文件")
    return dict(unique_events=len(events), method_views=checks, identical_questions=9, option_rotation_checks=checks,
        manifest_sha256=sha256((root/"manifest.json").read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
