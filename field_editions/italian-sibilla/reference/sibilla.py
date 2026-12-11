"""Offline reference for Masenghini 0027 and explicitly identified Vera Sibilla spreads."""
import argparse
from collections import Counter
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
import unicodedata

EDITION = "Masenghini-0027"
ORIENTATIONS = ("upright", "reversed", "unknown")
SUITS = {"cuori":"H", "quadri":"D", "fiori":"C", "picche":"S"}
ITALIAN_RANKS = dict(zip(
    "asso due tre quattro cinque sei sette otto nove dieci fante regina re".split(),
    range(1, 14),
))
ITALIAN_RANKS.update({"donna":12, "dama":12})
CARDS_PATH = Path(__file__).with_name("cards.json")


def normalize(value):
    text = unicodedata.normalize("NFKD", value.casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[’‘']", " ", text)
    return " ".join(text.split())


def without_article(text):
    return re.sub(r"^(l|la|le|il|i|lo|gli) ", "", text)


@lru_cache(maxsize=1)
def _catalog():
    payload = json.loads(CARDS_PATH.read_text(encoding="utf-8"))
    if payload["reference_edition"] != EDITION:
        raise ValueError("Unexpected reference edition")
    cards = {}
    aliases = {}
    for card in payload["cards"]:
        key = card["id"]
        if key in cards:
            raise ValueError(f"Duplicate card ID: {key}")
        cards[key] = card
        for label in [card["title_it"], card["title_zh"], *card["aliases_it"]]:
            alias = without_article(normalize(label))
            if alias in aliases and aliases[alias] != key:
                raise ValueError(f"Ambiguous label in reference: {label}")
            aliases[alias] = key
    if Counter(card["suit"] for card in cards.values()) != {s:13 for s in SUITS}:
        raise ValueError("Expected four complete suits")
    return cards, aliases


def _key(token):
    if not isinstance(token, str) or not token.strip():
        raise ValueError("Supply an Italian card title or an explicit suit and rank")
    cards, aliases = _catalog()
    term = normalize(token)
    if term.upper() in cards:
        return term.upper()
    pair = re.fullmatch(r"([0-9]+|[a-z]+) (?:di )?(cuori|quadri|picche|fiori)", term)
    if pair:
        rank = int(pair[1]) if pair[1].isdigit() else ITALIAN_RANKS.get(pair[1])
        if rank is None or not 1 <= rank <= 13:
            raise ValueError("Invalid rank for Vera Sibilla")
        return f"{SUITS[pair[2]]}{rank:02}"
    term = without_article(term)
    if term not in aliases:
        raise ValueError(f"Unrecognized Masenghini card: {token}")
    return aliases[term]


def lookup(name, orientation="unknown"):
    """Never infer an orientation. A missing direction gets a general sense only."""
    if orientation not in ORIENTATIONS:
        raise ValueError("Specify upright, reversed or unknown")
    card = _catalog()[0][_key(name)]
    return {
        "id":card["id"], "suit":card["suit"], "rank":card["rank"],
        "suit_zh":card["suit_zh"], "title_it":card["title_it"],
        "title_zh":card["title_zh"], "common_zh":card["common_zh"],
        "reference_face_note_zh":card.get("selected_face_note_zh"),
        "orientation":orientation,
        "directional_gloss_zh":card["reverse_example_zh"] if orientation == "reversed" else None,
        "directional_school":"Il Crogiuolo (2026)" if orientation == "reversed" else None,
    }


def lookup_observation(name, orientation="unknown", *, source_edition="unspecified"):
    """Map an original label to the reference while preserving documented edition conflicts."""
    if source_edition not in (EDITION, "unspecified"):
        raise ValueError("Unsupported source edition")
    base = lookup(name, orientation)
    token = without_article(normalize(name))
    alternative = None
    if source_edition == "unspecified":
        if token == "amante":
            alternative = ["H11","H12"]
        elif base["id"] in {"D03","D08"} and re.fullmatch(r"(?:[0-9]+|tre|otto) (?:di )?quadri",token):
            alternative = ["D03","D08"]
    if alternative:
        return {"id":None,"match":"edition_ambiguous","orientation":orientation,
                "alternatives":[lookup(card_id,orientation) for card_id in alternative]}
    return {"match":"reference_lookup",**base}


def spread(observations, *, edition=EDITION, source_edition="unspecified", allow_repetition=False):
    """Return only the observed cards in their supplied order; no draws or predictions."""
    if edition != EDITION:
        raise ValueError("Select an independently verified edition before using these mappings")
    if not isinstance(observations, list) or not observations:
        raise ValueError("Supply a nonempty list of recorded cards")
    result = []
    seen = set()
    for number, item in enumerate(observations, start=1):
        if isinstance(item, str):
            item = {"card":item}
        if not isinstance(item, dict) or "card" not in item or set(item) - {"card","orientation","position"}:
            raise ValueError(f"Invalid fields at position {number}")
        evidence = lookup_observation(item["card"], item.get("orientation","unknown"), source_edition=source_edition)
        if evidence["id"] is not None and evidence["id"] in seen and not allow_repetition:
            raise ValueError("Same card twice in one spread: specify separate draws or allow documented replacement")
        seen.add(evidence["id"])
        role = item.get("position")
        if role is not None and not isinstance(role, str):
            raise ValueError("Position label must be text")
        result.append({"index":number,"position":role,"reported_card":item["card"],**evidence})
    return {"reference_edition":edition,"reported_source_edition":source_edition,"observations":result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command",required=True)
    command.add_parser("list",help="List the reference catalogue")
    show = command.add_parser("lookup",help="Expand one reported card")
    show.add_argument("card")
    show.add_argument("--orientation",choices=ORIENTATIONS,default="unknown")
    order = command.add_parser("spread",help="Read a JSON array from stdin")
    order.add_argument("--source-edition", choices=("unspecified",EDITION), default="unspecified")
    order.add_argument("--allow-repetition",action="store_true",help="Only for documented repeated draws")
    args = parser.parse_args()
    try:
        if args.command == "list":
            result = {"reference_edition":EDITION,"cards":list(_catalog()[0].values())}
        elif args.command == "lookup":
            result = lookup(args.card, args.orientation)
        else:
            result = spread(json.loads(sys.stdin.read().lstrip("\ufeff")), allow_repetition=args.allow_repetition, source_edition=args.source_edition)
    except (ValueError, TypeError) as exc:
        parser.exit(2, str(exc)+"\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
