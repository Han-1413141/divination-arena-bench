"""用已发布的地占构盘器生成可按文件摘要发卷的单案 JSON。仅生成未修改的标准顺序。"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import bench
from geomancy_pairs.run import checked_view, source_edition


def materialize(check=False):
    catalog = bench.read(ROOT / "geomancy_pairs/manifest.json")
    edition = source_edition()
    created = 0
    for profile, record in catalog["profiles"].items():
        for cid in sorted(record["cases"]):
            paper = checked_view(edition, catalog, cid, profile)
            destination = ROOT / "sampling/geomancy_views" / profile / (cid + ".json")
            payload = (
                json.dumps(paper, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            ).encode()
            if destination.exists():
                bench.check(destination.read_bytes() == payload, "已有预排盘与计算结果不符 " + cid)
            else:
                bench.check(not check, "缺少已冻结预排盘 " + cid)
                destination.parent.mkdir(exist_ok=True, parents=True)
                with destination.open("xb") as out:
                    out.write(payload)
            created += 1
    return created


if __name__ == "__main__":
    p = argparse.ArgumentParser(__doc__)
    p.add_argument("--check", action="store_true")
    print(json.dumps({"verified_method_case_pairs": materialize(p.parse_args().check)}))
