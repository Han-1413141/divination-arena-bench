"""核对原赛格号登记，并用临时测试图片检查缺图、错图不会被当作原图。"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect(map_path, photo_path):
    return subprocess.run(
        [sys.executable, "-B", str(ROOT / "check_local_assets.py"), "MD-01",
         "--map", str(map_path), "--photo", str(photo_path)],
        capture_output=True, text=True, encoding="utf-8",
    )


def verify():
    manifest = json.loads((ROOT / "manifest.json").read_bytes())
    grid = json.loads((ROOT / "grid.json").read_bytes())
    assets = json.loads((ROOT / "image_inventory.json").read_bytes())["asset_inventory"]
    labels = [f"{r}{c}" for r in "ABC" for c in range(1, 5)]
    require([r["label"] for r in grid["coordinates"]] == labels, "格号不符")
    require(len(manifest["cases"]) == manifest["distinct_target_count"] == 2, "实物目标数不符")
    require(manifest["event_count"] == len({q["shared_event_cluster"] for q in manifest["cases"]}) == 1,
            "原赛分组不符")
    require(manifest["model_dispatch_allowed"] is False and manifest["case_count_ready_for_same_map_comparison"] == 0,
            "缺少原图的比赛不能进入准确率分母")
    require(len(assets) == 4 and sum(bool(a.get("verified_original_sha256")) for a in assets) == 1,
            "四张赛前材料目前只核到一张原图的字节摘要")
    for q in manifest["cases"]:
        expected = {a["role"]: a["gallery_dimensions"] for a in assets if a["case_id"] == q["case_id"]}
        require(len(expected) == 2 and q["options_in_grid_order"] == labels and q["provided_image_count"] == 0,
                "原赛格号、输入种类或可用数不符")
        require(expected == {a["role"]: a["gallery_size_px"] for a in q["required_assets"]}, "图像登记尺寸不符")

    with tempfile.TemporaryDirectory() as d:
        folder = Path(d)
        by_role = {a["role"]: a for a in assets if a["case_id"] == "MD-01"}
        m = folder / "map.jpg"
        photo = folder / "photo.jpg"
        missing = inspect(m, photo)
        require(missing.returncode == 2, "缺图应以状态2退出")
        for role, path in (("gridded_aerial_map", m), ("target_photo", photo)):
            Image.new("RGB", by_role[role]["gallery_dimensions"], "gray").save(path, format="JPEG")
        wrong = inspect(m, photo)
        require(wrong.returncode == 1, "尺寸相同的替代图片应以状态1退出")
        report = json.loads(wrong.stdout)
        require(all(f["jpeg_and_catalogue_dimensions_match"] for f in report["files"]), "测试图尺寸不符")
        require([f["matches_verified_original_sha256"] for f in report["files"]] == [False, None],
                "已核原图不匹配、原图未核应分别保留")
        require(report["both_verified_against_curated_bytes"] is False and report["dispatch"] is False,
                "错图或缺证图不得提交")
    return {"targets": 2, "required_images": 4, "originals_with_verified_hash": 1,
            "ready_for_comparable_test": 0, "negative_image_checks": 2}


if __name__ == "__main__":
    print(json.dumps(verify(), ensure_ascii=False))
