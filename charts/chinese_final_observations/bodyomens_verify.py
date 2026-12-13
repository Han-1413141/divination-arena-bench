"""逐节核对例子，另查双侧与时辰的缺记、换日和争议条目。"""
from pathlib import Path
import json
if __package__:
    from .bodyomens import build, BRANCHES, SINGLE, SIDED, EDITION, MAOSHI
else:
    from bodyomens import build, BRANCHES, SINGLE, SIDED, EDITION, MAOSHI

def verify():
    doc = json.loads(Path(__file__).with_name("bodyomens_evidence.json").read_text(encoding="utf-8"))
    vectors = doc["methods"]["cn.bodyomens"]["source_vectors"]
    for item in vectors:
        chart = build("cn.bodyomens",item["inputs"])
        for key,value in item["expected"].items():
            actual = chart["historical_entries"][0][key] if key=="association" else chart[key]
            assert actual == value, item["id"]
    # 七个章节独立计数，两章双侧；未释定的字不强行成义。
    cells = gaps = 0
    for sign in (*SINGLE,*SIDED):
        sides = ("左","右") if sign in SIDED else (None,)
        for branch in BRANCHES:
            for side in sides:
                chart = build("cn.bodyomens",{"edition":EDITION,"sign":sign,"side":side,"hour_branch":branch})
                assert chart["status"]=="已定位旧表" and chart["independent_outcome"] is None
                cells += 1
                gaps += chart["historical_entries"][0]["association"] is None
    assert cells==108 and gaps==1
    for hour in range(24):
        for minute in (0,59):
            stamp=f"2024-01-15T{hour:02d}:{minute:02d}:00+08:00"
            chart = build("cn.bodyomens",{"edition":EDITION,"sign":"喷嚏","civil_datetime":stamp})
            assert chart["observed_hour_branch"]==("子丑寅卯辰巳午未申酉戌亥"[((hour+1)//2)%12])
    chart = build("cn.bodyomens",{"edition":EDITION,"sign":"耳鸣","side":"双侧","hour_branch":"子"})
    assert [e["association"] for e in chart["historical_entries"]]==["友人挂念","财物损失"]
    assert build("cn.bodyomens",{"edition":EDITION,"sign":"耳鸣","hour_branch":"子"})["missing_fields"]==["侧别"]
    assert not build("cn.bodyomens",{"edition":MAOSHI,"sign":"喷嚏","hour_branch":"子"})["time_used_for_lookup"]
    invalid = [
        dict(edition=EDITION,sign="耳痒",hour_branch="寅"),
        dict(edition=EDITION,sign="打嗝",hour_branch="卯"),
        dict(edition=EDITION,sign="耳热",side="左",hour_branch="子"),
        dict(edition=EDITION,sign="眼跳",side="三",hour_branch="子"),
        dict(edition=MAOSHI,sign="耳鸣",side="左",hour_branch="子"),
        dict(edition=EDITION,sign="喷嚏",civil_datetime="2024-01-01T15:30"),
        dict(edition=EDITION,sign="喷嚏",civil_datetime="2024-01-01T15:30:00+08:00",hour_branch="子"),
        dict(edition=EDITION,sign="耳鸣",hour_branch="子",side="左",outcome="补录"),
    ]
    for data in invalid:
        try:build("cn.bodyomens",data)
        except ValueError:continue
        raise AssertionError(data)
    return {"ok":True,"status":"passed","source_vectors":len(vectors),"yuxia_hour_and_side_cells":cells,
            "unresolved_cell_meanings":gaps,"clock_boundary_checks":48,"independent_observation_records":1,
            "independent_scored_outcomes":0,"new_scored_event_questions":0}
if __name__ == "__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
