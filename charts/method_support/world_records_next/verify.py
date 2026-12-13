"""Offline check of independently transcribed source examples and method boundaries."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from world_records import METHODS, SOURCES, build, describe


HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def at_path(record, path):
    value = record
    for part in path.split("."):
        value = value[int(part)] if isinstance(value, list) else value[part]
    return value


def require(value, description):
    if not value:
        raise AssertionError(description)


def must_reject(method, inputs):
    try:
        build(method, inputs)
    except ValueError:
        return
    raise AssertionError(f"{method} accepted invalid observations")


def check_examples():
    vectors = read("vectors.json")
    handoff = read("integration.json")
    observed = Counter()
    categories = Counter()
    unique = set()
    for vector in vectors:
        method, ident = vector["method"], vector["id"]
        require(ident not in unique and vector["locator"], ident)
        unique.add(ident)
        observed[method] += 1
        categories[vector["kind"]] += 1
        metadata = describe(method)
        require(set(vector["source_ids"]) <= metadata["source_records"].keys(), ident)
        integrated = handoff["methods"][method]
        require(
            ident in integrated["vector_ids"] and integrated["entry_id"] == method,
            ident,
        )
        result = build(method, vector["inputs"])
        require(
            set(result) <= set(metadata["queryable_fields"]),
            f"{ident} undocumented output",
        )
        for path, value in vector["expected"].items():
            require(at_path(result, path) == value, f"{ident} {path}")
    require(set(METHODS) == set(observed) == set(handoff["methods"]), "coverage")
    require(len(unique) == handoff["source_vector_count"], "source-vector count")
    return dict(observed), dict(categories)


def check_synthetic_boundaries():
    # These tests isolate input handling. They are not records of consultations.
    mixed = {
        "senior_female": "unknown",
        "senior_male": "closed",
        "junior_female": "closed",
        "junior_male": "open",
    }
    observed = build("af.hakata", {"edition": "shona_table", "tablets": mixed})
    require(
        observed["figure_key"] == "?001" and not observed["table_attested_names"],
        "missing tablet",
    )
    pieces = [
        {"id": "A", "object": "物件甲", "position": "rim_surface", "upright": False},
        {"id": "B", "object": "物件乙", "position": "surface", "upright": True},
        {"id": "C", "object": "物件丙", "position": "below_surface", "upright": True},
    ]
    require(
        build("af.basket", {"inventory_size": 3, "pieces": pieces})[
            "upper_rim_or_upright_ids"
        ]
        == ["A", "B"],
        "basket position",
    )
    must_reject("af.basket", {"inventory_size": 2, "pieces": pieces})
    trials = [
        {"spoken_candidate": "甲", "motion": "slides"},
        {"spoken_candidate": "乙", "motion": "sticks"},
    ]
    require(
        build("kuba.itombwa", {"object_id": "Lowe 89.0125", "trials": trials})[
            "candidates_at_adhesion"
        ]
        == ["乙"],
        "rubbing chronology",
    )
    centers = [
        {"id": "A", "center": [0, 0.5], "tip": [0, 0], "side": "unknown"},
        {"id": "B", "center": [1, 0.5], "tip": [1, 1], "side": "flat"},
    ]
    out = build("mixe.maize", {"observations": centers, "querent_id": "A"})
    require(
        out["kernels"][1]["distance_to_querent"] == 1
        and out["kernels"][1]["face_heading_degrees"] == 180,
        "relative seed position",
    )
    must_reject("mixe.maize", {"observations": centers, "querent_id": "C"})
    # Asymmetric pattern catches upside-down transposition even when a printed
    # diagram happens to have a symmetrical matrix.
    mothers = [[1, 2, 2, 2], [2, 2, 1, 2], [1, 1, 2, 2], [1, 2, 2, 1]]
    stack = build("is.raml", {"mothers": mothers})["figures"]
    require(
        [row["marks"] for row in stack[4:8]]
        == [[1, 2, 2, 2], [2, 2, 1, 2], [2, 1, 2, 2], [1, 1, 2, 1]],
        "daughter display orientation",
    )
    must_reject("is.raml", {"mothers": [[0, 1, 1, 1]] * 4})
    must_reject("is.raml", {"houses": [True]})
    must_reject("rom.lots", {"cil_i": 1})
    require(
        build("rom.bird", {"observation": "eats_only"})["recorded_technical_term"]
        is None,
        "bird condition incomplete",
    )
    must_reject(
        "mes.extispicy",
        {
            "landmarks": ["left_lobe"],
            "observed_marks": [{"landmark": "right_lobe", "description": "a"}],
        },
    )
    result = build(
        "mes.stars",
        {
            "witness": "P237883",
            "body": "Mars",
            "reference": "lunar_halo",
            "relation": "inside",
        },
    )
    require(
        result["parallel_obverse_line"] is None
        and result["report_application"] is None,
        "unmatched star report",
    )
    must_reject("mes.dream", {"manual_work": "unknown"})
    must_reject("eg.dream", {"motif": "bed_on_fire", "later_outcome": "private"})


def main():
    manifest = read("manifest.json")
    for name, required in manifest["files"].items():
        raw = (HERE / name).read_bytes()
        require(
            sha256(raw).hexdigest() == required["sha256"]
            and len(raw) == required["bytes"],
            name + " hash",
        )
    observed, kinds = check_examples()
    check_synthetic_boundaries()
    print(
        json.dumps(
            {
                "verified": True,
                "methods": len(observed),
                "sources": len(SOURCES),
                "source_vectors": sum(observed.values()),
                "by_method": observed,
                "by_evidence": kinds,
                "eligible_outcome_questions": 0,
                "human_champion_attempts": 0,
                "model_attempts": 0,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
