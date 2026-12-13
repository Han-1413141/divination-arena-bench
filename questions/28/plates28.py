"""Recorded Vera Sibilla spreads with position-wise, non-predictive references."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GUIDE = ROOT / "field_editions/italian-sibilla/reference"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(GUIDE))
from field_round17.exam import trial
import sibilla

require = trial.require


@lru_cache(maxsize=1)
def extensions():
    table = trial.read(HERE/"extensions.json")
    require(set(table) == {c["id"] for c in trial.read(GUIDE/"cards.json")["cards"]} and
            all(isinstance(x, str) and x.strip() for x in table.values()), "Reference table incomplete")
    return table


def parse_card(name, role):
    if isinstance(name, dict):
        direction = name.get("orientation", "unknown")
        return {"card": name["name"], "position": role,
                "orientation": "unknown" if direction == "unspecified" else direction}
    direction = "unknown"
    for marker in (" R.", "（逆）", " (逆)", " 逆", " (R)"):
        if name.endswith(marker):
            name = name.removesuffix(marker)
            direction = "reversed"
            break
    return {"card": name, "position": role, "orientation": direction}


def observations(row):
    chart = row["chart"]
    if "recorded_draw" in chart:
        result = []
        for n, card in enumerate(chart["recorded_draw"], 1):
            require(card["order"] == n, "Position sequence differs")
            result.append({"card": card["name_as_reported"], "position": card["role"],
                           "orientation": card["orientation_reported"]})
        return result
    if "cards_left_to_right" in chart:
        return [parse_card(x, "主牌") for x in chart["cards_left_to_right"]]
    return [parse_card(x, "切牌") for x in chart.get("cut_cards", [])] + [
            parse_card(x, "主牌") for x in chart["cards"]]


def raw_chart(row):
    observed = observations(row)
    return {"原牌": [dict(序号=i, 牌位=card["position"], 牌名=card["card"], 朝向=card["orientation"])
                      for i, card in enumerate(observed, 1)],
            "说明": "原牌按记录顺序列出。unknown 为未标方向，upright 为明确正位，reversed 为明确逆位。"}


# Alias evidence comes from archived spellings and earlier reference tables.
ALIASES = {
    "allegrezza": "H05", "tristezza": "S01", "pensieri": "D06", "maritata": "D12", "vecchia": "S02",
    "omaggio": "D08", "donne maritate": "D12", "dds": "D03", "donna servizio": "D03",
    "imemeo": "C01", "fanciulla": "C12", "allegrezza nel cuore": "H05",
    "omaggio preziosi": "D08", "letterat": "H07", "consolazione": "C07",
    "ruota fortuna": "C05", "servo": "C11",
}


def lookup(name, direction="unknown"):
    token = sibilla.normalize(name)
    if token in ALIASES:
        data = dict(sibilla.lookup_observation(ALIASES[token], direction),
                    matched_alias=name, match="alias_lookup")
    else:
        data = sibilla.lookup_observation(name, direction)
    return extend(data)


def extend(observation):
    if observation["id"] is None:
        return dict(observation, alternatives=[extend(o) for o in observation["alternatives"]])
    return dict(observation, 延伸义=extensions()[observation["id"]])


def annotate(row):
    observed = observations(row)
    prior = row["reference"].get("observations")
    if prior is not None:
        require(len(prior) == len(observed), "Lost card in the reference")
        expanded = []
        for n, (label, original) in enumerate(zip(observed, prior, strict=True), 1):
            require(label["card"] == original["reported_card"] and original["index"] == n and
                    label["position"] == original["position"] and label["orientation"] == original["orientation"],
                    "Recorded source and position differ")
            require(original["match"] in ("reference_lookup", "edition_ambiguous"), "Unattested mapping")
            fresh = lookup(label["card"], label["orientation"])
            require(fresh["id"] == original["id"], "Card alias changed")
            expanded.append(dict(index=n, position=original["position"], reported_card=label["card"], **fresh))
    else:
        expanded = [dict(index=n, position=o["position"], reported_card=o["card"],
                         **lookup(o["card"], o["orientation"])) for n, o in enumerate(observed, 1)]
    placed = defaultdict(list)
    for card in expanded:
        placed[card["position"]].append(card["index"])
    usable = [card for card in expanded if card["id"] is not None]
    suits = Counter(c["suit_zh"] for c in usable)
    ranks = Counter(c["rank"] for c in usable)
    counts = Counter(c["id"] for c in usable)
    return {"参考版本": sibilla.EDITION, "逐张对照": expanded, "各组位置": dict(placed),
            "明确花色": dict(suits), "明确点数": dict(ranks),
            "版次或指代有歧义的序号": [c["index"] for c in expanded if c["id"] is None],
            "重复列牌": {k: v for k, v in counts.items() if v > 1},
            "说明": ("原帖未说明版本时，所列版本仅供对照。未标朝向只列常用义与一般延伸。"
                     "有歧义时列出可对应的各张牌，不把候选牌相加计数。切牌和主牌分别定位。")}


def views(row):
    chart = raw_chart(row)
    return {"native": dict(chart=chart, reference=annotate(row)),
            "cards_only": dict(chart=chart, reference={}),
            "question_only": dict(chart={}, reference={})}


def all_cases():
    content, checks = {}, {}
    for row in trial.read(HERE/"cases.json"):
        i = row["case_id"]
        require(i not in content and row["method"] == "vera_sibilla", "Repeated event or invalid method")
        material = views(row)["native"]
        content[i] = {"native": material}
        checks[i] = dict(recorded_method=row["method"], reference_sha256=trial.digest(material["reference"]))
    return content, checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("card")
    parser.add_argument("--orientation", choices=sibilla.ORIENTATIONS, default="unknown")
    args = parser.parse_args()
    print(json.dumps(lookup(args.card, args.orientation), ensure_ascii=False, indent=2))
