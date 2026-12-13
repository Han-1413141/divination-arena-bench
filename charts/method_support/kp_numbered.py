"""Build and query a numbered KP horary chart from a documented question."""
from __future__ import annotations

import argparse
from bisect import bisect_right
from datetime import timezone
from functools import lru_cache
import json
import math
from pathlib import Path
import sys

from . import indic_charts as indic
from . import indic_next
from . import world_charts as world
from .world_vendor import astronomy_engine as astro

EDITION = "kp-numbered-placidus-v1"
WEEKDAY_LORDS = ("Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Sun")
INPUTS = ("horary_number", "datetime", "latitude", "longitude", "ayanamsa", "ayanamsa_arcsec", "node_type")
LORDS = ("sign_lord", "star_lord", "sub_lord")


def coordinates(lambda_radians, obliquity):
    sine = math.sin(lambda_radians)
    right_ascension = math.atan2(math.cos(obliquity) * sine, math.cos(lambda_radians))
    declination = math.asin(math.sin(obliquity) * sine)
    return right_ascension, declination


def ecliptic_longitude(right_ascension, obliquity):
    return math.atan2(math.sin(right_ascension), math.cos(obliquity) * math.cos(right_ascension))


def semi_day_arc(declination, latitude):
    return math.acos(-math.tan(latitude) * math.tan(declination))


def placidus_from_ascendant(ascendant_deg, latitude_deg, obliquity_deg):
    """Return the 12 tropical cusps for the eastern ecliptic Ascendant."""
    ascendant, latitude, obliquity = map(math.radians, (ascendant_deg, latitude_deg, obliquity_deg))
    if abs(latitude) + obliquity >= math.pi / 2:
        raise ValueError("Placidus semiarcs require a location inside the polar circles")

    ra, dec = coordinates(ascendant, obliquity)
    meridian_ra = ra - semi_day_arc(dec, latitude)
    mc = math.degrees(ecliptic_longitude(meridian_ra, obliquity)) % 360

    def cusp(fraction, below_horizon):
        low, high = 0.0, math.pi
        # Evaluate each cusp's own day or night arc, using the eastern half of the sky.
        for _ in range(52):
            hour = (low + high) / 2
            longitude = ecliptic_longitude(meridian_ra + hour, obliquity)
            _, declination = coordinates(longitude, obliquity)
            daylight = semi_day_arc(declination, latitude)
            target = daylight + fraction * (math.pi - daylight) if below_horizon else fraction * daylight
            if hour < target:
                low = hour
            else:
                high = hour
        return math.degrees(ecliptic_longitude(meridian_ra + (low + high) / 2, obliquity)) % 360

    second, third = cusp(1 / 3, True), cusp(2 / 3, True)
    eleventh, twelfth = cusp(1 / 3, False), cusp(2 / 3, False)
    first_six = [ascendant_deg, second, third, (mc + 180) % 360,
                 (eleventh + 180) % 360, (twelfth + 180) % 360]
    cusps = first_six + [(start + 180) % 360 for start in first_six]
    return world.validate_cusps(cusps), math.degrees(meridian_ra) % 360


@lru_cache(maxsize=1)
def interval_starts():
    return tuple(row["start_arcsec"] for row in indic_next.kp_rows())


def point(lon_arcsec):
    row = indic_next.kp_rows()[bisect_right(interval_starts(), lon_arcsec) - 1]
    sub_lord_index = indic.DASHA.index(row["sub_lord"])
    sub_width = row["sub_end_arcsec"] - row["sub_start_arcsec"]
    offset_times_cycle = (lon_arcsec - row["sub_start_arcsec"]) * 120
    cumulative_years = 0
    for offset in range(9):
        sub_sub_index = (sub_lord_index + offset) % 9
        cumulative_years += indic.YEARS[sub_sub_index]
        if offset_times_cycle < cumulative_years * sub_width:
            break
    return {
        "longitude_deg": round(lon_arcsec / 3600, 9),
        "rashi": row["rashi"], "nakshatra": row["nakshatra"],
        "sign_lord": row["sign_lord"], "star_lord": row["star_lord"], "sub_lord": row["sub_lord"],
        "sub_sub_lord": indic.DASHA[sub_sub_index], "numbered_interval": row["number"],
    }


def house_significators(house_cusps, grahas):
    by_house = {}
    for cusp in house_cusps:
        house = cusp["house"]
        owner = cusp["sign_lord"]
        tenants = [planet for planet, body in grahas.items() if body["house"] == house]
        by_house[str(house)] = {
            "A_in_star_of_occupant": [planet for planet, body in grahas.items() if body["star_lord"] in tenants],
            "B_occupants": tenants,
            "C_in_star_of_owner": [planet for planet, body in grahas.items() if body["star_lord"] == owner],
            "D_cusp_sign_lord": [owner],
        }
    return by_house


