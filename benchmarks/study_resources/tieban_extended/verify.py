"""从公开输入和已定位的数值复验，不访问网络。"""
import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def load(file):
    spec = importlib.util.spec_from_file_location(file.stem, file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check():
    if not __debug__:
        raise RuntimeError("复核需要启用断言")
    calc = load(ROOT / "calculate.py")
    cases = json.loads((ROOT / "examples.json").read_text(encoding="utf-8"))
    ty = cases["tianyuan"]
    result = calc.select(ty["input"]["pillars"])
    sources = json.loads((ROOT / "sources.json").read_text(encoding="utf-8"))["sources"]
    ids = {source["id"] for source in sources}
    assert len(ids) == len(sources)
    assert set(ty["source"] + cases["shaozi"]["source"]) <= ids
    assert result == ty["recomputed"]
    assert ty["printed"]["horizontal"] == [6714, 9238, 6972, 1346]
    assert ty["printed"]["vertical"] == [6729, None, None, None]
    with (ROOT / "pillar_table.csv").open(encoding="utf-8", newline="") as stream:
        table = list(csv.reader(stream))[1:]
    assert len(table) == len(set(calc.PILLARS)) == 60
    for pillar, row in zip(calc.PILLARS, table):
        assert row == list(map(str, calc.column(pillar)))
        assert calc.select(["--pillar", pillar])["vertical"] == int(row[-1])
    variants = calc.select(["--variants"])
    assert variants["tianyuan"]["recomputed"] == result
    assert variants["tianyuan"]["printed"] == ty["printed"]
    assert result["horizontal"][1] == 9236
    sz = cases["shaozi"]
    person = sz["printed"]["person_code"]
    temperament = sz["temperament"]
    ancestry = sz["ancestral_property"]
    assert calc.select(["--shaozi", "性情"])["example"] == temperament
    assert calc.select(["--shaozi", "祖业"])["example"] == ancestry
    assert variants["shaozi"]["ancestral_property"] == ancestry
    assert (temperament["element_number"], temperament["hexagram"], temperament["sound"]) == (5, "升", "邦")
    assert (ancestry["element_number"], ancestry["month_branch"], ancestry["sound"]) == (35, "未", "疑")
    assert person + 5 == temperament["total"] == 9549
    assert (9549 % 12, sz["printed"]["moving_line"]) == (9, 4)
    assert temperament["hex_number"] + temperament["qi_number"] == temperament["article"] == 9568
    assert person + 35 == ancestry["total"] == 9579
    for origin, divisor in [("printed_rule", 5), ("printed_example", 12)]:
        assert ancestry[origin] == {"modulus": divisor, "remainder": 9579 % divisor, "hexagram": "咸"}
    assert ancestry["hex_number"] + ancestry["qi_number"] == ancestry["article"] == 8782
    print("六十甲子表、田园派八数、邵子性情与祖业两条原例算术一致")
    if len(sys.argv) == 2:
        engine = load(Path(sys.argv[1]).resolve())
        for row in table:
            # 复用年柱函数逐项校核，不把占位柱当成真实生辰。
            expected = engine.build("tieban_tianyuan", {"pillars": [row[0]] * 4})
            assert [expected["upper_sum"], expected["lower_sum"], expected["first_article"]] == list(map(int, row[5:]))
        chart = engine.build("shaozi_chentuan", sz["input"])
        for key, value in sz["printed"].items():
            actual = chart[key]["name"] if key in {"postnatal", "changed"} else chart[key]
            assert actual == value, (key, actual, value)
        print("已有排盘程序独立复核六十柱及邵子三数、卦爻通过")
    elif len(sys.argv) > 2:
        raise ValueError("最多提供一个 iron_numbers.py 路径")


if __name__ == "__main__":
    check()
