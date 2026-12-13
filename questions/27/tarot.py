"""只按牌名和标注方向查询通用牌义。"""
from functools import cache
from pathlib import Path
from unicodedata import normalize

_ROOT = Path(__file__).resolve().parent
_MAJOR = (
    "The Fool|The Magician|The High Priestess|The Empress|The Emperor|"
    "The Hierophant|The Lovers|The Chariot|Strength|The Hermit|Wheel of Fortune|"
    "Justice|The Hanged Man|Death|Temperance|The Devil|The Tower|The Star|"
    "The Moon|The Sun|Judgement|The World"
).split("|")
_MAJOR_ALIASES = {
    "0": ("愚者", "傻瓜"), "1": ("魔法师", "魔法師", "魔術師"),
    "2": ("女教主", "女教皇", "女司祭"), "3": ("女皇", "皇后（原答标II）"),
    "5": ("教宗", "大祭司"), "6": ("戀人", "爱人", "情人"), "7": ("戰車",),
    "8": ("力",), "9": ("隐士", "隱士", "隱者"),
    "10": ("命运轮", "轮盘", "命運之輪"), "11": ("正義", "正义（原答标IX）"),
    "12": ("吊人", "倒悬人", "倒懸人", "吊挂人"), "14": ("節制",),
    "15": ("惡魔", "魔鬼"), "16": ("塔",), "17": ("星",),
    "18": ("月",), "20": ("审判牌", "審判", "Judgment", "The Last Judgment"),
}
_SUITS = {
    "w": ("Wands", ("权杖", "權杖", "杖", "棒")),
    "c": ("Cups", ("圣杯", "聖杯", "圣盃", "聖盃", "杯")),
    "s": ("Swords", ("宝剑", "寶劍", "剑", "劍")),
    "p": ("Pentacles", ("星币", "星幣", "金币", "金幣", "钱币", "錢幣", "五角星", "圆盘", "圓盤")),
}
_RANK_CODES = "1 2 3 4 5 6 7 8 9 10 p n q k".split()
_RANKS_EN = "Ace Two Three Four Five Six Seven Eight Nine Ten Page Knight Queen King".split()
_RANKS_ZH = (
    ("王牌", "一", "首牌", "A", "Ace", "1", "幺"),
    *((char, str(index)) for index, char in enumerate("二三四五六七八九十", 2)),
    ("侍从", "侍從", "侍者", "侍卫", "侍衛", "随从", "侍童", "侍僮"),
    ("骑士", "騎士"), ("王后", "皇后", "女王"), ("国王", "國王", "王"),
)
_DIRECTIONS = ("upright", "reversed")


def _norm(name):
    return "".join(normalize("NFKC", name).casefold().split())


def _rows(filename, fields):
    table = {}
    for line in (_ROOT / filename).read_text(encoding="utf-8-sig").splitlines():
        if not line or line.startswith("#"):
            continue
        key, *values = line.split("|")
        if key in table or len(values) != fields or not all(v.strip() for v in values):
            raise ValueError(f"{filename} 中牌项重复或字段不全")
        table[key] = values
    return table


@cache
def _inventory():
    base = _rows("tarot_zh.tsv", 4)
    extended = _rows("tarot_extended.tsv", 2)
    expected = {str(i) for i in range(22)} | {
        suit + rank for suit in _SUITS for rank in _RANK_CODES
    }
    if set(base) != expected or set(extended) != expected:
        raise ValueError("牌表须包含 22 张大阿尔卡那和 56 张小阿尔卡那")
    names = {}
    cards = {}
    for key, (zh, upright, reversed_text, _) in base.items():
        aliases = {zh}
        if key.isdigit():
            number = int(key)
            en = _MAJOR[number]
            aliases.update(_MAJOR_ALIASES.get(key, ()))
            aliases.add(en.removeprefix("The "))
            attrs = {"category": "大阿尔卡那", "number": number}
        else:
            suit_en, suits = _SUITS[key[0]]
            index = _RANK_CODES.index(key[1:])
            ranks = _RANKS_ZH[index]
            en = _RANKS_EN[index] + " of " + suit_en
            aliases.update(suit + rank for suit in suits for rank in ranks)
            attrs = {"category": "小阿尔卡那", "suit": suits[0], "rank": ranks[0]}
            if index < 10:
                attrs["number"] = index + 1
        aliases.add(en)
        for alias in aliases:
            if names.setdefault(_norm(alias), key) != key:
                raise ValueError(f"重名牌项 {alias}")
        attrs.update(name_zh=zh, name_en=en)
        cards[key] = (attrs, (upright, reversed_text), extended[key])
    return names, cards


def lookup(name: str, orientation: str = "unmarked") -> dict:
    """未标方向时并列两种释义。牌名或方向无效时抛出 ValueError。"""
    if orientation not in ("unmarked", *_DIRECTIONS):
        raise ValueError("方向须为 unmarked、upright 或 reversed")
    names, cards = _inventory()
    if not isinstance(name, str) or (key := names.get(_norm(name))) is None:
        raise ValueError("无法识别塔罗牌名")
    attrs, basic, extended = cards[key]
    meanings = {
        direction: {"basic": basic[index], "extended": extended[index]}
        for index, direction in enumerate(_DIRECTIONS)
        if orientation in ("unmarked", direction)
    }
    return {**attrs, "orientation": orientation, "meanings": meanings}
