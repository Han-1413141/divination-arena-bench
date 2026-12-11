"""Verify source-anchored data and edition restrictions. Only reads this package."""
from pathlib import Path
import json
try:
    from .dunhuang import build
except ImportError:
    from dunhuang import build


def verify():
    evidence=json.loads(Path(__file__).with_name("dunhuang_evidence.json").read_text(encoding="utf-8"))
    counts={}
    for method,meta in evidence["methods"].items():
        for v in meta["source_vectors"]:
            out=build(method,v["inputs"])
            for k,val in v["expected"].items():
                if k=="symptom_in": assert val in out["textual_symptom_topics"],v["id"]
                elif k=="belief_in":assert val in out["textual_belief_terms"],v["id"]
                else:assert out[k]==val,v["id"]
            assert out["is_observed_outcome"] is False
        counts[method]=len(meta["source_vectors"])
    # Exhaust the 30 day numbers × 12 branches independently of calendar conversion.
    pairs=0
    for day in range(1,31):
        for branch in "子丑寅卯辰巳午未申酉戌亥":
            r=build("cn.nici",dict(mode="lunar_taboo",lunar_day=day,day_branch=branch))
            assert r["listed_taboo"]==(day in {4,7,20} or branch=="子")
            pairs+=1
    invalid=[
        ("cn.nici",dict(mode="lunar_taboo",lunar_day=True,day_branch="丑")),
        ("cn.nici",dict(mode="guest_seat",seat_branch="丑")),
        ("cn.nici",dict(mode="five_colours",observed_colour="")),
        ("cn.nici",dict(mode="guest_seat",seat_branch="子",家庭实际人数=9)),
        ("cn.lai",dict(arrival_hour_branch="子",topic="失物")),
        ("cn.lai",dict(arrival_hour_branch="卯",topic="占病",病情="确诊")),
        ("cn.wuyin",dict(record_id="sui_yang_zhong",surname="杨")),
        ("cn.wuyin",dict(record_id="unlisted")),("cn.wuyin",dict(笔画=8)),
    ]
    for method,inputs in invalid:
        try:build(method,inputs)
        except ValueError:continue
        raise AssertionError((method,inputs))
    # Do not share mutable internal source data across callers.
    r=build("cn.wuyin",{"record_id":"han_li_yan"})
    r["authority"].clear()
    assert build("cn.wuyin",{"record_id":"han_li_yan"})["authority"]
    assert build("cn.nici",dict(mode="guest_seat",seat_branch="子"))["cluster_family"]==build("cn.lai",dict(arrival_hour_branch="子",topic="占病"))["cluster_family"]
    return {"ok":True,"status":"passed","source_vectors":counts,"taboo_combinations":pairs,
            "invalid_inputs_rejected":len(invalid),"new_scored_event_questions":0,"paid_model_calls":0}

if __name__=="__main__":print(json.dumps(verify(),ensure_ascii=False,indent=2))
