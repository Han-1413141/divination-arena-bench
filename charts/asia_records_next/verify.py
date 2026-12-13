"""只检查预处理方法。不发模型，不写分数。"""
from pathlib import Path
from itertools import product
from hashlib import sha256
import json
from asia_records import ROOT, METHODS, SPECS, HANDLERS, TAESE, GANZHI, build, describe


def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))


def invalid(method, inputs):
    try:build(method,inputs)
    except ValueError:return
    raise AssertionError((method,inputs))


def main():
    fixtures=load("fixtures.json")
    tiers={}
    for f in fixtures:
        result=build(f["method"],f["inputs"])["chart"]
        for key,value in f["expected"].items():
            assert result[key]==value, (f["id"],key,result[key],value)
        tiers[f["tier"]]=tiers.get(f["tier"],0)+1
        assert set(f["sources"]).issubset(r["id"] for r in SPECS[f["method"]]["sources"])
    assert set(METHODS)==set(HANDLERS)=={f["method"] for f in fixtures}
    for method in METHODS:
        assert describe(method)["gap"]
        invalid(method,{"edition":"unregistered"})
    # 独立对照仁川资料及当前版。丙子日数在两版不一致。
    assert len(TAESE)==60 and TAESE["甲子"]==(20,18,18) and TAESE["乙丑"]==(21,16,19) and TAESE["丙子"]==(18,16,16)
    # 2026年纸本年龄表、月表与十二个朔日的下卦编号分别对照。
    middle=[3,6,5,2,5,4,1,6,3,1,5,3]
    lower=[3,3,3,1,1,3,3,3,1,1,2,1]
    for i in range(12):
        d=build("kr.tojeong",dict(target_lunar_year=2026,birth_lunar_year=2002,birth_lunar_month=i+1,birth_lunar_day=1))["chart"]
        assert d["upper_middle_lower"]==[1,middle[i],lower[i]]
    # 潘继炳所载四种投面的名称、动静、阴阳。
    vi=next(f for f in fixtures if f["method"]=="vn.yi")
    c=build("vn.yi",vi["inputs"])["chart"]
    assert [line["vietnamese"] for line in c["lines"][:4]]==["giao","sách","đơn","trùng"]
    assert c["original"]["bottom_to_top"]=="001101" and c["changed"]["bottom_to_top"]=="101001"
    all_ranks=set()
    for tosses in product((["ngửa","sấp","sấp"],["ngửa","ngửa","sấp"]),repeat=6):
        q=build("vn.yi",{"casts_first_is_bottom":list(tosses)})["chart"]
        assert q["original"]==q["changed"]
        all_ranks.add(q["original"]["king_wen"])
    assert all_ranks==set(range(1,65))
    assert build("vn.yi",{"casts_first_is_bottom":[["ngửa"]*3]*6})["chart"]["changed"]["king_wen"]==2
    invalid("vn.yi",{"casts_first_is_bottom":[["heads"]*3]*6})
    invalid("lisu.lots",{"three_divisions":[[9]*3,[9]*3,[9]*3]})
    invalid("ti.knot",{"long_cord":"A","throws":[{"four_knots":[["A1","A2"]]*4,"left_hand":["B1","C1"],"right_hand":["D1","E1"]}]})
    invalid("sui.shuishu",{"chinese_lunar_month":9,"leap":True})
    invalid("id.batak",{"month":14,"day":1})
    invalid("id.batak",{"month":13,"day":2,"inscribed_cells":[{"month":13,"day":2,"marks":[]}]})
    assert build("id.batak",{"month":4,"day":15})["chart"]["observed_marks"] is None
    assert build("id.batak",{"month":4,"day":15})["chart"]["conventional_full_moon_day"]
    invalid("vn.lots",{"stick_number":2,"paper_number":1})
    assert build("vn.lots",{"stick_number":2})["chart"]["checked_printed_fields"] is None
    assert build("vn.kieu",{"printed_witness":"demo","opened_page":3,"page_verse_lines":["a","b","c"],"requested_line":2,"requested_count":2})["chart"]["passage"]==["b","c"]
    invalid("vn.kieu",{"reported_line_number":1505})
    assert [build("sui.shuishu",{"chinese_lunar_month":i})["chart"]["shui_month"] for i in range(1,13)]==[5,6,7,8,9,10,11,12,1,2,3,4]
    app=load("integration.json")
    assert set(METHODS)=={m["entry_id"] for m in app["adapters"]}
    for name in app["public_allowlist"]:
        if name!="validation.json":assert (ROOT/name).is_file(),name
    report={"success":True,"methods":len(METHODS),"fixtures":len(fixtures),"fixture_types":tiers,
            "verified_same_version_combinations":{"vietnamese_coin_hexagrams":64,"kasi_2026_month_starts":12},
            "formal_event_questions":0,"human_champions":0,"paid_requests":0,
            "artifact_sha256":{name:sha256((ROOT/name).read_bytes()).hexdigest() for name in app["public_allowlist"] if name!="validation.json"}}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return report


if __name__=="__main__":
    (ROOT/"validation.json").write_text(json.dumps(main(),ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
