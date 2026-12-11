"""校对原载示例，并检查地区、器官、方向、缺失和模棱两可的边界。"""
from collections import Counter
import hashlib
import json
from regional_records import ROOT, METHODS, build, describe


def load(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))


def invalid(method,obj):
    try:build(method,obj)
    except ValueError:return
    raise AssertionError((method,obj))


def require_checks():
    fixtures=load("fixtures.json")
    assert set(METHODS)=={"yi.bone","sea.bird","sea.bone"}
    for row in fixtures:
        chart=build(row["method"],row["inputs"])["chart"]
        assert row["source"] in [r["id"] for r in describe(row["method"])["editions"][row["edition"]]["sources"]]
        for field,expected in row["expected"].items():assert chart[field]==expected,(row["id"],field)
    invalid("yi.bone",{"flank_length_relation":"left_shorter","middle_shape":"outward"})
    invalid("sea.bird",{"edition":"iban_gomes_rice","observation":"flight","path":"reader_right_to_left"})
    invalid("sea.bone",{"frame":"animal","left_holes":["head"],"right_holes":["head"],"event_outcome":"bad"})
    def nuosu(l,r,e):
        return build("yi.bone",{"edition":"nuosu_ninglang_swancutt","object":"paired_femurs",
                               "left_gap_mm":l,"right_gap_mm":r,"uncertainty_per_gap_mm":e})["chart"]
    assert nuosu(4,7,1)["comparison"]=="left_closer"
    assert nuosu(4,6,1)["traditional_relation"] is None
    assert nuosu(5,5,0)["comparison"]=="equal"
    assert nuosu(7,4,1)["comparison"]=="right_closer"
    invalid("yi.bone",{"edition":"nuosu_ninglang_swancutt","object":"paired_femurs","left_gap_mm":float("nan"),"right_gap_mm":3,"uncertainty_per_gap_mm":0})
    def kb(frame,l,r):
        return build("sea.bone",{"frame":frame,"left_holes":l,"right_holes":r})["chart"]
    assert kb("animal",["head"],["head","foot"])==kb("diviner",["head","foot"],["head"])
    assert kb("animal",["middle"],["head","foot","middle"])["unresolved_multiple_readings"]
    assert kb("animal",["middle"],["head","foot","middle"])["traditional_class"] is None
    assert kb("animal",None,[])["jungle"]["count"] is None and kb("animal",None,[])["house"]["count"]==0
    def bird(bird,form,side,stage,**extra):
        return build("sea.bird",{"edition":"iban_gomes_rice","species":bird,"observation":form,
                                 "side":side,"context":stage,**extra})["chart"]
    assert bird("nendak","seen","left","first_encounter_of_annual_rice_search")["traditional_rule"] is None
    assert bird("unidentified","heard","left","first_encounter_of_annual_rice_search")["traditional_rule"] is None
    assert bird("other_omen_creature","seen","right","first_encounter_of_annual_rice_search")["traditional_rule"]=="另日再候首兆"
    assert bird("beragai","heard","right","on_way_to_padi_work",reported_frequency="frequent")["rest_days_in_text"]==1
    assert bird("beragai","heard","right","on_way_to_padi_work")["traditional_rule"] is None
    data=build("sea.bird",{"edition":"iban_baleh_freeman","species":"nendak","observation":"call","side":"left"})["chart"]
    assert data["form"]=="kiba"
    data=build("sea.bird",{"edition":"iban_baleh_freeman","species":"bejampong","observation":"flight","path":"against_travel"})["chart"]
    assert data["travel_reading"]=="逆行，按本地读法不吉"
    invalid("sea.bird",{"edition":"iban_baleh_freeman","species":"kutok","observation":"call","side":"left"})
    handoff=load("integration.json")
    assert {e["entry_id"] for e in handoff["adapters"]}==set(METHODS)
    for row in handoff["adapters"]:
        assert set(row["fixture_ids"])=={f["id"] for f in fixtures if f["method"]==row["key"]}
    return {"success":True,"methods":len(METHODS),"edition_count":sum(len(describe(m)["editions"]) for m in METHODS),
            "fixtures":len(fixtures),"fixture_types":dict(Counter(f["kind"] for f in fixtures)),
            "formal_event_questions":0,"human_champions":0,"paid_requests":0,
            "artifact_sha256":{name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in handoff["public_allowlist"] if name!="validation.json"}}


if __name__=="__main__":
    output=json.dumps(require_checks(),ensure_ascii=False,indent=2)
    (ROOT/"validation.json").write_text(output+"\n",encoding="utf-8")
    print(output)