def ruling_planet_inputs(local, t, latitude, longitude, natural_ascendant, moon):
    observer = astro.Observer(latitude, longitude)
    last_sunrise = astro.SearchRiseSet(astro.Body.Sun, observer, astro.Direction.Rise, t, -1.25)
    sunrise_local = None
    if last_sunrise is not None:
        # Astronomy Engine's naive result is a UTC instant.
        sunrise_local = last_sunrise.Utc().replace(tzinfo=timezone.utc).astimezone(local.tzinfo)
    return {
        "actual_ascendant": natural_ascendant,
        "moon_lords": {lord: moon[lord] for lord in LORDS},
        "civil_weekday_lord": WEEKDAY_LORDS[local.weekday()],
        "sunrise_weekday_lord": WEEKDAY_LORDS[sunrise_local.weekday()] if sunrise_local is not None else None,
        "last_sunrise_local": sunrise_local.isoformat(timespec="seconds") if sunrise_local is not None else None,
    }


def build(data):
    world.fields(data, INPUTS, ("site_timezone",))
    seeded = indic_next.kp({"mode": "recorded_horary_number", "time_role": "numbered_question",
                            "horary_number": data["horary_number"]})
    question_data = {key: value for key, value in data.items() if key != "horary_number"}
    timed = indic_next.kp({**question_data, "mode": "time_place_with_recorded_kp_ayanamsa", "time_role": "question"})
    local, utc, latitude, longitude = indic.local_time_and_place(data)
    t = indic.astro_time(utc)
    rotation = astro.Rotation_EQD_ECT(t).rot
    epsilon = math.degrees(math.atan2(rotation[2][1], rotation[1][1]))
    ayanamsa_arcsec = timed["basis"]["ayanamsa_arcsec_as_recorded"]
    ayanamsa_deg = ayanamsa_arcsec / 3600
    ascendant_arcsec = seeded["ascendant_arcsec"]
    tropical_cusps, meridian_ra = placidus_from_ascendant((ascendant_arcsec / 3600 + ayanamsa_deg) % 360, latitude, epsilon)
    cusp_arcsec = [((cusp - ayanamsa_deg) % 360) * 3600 for cusp in tropical_cusps]
    cusp_arcsec[0] = ascendant_arcsec
    cusp_arcsec[6] = (ascendant_arcsec + indic_next.CIRCLE // 2) % indic_next.CIRCLE
    cusps = [z / 3600 for z in cusp_arcsec]
    houses = [dict(point(z), house=index) for index, z in enumerate(cusp_arcsec, start=1)]
    sky = timed["points"]
    grahas = {name: dict(point(row["longitude_arcsec"]), house=world.house_for(row["longitude_arcsec"] / 3600, cusps))
              for name, row in sky.items() if name != "Asc"}
    natural_ascendant = point(sky["Asc"]["longitude_arcsec"])
    rulers = ruling_planet_inputs(local, t, latitude, longitude, natural_ascendant, grahas["Moon"])
    nodes = {
        node: {"occupies": grahas[node]["house"], "dispositor": grahas[node]["sign_lord"],
               "star_lord": grahas[node]["star_lord"], "opposite": opposite}
        for node, opposite in (("Rahu", "Ketu"), ("Ketu", "Rahu"))
    }
    return {
        "method": "kp_prashna", "edition": EDITION,
        "basis": {**question_data, "time_role": "numbered_question", "zodiac": "KP_sidereal",
                  "house_system": "Placidus", "utc": utc.isoformat(),
                  "planetary_ephemeris": timed["basis"]["engine"], "cuspal_obliquity_deg": round(epsilon, 9),
                  "meridian_right_ascension_deg": round(meridian_ra, 9)},
        "seed": seeded["interval"], "cusps": houses, "grahas": grahas, "significators_by_house": house_significators(houses, grahas),
        "ruling_planet_inputs": rulers, "node_anchors": nodes,
    }


def lookup(packet, path):
    if not isinstance(path, list) or packet.get("edition") != EDITION:
        raise ValueError("Use a numbered KP chart and a JSON list of field names or array positions")
    value = packet
    for item in path:
        if isinstance(value, dict) and isinstance(item, str) and item in value:
            value = value[item]
        elif isinstance(value, list) and type(item) is int and 0 <= item < len(value):
            value = value[item]
        else:
            raise ValueError("Requested field is absent in this chart")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("chart", "lookup"))
    parser.add_argument("input", type=Path)
    parser.add_argument("path", nargs="?")
    args = parser.parse_args()
    data = json.loads(args.input.read_bytes())
    if args.action == "chart":
        result = build(data)
    else:
        if args.path is None:
            parser.error("lookup needs a JSON path")
        result = lookup(data, json.loads(args.path))
    sys.stdout.buffer.write((json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
