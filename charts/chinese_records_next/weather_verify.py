"""风、鸣声与物候的文献和观测回放。"""
from pathlib import Path
import json
if __package__:
    from .weather_animals import build, DIRECTIONS, BRANCHES
else:
    from weather_animals import build, DIRECTIONS, BRANCHES

HERE = Path(__file__).resolve().parent

def verify():
    evidence = json.loads((HERE / "weather_evidence.json").read_text(encoding="utf-8"))
    for vector in evidence["source_vectors"]:
        output = build(vector["method"], vector["inputs"])
        assert all(output[key] == value for key, value in vector["expected_fields"].items()), vector["id"]
    for bearing, sector in ((0,"北"),(22.499,"北"),(22.5,"东北"),(337.5,"北"),(359.999,"北")):
        output = build("cn.fengjiao",dict(edition="fengjiaoshu_juan4",from_bearing=bearing))
        assert output["wind_from"] == sector
    chart = [build("cn.fengjiao",dict(edition="fengjiaoshu_juan4",from_direction=d)) for d in DIRECTIONS]
    assert [r["trigram"] for r in chart] == list("坎艮震巽离坤兑乾")
    watches = ("旦至食","食至日昳","日昳至餔","餔至下餔","下餔至日入")
    for watch, crop in zip(watches, "麦稷黍菽麻"):
        assert build("cn.fengjiao",dict(edition="shiji_zhengdan",from_direction="东",lunar_month=1,lunar_day=1,watch=watch))["crop_of_watch"] == crop
    for hour in range(24):
        for edition, kind in (("yuxia_magpie","鹊噪"),("yuxia_dog","犬嚎")):
            clock = f"2024-01-01T{hour:02}:01:00+08:00"
            rec = build("cn.birdcall",dict(edition=edition,observed_kind=kind,civil_datetime=clock))
            assert rec["hour_branch"] == BRANCHES[((hour + 1) // 2) % 12]
            if kind == "犬嚎" and rec["hour_branch"] in "寅卯":
                assert rec["traditional_association"] is None
                assert build("cn.birdcall",dict(edition=edition,observed_kind=kind,civil_datetime=clock,upward_howl=True))["traditional_association"]
    terms = json.loads((HERE / "phenology.json").read_text(encoding="utf-8"))
    assert len(terms) == 24
    lacunae = []
    for term, rows in terms.items():
        assert len(rows) == 3
        for ordinal,(phenomenon,association) in enumerate(rows,1):
            direct = build("cn.phenology",dict(term=term,ordinal=ordinal))
            assert direct["actual_observation_status"] == "not_recorded"
            assert direct["applied_to_observation"] is None
            assert direct["expected_phenomenon_in_source"] == phenomenon
            assert direct["if_deviation_traditional_association"] == association
            for day in direct["day_range"]:
                assert build("cn.phenology",dict(term=term,day_in_term=day))["ordinal"] == ordinal
            if association is None:
                lacunae.append((term,ordinal))
    assert set(lacunae) == {("惊蛰",2),("春分",1),("春分",2),("处暑",2),("秋分",2),("大雪",1),("大雪",2)}
    assert build("cn.phenology",dict(term="立春",ordinal=1,observation="observed_to_differ"))["applied_to_observation"] == "号令受阻"
    invalid = [
        ("cn.fengjiao",dict(edition="shiji_zhengdan",lunar_month=1,lunar_day=2,from_direction="东")),
        ("cn.fengjiao",dict(edition="shiji_zhengdan",lunar_month=1,lunar_day=1,from_direction="东",leap_month=True)),
        ("cn.fengjiao",dict(edition="fengjiaoshu_juan4",from_direction="东",from_bearing=90)),
        ("cn.fengjiao",dict(edition="fengjiaoshu_juan4",from_bearing=True)),
        ("cn.birdcall",dict(edition="yuxia_magpie",observed_kind="犬嚎",hour_branch="卯")),
        ("cn.birdcall",dict(edition="yuxia_magpie",observed_kind="鹊噪",civil_datetime="2024-01-01T01:00:00")),
        ("cn.phenology",dict(term="立春",ordinal=1,day_in_term=1)),
        ("cn.phenology",dict(term="立春",day_in_term=16)),
        ("cn.phenology",dict(term="立春",ordinal=1,outcome="bad")),
    ]
    for method, inputs in invalid:
        try:
            build(method,inputs)
        except ValueError:
            pass
        else:
            raise AssertionError((method,inputs))
    return {"ok":True,"distinct_observation_clusters":2,"observation_replays":3,"wind_directions":8,"historical_watches":5,"animal_hour_slots":24,"phenology_slots":72,"incomplete_association_slots":7,"invalid_inputs_rejected":len(invalid),"new_scored_event_questions":0}

if __name__ == "__main__":
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
