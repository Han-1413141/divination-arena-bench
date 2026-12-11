"""离线核对校本日表、木简号和田野图例。所有输入均为验证向量。"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("bone_cal_verified", HERE / "bone_cal.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
build = module.build


def expect_subset(result, expected):
    if isinstance(expected, dict):
        assert isinstance(result, dict) and expected.keys() <= result.keys()
        for key, value in expected.items():
            expect_subset(result[key], value)
    elif isinstance(expected, list):
        assert isinstance(result, list) and len(expected) == len(result)
        for actual, value in zip(result, expected):
            expect_subset(actual, value)
    else:
        assert type(result) is type(expected) and result == expected, (result, expected)


def verify():
    evidence = json.loads((HERE / "bone_cal_evidence.json").read_text(encoding="utf-8"))
    assert set(evidence["methods"]) == set(module.METHODS)
    counts = {}
    ids = set()
    for method, spec in evidence["methods"].items():
        assert set(spec["sources"]) <= set(evidence["sources"])
        counts[method] = len(spec["source_vectors"])
        for v in spec["source_vectors"]:
            assert v["id"] not in ids
            ids.add(v["id"])
            expect_subset(build(method, v["inputs"]), v["expected"])

    # 张、程表一、三、六按月份独立抄作测试，覆盖若干月份两书相同、若干月份取日互异。
    tables = {
        "kanyujing_lishimingyuan": ("甲戌 乙酉 - - 丙午 丁巳 庚辰 辛卯 - - 壬子 癸亥", "major_day"),
        "qian_daxin": ("- 乙酉 甲戌 癸亥 壬子 - - 辛卯 庚辰 丁巳 丙午 -", "major_day"),
        "beida_han_suiwei": ("甲戌 乙酉 申 未 丙午 丁巳 庚辰 辛卯 寅 丑 壬子 癸亥", "written_day"),
    }
    for edition, (items, field) in tables.items():
        for month, written in enumerate(items.split(), 1):
            r = build("cn.bahui", {"edition": edition, "month": month})
            assert r[field] == (None if written == "-" else written)
    smalls = "- 己酉 戊辰 己巳 戊午 - - 己卯 戊戌 己亥 戊子 -".split()
    for month, written in enumerate(smalls, 1):
        r = build("cn.bahui", {"edition": "kanyujing_lishimingyuan", "month": month})
        assert r["minor_day"] == (None if written == "-" else written)
    for specific_day, expected in [("壬申", "地支相合，原简未记日干"), ("癸酉", "地支不符")]:
        assert build("cn.bahui", {"edition": "beida_han_suiwei", "month": 3,
                                  "day_ganzhi": specific_day})["comparison"] == expected
    assert build("cn.bahui", {"edition": "qian_daxin", "month": 5, "day_ganzhi": "戊午"})["comparison"] == "非大会，小会本版未按月定位"
    # 据李家浩表二九店一行，从夏历正月所值寅与十一月所值子检查顺排。
    starts = "寅卯辰巳午未申酉戌亥子丑"
    names = ["结", "阳", "交", None, "阴", "达", "外阳", "外害", "外阴", "绝", None, "秀"]
    for month, first in enumerate(starts, 1):
        inputs = {"edition":"jiudian_lijiahao", "xia_month":month}
        monthly = build("cn.congchen", inputs)
        assert monthly["day_rows"][0]["day_branch"] == first
        assert {row["day_branch"] for row in monthly["day_rows"]} == set("子丑寅卯辰巳午未申酉戌亥")
        for index, row in enumerate(monthly["day_rows"]):
            assert row["day_name"] == names[index]
            assert build("cn.congchen", dict(inputs, day_branch=row["day_branch"]))["selected"] == row
        assert monthly["day_rows"][8]["reading_status"] == "外字据校补"
    dz = dict(edition="dazhai_tao", left_holes=3, right_holes=1, symmetric=False, topic="婚姻")
    assert build("cn.chickenbone", dz)["tendency_if_not_excessive"] == "有利"
    assert build("cn.chickenbone", dz)["source_tendency"] is None
    assert build("cn.chickenbone", dict(dz, reported_excessive=True))["source_tendency"] == "不利"
    assert build("cn.chickenbone", dict(dz, right_holes=0))["source_tendency"] == "不利"
    conflict = build("cn.chickenbone", dict(edition="lingwai", left=[dict(shape="曲", alignment="斜", distance="附骨")], right=[]))
    assert "兼中" in conflict["left"]["markers"][0]["source_tendency"] and conflict["right"]["markers"] == []
    for bad_method, bad in (
        ("cn.bahui", {"edition":"beida_han_suiwei", "month":True}),
        ("cn.bahui", {"edition":"qian_daxin", "month":1, "day_ganzhi":"甲丑"}),
        ("cn.bahui", {"edition":"qian_daxin", "month":2, "leap":True}),
        ("cn.congchen", {"edition":"jiudian_lijiahao", "xia_month":13}),
        ("cn.congchen", {"edition":"jiudian_lijiahao", "xia_month":1, "day_branch":""}),
        ("cn.chickenbone", dict(dz, symmetric=True)),
        ("cn.chickenbone", dict(dz, left_holes=True)),
        ("cn.scapula", {"edition":"miran_nishida", "record_id":"unknown"}),
        ("cn.scapula", {"edition":"padma_fig2", "mark":"烧痕穿孔"}),
        ("cn.scapula", {"edition":"miran_nishida", "record_id":"IOL Tib N 225", "outcome":1}),
    ):
        try:
            build(bad_method, bad)
        except ValueError:
            continue
        raise AssertionError((bad_method, bad))
    return {"ok":True, "status":"passed", "source_vectors":counts, "total_source_vectors":len(ids),
            "calendar_month_table_cells":48, "congchen_month_branch_rows":144,
            "invalid_inputs_rejected":10, "new_scored_event_questions":0, "paid_model_calls":0}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False, indent=2))
