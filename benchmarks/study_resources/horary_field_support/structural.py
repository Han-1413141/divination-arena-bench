"""Mechanical chart fields for original Western and numbered KP horary papers."""

from __future__ import annotations

from bisect import bisect_right
from itertools import combinations
import math

from method_support import kp_numbered
from method_support.world_charts import house_for, signed, validate_cusps

SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
RULERS = ("Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
          "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter")
EXALTATION = {0: "Sun", 1: "Moon", 3: "Jupiter", 5: "Mercury",
              6: "Saturn", 9: "Mars", 11: "Venus"}
PLANETS_ZH = {"Sun": "太阳", "Moon": "月亮", "Mercury": "水星", "Venus": "金星",
              "Mars": "火星", "Jupiter": "木星", "Saturn": "土星"}
LORD_FIELDS = ("sign_lord", "star_lord", "sub_lord", "sub_sub_lord")


def degrees(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError("Longitude must be finite")
    return result % 360


def sign_fields(value):
    longitude = degrees(value)
    sign = int(longitude // 30)
    return {
        "longitude_deg": longitude,
        "sign": SIGNS[sign],
        "domicile_ruler": RULERS[sign],
        "exaltation_ruler": EXALTATION.get(sign),
    }


def dignity(planet, value):
    sign = int(degrees(value) // 30)
    opposite = (sign + 6) % 12
    return [label for label, ruler in (
        ("domicile", RULERS[sign]),
        ("exaltation", EXALTATION.get(sign)),
        ("detriment", RULERS[opposite]),
        ("fall", EXALTATION.get(opposite)),
    ) if ruler == planet]


def occupancy(longitude, cusps):
    house = house_for(longitude, cusps)
    next_cusp = cusps[house % 12]
    remainder = (next_cusp - longitude) % 360
    return {"house": house, "next_cusp_house": house % 12 + 1,
            "degrees_before_next_cusp": round(remainder, 8)}


def western_observations(chart):
    if "positions" in chart:
        planets = {body: chart["positions"][body]["longitude_deg"] for body in PLANETS_ZH}
        original_name = chart["basis"]["house_system"]
        cusps = {original_name: [item["longitude_deg"] for item in chart["house_cusps"]]}
        prior = {body: {original_name: chart["positions"][body]["house_by_longitude"]} for body in planets}
    else:
        planets = {body: chart["天体"][name]["经度"] for body, name in PLANETS_ZH.items()}
        cusps = {
            house_system: [wheel["宫头"][str(i)]["经度"] for i in range(1, 13)]
            for house_system, wheel in chart["分宫"].items()
        }
        prior = {planet: chart["天体"][name].get("按黄经分宫", {}) for planet, name in PLANETS_ZH.items()}
    return planets, cusps, prior


def western(chart):
    original, layouts, existing_houses = western_observations(chart)
    planets = {body: sign_fields(value) for body, value in original.items()}
    houses = {}
    check_house = 0
    for name, observations in layouts.items():
        cusps = validate_cusps([degrees(value) for value in observations])
        occupants = {body: occupancy(record["longitude_deg"], cusps) for body, record in planets.items()}
        for body, record in planets.items():
            place = occupants[body]
            if name in existing_houses[body]:
                if place["house"] != int(existing_houses[body][name]):
                    raise ValueError(f"House assignment differs from original for {body}/{name}")
                check_house += 1
            record.setdefault("by_house_system", {})[name] = place
        houses[name] = [
            {**sign_fields(cusp), "house": i,
             "occupants": [body for body, rec in occupants.items() if rec["house"] == i]}
            for i, cusp in enumerate(cusps, 1)
        ]

    for planet, record in planets.items():
        record["dignities"] = dignity(planet, record["longitude_deg"])
    connections = []
    for first, second in combinations(planets, 2):
        first_in_second = [d for d in ("domicile", "exaltation") if planets[first][d + "_ruler"] == second]
        second_in_first = [d for d in ("domicile", "exaltation") if planets[second][d + "_ruler"] == first]
        if first_in_second and second_in_first:
            connections.append({"bodies": [first, second], "first_in_second": first_in_second,
                                "second_in_first": second_in_first})

    return {
        "zodiac": "tropical",
        "dignity_table": "Lilly sign-level domicile, exaltation, detriment and fall",
        "planets": planets,
        "house_systems": houses,
        "mutual_domicile_or_exaltation_placements": connections,
    }, {"house_assignments_checked_against_source": check_house, "observed_house_systems": len(layouts)}


def point(value):
    arcseconds = degrees(value) * 3600
    nearest = round(arcseconds)
    # A printed DMS value converted to binary degrees can land an ULP below an exact arcsecond.
    if abs(arcseconds - nearest) <= 2 * math.ulp(arcseconds):
        arcseconds = nearest % (360 * 3600)
    starts = kp_numbered.interval_starts()
    ptr = bisect_right(starts, arcseconds) - 1
    following = starts[ptr + 1] if ptr + 1 < len(starts) else 360 * 3600
    from_edge = min(arcseconds - starts[ptr], following - arcseconds)
    return {**kp_numbered.point(arcseconds), "distance_to_nearest_rashi_or_sub_boundary_arcsec": round(from_edge, 6)}


def kp_from_print(chart):
    cusps = validate_cusps([degrees(value) for value in chart["house_cusps_deg"]])
    houses = [{"house": i, **point(longitude)} for i, longitude in enumerate(cusps, 1)]
    grahas = {name: {**point(lon), **occupancy(degrees(lon), cusps)}
              for name, lon in chart["positions_deg"].items()}
    return {"cusps": houses, "grahas": grahas, "house_significators": kp_numbered.house_significators(houses, grahas)}


def numbered_kp(chart):
    observed = kp_from_print(chart)
    original = chart["basis"]
    ayanamsa = round(float(original["ayanamsa_deg"]) * 3600)
    rebuilt = kp_numbered.build({
        "datetime": original["local_time"],
        "latitude": original["latitude"],
        "longitude": original["longitude"],
        "horary_number": original["horary_number"],
        "ayanamsa": "Krishnamurti_as_printed",
        "ayanamsa_arcsec": ayanamsa,
        "node_type": "mean",
    })
    diffs = [abs(signed(old["longitude_deg"] - new["longitude_deg"]))
             for old, new in zip(observed["cusps"], rebuilt["cusps"], strict=True)]
    if diffs[0] > 0.51 / 3600:
        raise ValueError("The printed ascendant and recorded KP number disagree")
    changes = []
    for kind, raw, calc in (
        ("cusp", {str(i + 1): item for i, item in enumerate(observed["cusps"])},
         {str(i + 1): item for i, item in enumerate(rebuilt["cusps"])}),
        ("planet", observed["grahas"], rebuilt["grahas"]),
    ):
        for key, old in raw.items():
            new = calc[key]
            different = [field for field in LORD_FIELDS if old[field] != new[field]]
            if kind == "planet" and old["house"] != new["house"]:
                different.append("house")
            if different:
                changes.append({"kind": kind, "key": key, "fields": different})
    return {
        "zodiac": "sidereal; printed KP ayanamsa",
        "horary_number": original["horary_number"],
        "primary_chart": "printed_longitude_support",
        "printed_longitude_support": observed,
        "program_numbered_chart": {
            key: rebuilt[key] for key in ("cusps", "grahas", "significators_by_house", "ruling_planet_inputs", "node_anchors")
        },
    }, {
        "max_ascendant_difference_arcsec": round(diffs[0] * 3600, 8),
        "max_cusp_difference_deg": round(max(diffs), 9),
        "max_graha_difference_deg": round(max(
            abs(signed(old["longitude_deg"] - rebuilt["grahas"][body]["longitude_deg"]))
            for body, old in observed["grahas"].items()
        ), 9),
        "print_vs_program_different_fields": changes,
    }
