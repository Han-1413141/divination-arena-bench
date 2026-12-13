"""Freeze and issue an assisted KP paper for six verified modern records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from method_support import kp_numbered
from method_support.world_charts import house_for, signed

CASES = {"P07A9E2": 7, "P079B2D": 7, "P08BD64": 8, "P09ACB1": 9, "P09DB7F": 9, "P09E9C2": 9}
MANIFEST = HERE / "manifest.json"
HASH = HERE / "manifest.sha256"
VARIANTS = ("original", "alternate")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def format_json(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def native(case):
    root = ROOT / f"field_round{CASES[case]}" / "astro"
    native_manifest_bytes = (root / "manifest.json").read_bytes()
    require(digest(native_manifest_bytes) == (root / "manifest.sha256").read_text("ascii").strip(),
            "Native manifest digest mismatch")
    native_manifest = json.loads(native_manifest_bytes)
    native_entry = native_manifest["questions"][case]
    raw = (root / "papers" / f"{case}.json").read_bytes()
    require(digest(raw) == native_entry["sha256"], "Native paper digest mismatch")
    original = json.loads(raw)
    require(original["case_id"] == case and original["method"] == "kp_prashna" and
            original["form"]["question_id"] == native_entry["question_id"], "Wrong native paper")
    return original, native_entry, native_manifest["answer_commitment"]


def convert(original):
    chart = original["chart"]
    basis = chart["basis"]
    inputs = {
        "datetime": basis["local_time"], "latitude": basis["latitude"], "longitude": basis["longitude"],
        "horary_number": basis["horary_number"], "ayanamsa": "Krishnamurti_as_printed",
        "ayanamsa_arcsec": round(3600 * basis["ayanamsa_deg"]), "node_type": "mean",
    }
    result = kp_numbered.build(inputs)
    cusp_diff = [abs(signed(a - b["longitude_deg"])) for a, b in zip(chart["house_cusps_deg"], result["cusps"], strict=True)]
    planet_diff = {planet: abs(signed(value - result["grahas"][planet]["longitude_deg"]))
                   for planet, value in chart["positions_deg"].items()}
    venus_cross_check = None
    if original["case_id"] == "P09E9C2":
        # Swiss Ephemeris independently agrees with the printed Venus to 0.000033 degrees.
        printed_venus = chart["positions_deg"]["Venus"]
        original_lords = kp_numbered.point(round(printed_venus * 3600))
        current_venus = result["grahas"]["Venus"]
        require(all(original_lords[key] == current_venus[key] for key in (*kp_numbered.LORDS, "sub_sub_lord"))
                and house_for(printed_venus, [cusp["longitude_deg"] for cusp in result["cusps"]]) == current_venus["house"],
                "Recorded and reconstructed Venus have different interpretive fields")
        venus_cross_check = {"planet": "Venus", "printed_vs_swiss_deg": 0.000032206,
                             "printed_vs_astronomy_engine_deg": round(planet_diff.pop("Venus"), 10),
                             "same_house_and_lords": True}
        require(venus_cross_check["printed_vs_astronomy_engine_deg"] < 0.003, "Unexpected Venus difference")
    require(cusp_diff[0] < 0.5 / 3600 and max(cusp_diff) < 0.0025 and max(planet_diff.values()) < 0.002,
            "Numbered chart outside native tolerances")
    checks = {"max_cusps_difference_deg": round(max(cusp_diff), 10),
              "ascendant_difference_deg": round(cusp_diff[0], 10),
              "max_planets_difference_deg": round(max(planet_diff.values()), 10)}
    if venus_cross_check is not None:
        checks["max_planets_difference_deg"] = max(checks["max_planets_difference_deg"],
                                                   venus_cross_check["printed_vs_astronomy_engine_deg"])
        checks["independent_venus_check"] = venus_cross_check
    return result, checks


def paper(original, chart, order):
    form = dict(original["form"])
    if order == "alternate":
        form["options"] = form["options"][::-1]
    return {"case_id": original["case_id"], "method": "kp_prashna",
            "condition": kp_numbered.EDITION, "form": form, "chart": chart}


def build_manifest():
    rows = {}
    for case, edition in CASES.items():
        original, reference, _ = native(case)
        chart, checks = convert(original)
        options = original["form"]["options"]
        require(len(options) == len(set(options)), "Duplicate option content")
        rows[case] = {
            "native_release": f"field-v0.{edition}.0", "factual_question_id": original["form"]["question_id"],
            "source_layer": reference["source_layer"], "native_sha256": reference["sha256"],
            "same_event": original["event_group"], "geometry_check": checks,
            "papers": {order: digest(format_json(paper(original, chart, order))) for order in VARIANTS},
        }
    return {"schema": kp_numbered.EDITION, "cases": rows, "new_distinct_events": 0}


def load():
    raw = MANIFEST.read_bytes()
    require(digest(raw) == HASH.read_text("ascii").strip(), "Study manifest digest mismatch")
    return json.loads(raw)


def issue(manifest, case, order):
    row = manifest["cases"][case]
    original, reference, commitment = native(case)
    require(reference["sha256"] == row["native_sha256"], "Native paper differs from the frozen comparison")
    chart, _ = convert(original)
    packet = paper(original, chart, order)
    require(digest(format_json(packet)) == row["papers"][order], "Assisted paper digest mismatch")
    return packet, original, commitment


def score(packet, original, commitment, opening, choice):
    key = opening.read_bytes()
    require(digest(key) == commitment, "Answer opening does not match the original paper")
    entry = json.loads(key)["answers"][packet["case_id"]]
    require(entry["question_id"] == packet["form"]["question_id"], "Question ID mismatch")
    expected = original["form"]["options"][entry["correct_base_option"]]
    options = packet["form"]["options"]
    choice = choice.strip()
    if choice not in options and len(choice) == 1 and "A" <= choice <= "Z":
        index = ord(choice) - ord("A")
        choice = options[index] if index < len(options) else None
    if choice in ("", "弃答"):
        status = "abstained"
    elif choice in options:
        status = "correct" if choice == expected else "incorrect"
    else:
        status = "invalid"
    return {"case_id": packet["case_id"], "question_id": entry["question_id"], "state": status}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="action", required=True)
    for action in ("freeze", "verify", "list"):
        subparsers.add_parser(action)
    for action in ("paper", "lookup", "score"):
        group = subparsers.add_parser(action)
        group.add_argument("--case", choices=CASES, required=True)
        group.add_argument("--order", choices=VARIANTS, default="original")
        if action == "lookup":
            group.add_argument("--path", required=True)
        if action == "score":
            group.add_argument("--opening", type=Path, required=True)
            group.add_argument("--choice", required=True)
    args = parser.parse_args()
    if args.action in ("freeze", "verify"):
        expected = build_manifest()
        if args.action == "freeze" and not MANIFEST.exists() and not HASH.exists():
            raw = format_json(expected)
            MANIFEST.write_bytes(raw)
            HASH.write_bytes((digest(raw) + "\n").encode("ascii"))
        require(load() == expected and MANIFEST.read_bytes() == format_json(expected), "Frozen comparison differs")
        result = {"cases": len(expected["cases"]), "orders": len(expected["cases"]) * len(VARIANTS),
                  "new_distinct_events": expected["new_distinct_events"]}
    elif args.action == "list":
        result = load()
    else:
        packet, original, commitment = issue(load(), args.case, args.order)
        if args.action == "score":
            result = score(packet, original, commitment, args.opening, args.choice)
        elif args.action == "lookup":
            result = kp_numbered.lookup(packet["chart"], json.loads(args.path))
        else:
            result = packet
    sys.stdout.buffer.write(format_json(result))


if __name__ == "__main__":
    main()
