"""Recompute the core chart coordinates using the public, offline field-v0.2.0 engine."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CHINESE_PLANETS = "太阳 月亮 水星 金星 火星 木星 土星".split()
ENGINE_FILES = {
    "horary_prashna_v17/__init__.py": "7eb2817321460346d3cb16e486ef2402354410092c7d26fd44161c8d3a452b09",
    "prashna_pairs/__init__.py": "32509186b54dbc800c605497f0bad5cc47d2751146f854cfc13f28bd8c9d6c7b",
    "method_support/indic_charts.py": "691b2f00d5ed837a04186a9e81115075726cd7635858249b92c0e7d25251d25e",
    "method_support/world_charts.py": "f16df3a13dc1c0f250e8826ec3ff0786e172c681e654739724879db97c17ccda",
    "method_support/world_vendor/astronomy_engine.py": "5f3a17c0b14290d084eeb0d29b00b3139cd1703a8d30fa5eb141398a24719261",
}
def read(path):
    return json.loads(path.read_bytes())

def difference(a, b):
    return abs((a - b + 180) % 360 - 180)

def reproduce(repo):
    for name, expected in ENGINE_FILES.items():
        data = (repo / name).read_bytes().replace(b"\r\n", b"\n")
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("计算器版本与公开依赖不符 " + name)
    sys.path.insert(0, str(repo))
    from method_support.world_charts import ephemeris, BODIES
    from horary_prashna_v17 import solve
    sources = read(HERE / "sources.json")
    observed = {}
    western = {}
    for group in ("prospective", "retrospective"):
        for item in read(HERE / group / "manifest.json")["cases"]:
            case_id = item["id"]
            unit = read(HERE / group / item["path"])
            western[case_id] = unit
            chart = unit["chart"]
            obs = sources[case_id]["input"]
            coords = dict(time_role="question", datetime=obs["当地问事时间"],
                          latitude=obs["纬度"], longitude=obs["经度"], house_system="Regiomontanus")
            planets, cusps, axes, _ = ephemeris(coords)
            planet_error = max(difference(planets[name]["longitude"], chart["天体"][cn]["经度"])
                               for name, cn in zip(BODIES, CHINESE_PLANETS))
            cusp_error = max(difference(cusp, chart["分宫"]["Regiomontanus"]["宫头"][str(i)]["经度"])
                             for i, cusp in enumerate(cusps, 1))
            axis_error = max(difference(axes[name], chart["四轴"][cn]["经度"])
                             for name, cn in [("asc","上升"),("mc","天顶")])
            if planet_error >= 0.01 or max(cusp_error, axis_error) >= 0.001:
                raise ValueError("盘面差异超限 " + case_id)
            observed[case_id] = {"max_seven_planet_deg":round(planet_error,7),
                                 "max_twelve_cusp_deg":round(cusp_error,7),
                                 "max_axis_deg":round(axis_error,7)}
    native = read(HERE / "indian_native" / "manifest.json")
    for case in native["cases"]:
        case_id = case["id"]
        unit = read(HERE / "indian_native" / case["path"])
        recalculated = solve(western[case_id])
        if recalculated != unit:
            raise ValueError("印度题包重排结果与公开内容不同 " + case_id)
        observed[case_id]["complete_indian_packet_reproduced"] = True
    return observed

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", type=Path, required=True)
    result = reproduce(parser.parse_args().repository.resolve())
    print(json.dumps(result, indent=2, ensure_ascii=False))

