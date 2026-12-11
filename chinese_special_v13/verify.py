"""Independent offline checks of the distributed readers, charts and editorial records."""
import hashlib
import json
from pathlib import Path
from unittest.mock import patch
from . import METHODS,build,lookup

ROOT=Path(__file__).resolve().parent

def verify():
    if not __debug__:raise ValueError("验证需要启用断言的 Python")
    result={}
    manifest=json.loads((ROOT/"manifest.json").read_text(encoding="utf-8-sig"))
    for name,expected in manifest["sha256"].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("分发文件与版本摘要不符 "+name)
    assert set(METHODS)==set(manifest["methods"])
    def chart(method,inputs):return build(method,inputs)["chart"]
    def reject(action):
        try:action()
        except (ValueError,TypeError):return
        raise AssertionError("误收无效输入")
    examples={m:json.loads((ROOT/"examples"/(m+".json")).read_text(encoding="utf8")) for m in METHODS}
    covered={}
    # Each DP step places exactly one recorded wheel face. Three rounds have eighteen positions.
    previous={0:[]}
    for wheel in list(range(6))*3:
        current={}
        for subtotal,faces in previous.items():
            for face in (0,3*wheel+1,3*wheel+2,3*wheel+3):current.setdefault(subtotal+face,faces+[face])
        previous=current
    for total,vector in previous.items():
        chart_data=chart("zhanchamulun",{"phase":3,"throws":[vector[:6],vector[6:12],vector[12:]]})
        assert chart_data["total"]==total and chart_data["traditional_text"]==lookup("zhanchamulun",total)["traditional_text"]
        covered[total]=chart_data["traditional_text"]
    assert sorted(covered)==list(range(190)) and covered[0] is None
    assert covered[1]=="求上乘得不退" and covered[189]=="捨身已住上乘" and len(set(covered.values()))==190
    assert covered[127]=="所依聚眾不安" and covered[128]=="閑靜處無諸難"
    assert covered[129]=="觀怪異無損害" and covered[130]=="觀怪異有損害"
    reject(lambda:lookup("zhanchamulun",True))
    for bad in (True,None,4):
        reject(lambda b=bad:chart("zhanchamulun",{"phase":3,"throws":[[b,0,0,0,0,0]]*3}))
    reject(lambda:chart("zhanchamulun",{"phase":3,"throws":[[0]*6]}))
    first=dict.fromkeys("杀生 偷盗 邪淫 妄语 两舌 恶口 绮语 贪欲 嗔恚 邪见".split(),"空")
    first.update(杀生="善",妄语="恶")
    assert chart("zhanchamulun",{"phase":1,"wheels":first})["face_counts"]=={"善":1,"恶":1,"空":8}
    item={"focus":"妄语","first_face":"恶","mark":"细浅刻"}
    assert chart("zhanchamulun",{"phase":2,"casts":[item]})["casts"][0]["same_sign_as_first"]
    reject(lambda:chart("zhanchamulun",{"phase":2,"casts":[dict(item,wheel="身")]}))
    record={"phase":2,"mode":"repentance_record","throws":[dict.fromkeys("身口意","长粗画") for _ in range(3)]}
    assert chart("zhanchamulun",record)["all_nine_drawn"]
    record["throws"][2]["意"]="细浅刻"
    assert not chart("zhanchamulun",record)["all_nine_drawn"]
    result["zhanchamulun"]={"wheel_groups":3,"reachable_totals_including_blank":len(covered),"numbered_texts":189}
    for tone,element in zip("宫商角徵羽","土金木火水"):
        c=chart("wuyin_xingli",{"tone":tone})
        assert c["element"]==element and set(c["relations"].values())==set("金木水火土")
        assert (c["eight_generals"] is not None)==(tone=="角")
    assert chart("wuyin_xingli",{"surname":"刘"})["documented_candidates"]==["角","宫"]
    assert chart("wuyin_xingli",{"surname":"徐"})["tone"] is None
    assert chart("wuyin_xingli",{"surname":"竇","tone":"徴"})["element"]=="火"
    reject(lambda:chart("wuyin_xingli",{"surname":"徐","tone":"角"}))
    reject(lambda:chart("wuyin_xingli",{"surname":"未收录"}))
    c=chart("wuyin_xingli",{"surname":"赵"});assert c["element"]=="木"
    branches="子丑寅卯辰巳午未申酉戌亥"
    assert [row["bearing"] for row in c["eight_generals"]]==list("丙壬庚甲坤艮巽乾")
    assert [(branches.index(r["first"]["bearing"])-branches.index(r["opposite"]["bearing"]))%12 for r in c["six_oppositions"]]==[6]*6
    assert len({item["name"] for row in c["six_oppositions"] for item in row.values()})==12
    from .surname import SURNAMES
    result["wuyin_xingli"]={"catalogued_surnames":len(SURNAMES),"tones":5,"complete_eight_generals_six_pairs_tables":1}
    example=examples["jinkoujue"]
    out=chart("jinkoujue",example)
    assert [r.get("name",r["value"]) for r in out["four_positions"]]==["丙","玄武","神后","申"]
    assert out["xunkong"]==["戌","亥"] and out["used_position"]=="贵神"
    with_month={k:v for k,v in example.items() if k!="month_general"}
    assert chart("jinkoujue",dict(with_month,edition_month=2))["four_positions"]==out["four_positions"]
    assert chart("jinkoujue",dict(example,day_night="night"))["four_positions"]!=out["four_positions"]
    reject(lambda:chart("jinkoujue",dict(example,edition_month=2)))
    reject(lambda:chart("jinkoujue",dict(example,day_gz="甲丑")))
    for method,inputs in examples.items():reject(lambda m=method,v=inputs:chart(m,dict(v,actual_outcome="拒收")))
    # Check participant operation has no editor-file or answer reads and does not need a connection.
    allowed={(ROOT/"data"/"wheel_glossary.json").resolve()}
    seen=[]
    open_path=Path.open
    def restrict(p,*args,**kwargs):
        seen.append(p.resolve())
        if p.resolve() not in allowed:raise AssertionError("受试排盘读取了不必要的文件")
        return open_path(p,*args,**kwargs)
    with patch.object(Path,"open",restrict),patch("socket.socket",side_effect=AssertionError("不允许联网")),patch("socket.getaddrinfo",side_effect=AssertionError("不允许域名查询")):
        for method,inputs in examples.items():chart(method,inputs)
    assert set(seen)==allowed
    from .collate import compare
    comparison=compare()
    assert comparison["record_count"]==54 and comparison["all_four_agree"]==40 and comparison["one_or_more_differ"]==14
    assert comparison["records"][2]["different_positions"]==[{"layer":"将神","computed":"太冲","attested":"小吉"}]
    result["jinkoujue"]={"source_records":54,"four_positions_agree":40,"one_or_more_positions_differ":14}
    return {"ok":True,"status":"passed","method_checks":result,"participant_data_reads":["data/wheel_glossary.json"],
            "new_scored_event_questions":0,"model_requests":0}
