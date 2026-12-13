"""Deck-specific lookup for the Crowley–Harris Thoth Tarot."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
import unicodedata

from .marseille import ROMAN

SOURCE_IDS = ("THOTH_BOOK", "THOTH_PUBLISHER")
DECK_NOTE = "依托特牌的原名、元素与星座归属查阅。保留所记正逆和出牌顺序，延伸义仅提供观察方向。"
SUITS = {
    "w": ("Wands", "权杖", "Fire", (0, 4, 8)),
    "c": ("Cups", "圣杯", "Water", (3, 7, 11)),
    "s": ("Swords", "宝剑", "Air", (6, 10, 2)),
    "d": ("Disks", "圆盘", "Earth", (9, 1, 5)),
}
SIGNS = ("Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces")
PLANETS_FROM_ARIES = ("Mars", "Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter")
RANKS = ("Ace", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten")
COURTS = {"k": ("Knight", "Fire"), "q": ("Queen", "Water"), "pr": ("Prince", "Air"), "ps": ("Princess", "Earth")}


def normalize(value):
    text = unicodedata.normalize("NFKC", value).casefold().replace("æ", "ae")
    return "".join(character for character in text if character.isalnum())


def decan(suit, rank):
    _, _, _, signs = SUITS[suit]
    sign = signs[(rank - 2) // 3]
    part = (rank - 2) % 3
    return {"sign": SIGNS[sign], "decan": part + 1, "sign_start_deg": part * 10,
            "sign_end_deg": (part + 1) * 10, "ruler": PLANETS_FROM_ARIES[(sign * 3 + part) % 7]}


def reference(key, chinese, title, major_symbol, core, extended):
    card = {"key": key, "name_zh": chinese, "printed_title_en": title,
            "core_meaning": core, "extended_meaning": extended}
    aliases = [key, chinese, title]
    if key.isdigit():
        number = int(key)
        card.update(name_en=title, trump_number=number, card_category="大阿尔卡那", correspondence=major_symbol)
        aliases.extend([title.removeprefix("The "), f"{number}号大牌"])
        aliases.extend(label for label, value in ROMAN.items() if value == number)
    else:
        suit, rank = key[0], key[1:]
        english, chinese_suit, suit_element, _ = SUITS[suit]
        card.update(suit=english, suit_element=suit_element)
        if rank.isdigit():
            number = int(rank)
            card.update(name_en=f"{RANKS[number - 1]} of {english}", rank=number, card_category="小阿尔卡那·点数牌")
            if number > 1:
                card["decan"] = decan(suit, number)
            aliases.extend([f"{number} of {english}", f"{chinese_suit}{number}"])
        else:
            name, rank_element = COURTS[rank]
            card.update(name_en=f"{name} of {english}", rank=name, rank_element=rank_element,
                        card_category="小阿尔卡那·宫廷牌")
        aliases.append(card["name_en"])
        if suit == "d":
            aliases.extend([chinese.replace("圆盘","星币"), chinese.replace("圆盘","钱币"),
                            card["name_en"].replace("Disks", "Discs")])
    return card, aliases


@lru_cache(maxsize=1)
def catalog():
    path = Path(__file__).with_name("thoth_zh.tsv")
    deck = {}
    aliases = {}
    for line in path.read_text("utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        key, chinese, title, major_symbol, core, extended = line.split("|")
        if key in deck:
            raise ValueError(f"Duplicate Thoth card key: {key}")
        card, names = reference(key, chinese, title, major_symbol, core, extended)
        deck[key] = card
        for name in names:
            normalized = normalize(name)
            prior = aliases.setdefault(normalized, key)
            if prior != key:
                raise ValueError(f"Thoth name maps to two cards: {name}")
    expected = {str(i) for i in range(22)} | {
        f"{suit}{rank}" for suit in SUITS for rank in (*range(1, 11), *COURTS)
    }
    if deck.keys() != expected:
        raise ValueError("The Thoth deck must contain all 78 canonical cards")
    return deck, aliases


def lookup(raw):
    deck, aliases = catalog()
    key = aliases.get(normalize(raw))
    if key is None:
        return None
    card = dict(deck[key])
    if "decan" in card:
        card["decan"] = dict(card["decan"])
    card["source_ids"] = list(SOURCE_IDS)
    return card


def list_cards():
    return [entry["name_zh"] for entry in catalog()[0].values()]
