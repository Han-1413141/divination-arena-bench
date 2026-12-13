"""Inspect operator-supplied image files locally without uploading or copying them."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image


def inspect_file(path, expected):
    with path.open("rb") as f:
        hasher = hashlib.sha256()
        for chunk in iter(lambda: f.read(256 * 1024), b""):
            hasher.update(chunk)
        digest = hasher.hexdigest()
    with Image.open(path) as im:
        dimensions = list(im.size)
        fmt = im.format
        im.verify()
    reference_hash = expected.get("verified_original_sha256")
    fingerprint_ok = digest == reference_hash if reference_hash else None
    return {
        "role": expected["role"],
        "size_px": dimensions,
        "jpeg_and_catalogue_dimensions_match": fmt == "JPEG" and dimensions == expected["gallery_dimensions"],
        "file_sha256": digest,
        "matches_verified_original_sha256": fingerprint_ok,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case_id", choices=("MD-01", "MD-02"))
    parser.add_argument("--map", required=True, type=Path)
    parser.add_argument("--photo", required=True, type=Path)
    parser.add_argument("--inventory", type=Path, default=Path(__file__).with_name("image_inventory.json"), help="offline reference inventory")
    args = parser.parse_args()
    source = json.loads(args.inventory.read_text(encoding="utf-8"))
    items = {a["role"]: a for a in source["asset_inventory"] if a["case_id"] == args.case_id}
    try:
        checked = [inspect_file(p, items[role]) for role, p in
                   [("gridded_aerial_map", args.map), ("target_photo", args.photo)]]
    except (OSError, SyntaxError, ValueError) as error:
        parser.exit(2, f"cannot inspect supplied files: {error}\n")
    ok = all(a["jpeg_and_catalogue_dimensions_match"] and a["matches_verified_original_sha256"] is True for a in checked)
    print(json.dumps({"case_id": args.case_id, "files": checked,
                      "both_verified_against_curated_bytes": ok,
                      "image_rights_for_model_evaluation": "not established by this program",
                      "dispatch": False}, indent=2))
    raise SystemExit(0 if ok else 1)
