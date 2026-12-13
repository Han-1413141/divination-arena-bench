"""马赛牌名与牌序。马赛图像和现代开放读法单独维护。"""
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT=Path(__file__).resolve().parent
SOURCES=["DODAL_BNF","CONVER_MUSEUM","BENDOV_OPEN"]
MAJOR_SEMANTIC_KEYS={8:"11",11:"8"}
SUITS={"w":("杖","Bâtons","行动、施力、推进","直杖的交叉、间隔和中轴"),
       "c":("杯","Coupes","感受、容纳、往来","容器在各行的分布与中间空处"),
       "s":("剑","Épées","区分、判断、冲突","弧形剑的叠置、中心直剑或植物装饰"),
       "p":("钱币","Deniers","资源、物质、交换","圆形钱币的数量、成对结构和装饰间隔")}
PIPS={"1":"先看单一花色标志占据的位置与尺度。","2":"可从成对、对照或彼此呼应入手。","3":"可把新增的一项读为对原有一对的扩展或打断。",
      "4":"可从两对、四方或围合中观察结构。","5":"考虑多出的一项是否改变原有平衡。","6":"可以观察三对或两组之间如何呼应。",
      "7":"可考察成对部分与多出一项的关系。","8":"可考察重复、围合和对称是否趋于饱满。","9":"可考察成对排列中独立的一项及其位置。",
      "10":"可从数列的末端和画面密度理解积累或转换。"}
COURTS={"p":("侍从","Valet","接触、尝试、学习运用花色象征"),"n":("骑士","Cavalier","带着该花色移动、传递或付诸行动"),
        "q":("王后","Reine","维护、组织或审视这一花色所涉事务"),"k":("国王","Roi","决断、管理及承担相关责任")}
ROMAN={"I":1,"II":2,"III":3,"IIII":4,"IV":4,"V":5,"VI":6,"VII":7,"VIII":8,"VIIII":9,"IX":9,"X":10,
       "XI":11,"XII":12,"XIII":13,"XIIII":14,"XIV":14,"XV":15,"XVI":16,"XVII":17,"XVIII":18,"XVIIII":19,"XIX":19,"XX":20,"XXI":21}


def deck_family(deck):
    label=str(deck or "").casefold()
    if any(w in label for w in ("马赛","馬賽","marseille","marsella","marsyl")):return "marseille"
    if any(w in label for w in ("thoth","托特","透特","кроули")):return "thoth"
    if "golden dawn" in label:return "golden_dawn_named"
    if "pictorial key" in label:return "pictorial_key_named"
    if any(w in label for w in ("waite","韦特","韋特","史密斯")):return "rws"
    if not label or any(w in label for w in ("未注明","未标","未记","unknown")):return "unknown"
    return "other_named"


def _fold(text):
    return "".join(c for c in unicodedata.normalize("NFKD",str(text)).casefold() if c.isalnum())


@lru_cache(maxsize=1)
def major_table():
    out={}
    for line in (ROOT/"marseille_majors.tsv").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):continue
        number,zh,fr,image,theme,reading=line.split("|")
        n=None if number=="-" else int(number)
        key="0" if n is None else MAJOR_SEMANTIC_KEYS.get(n,str(n))
        out[key]=(n,zh,fr,image,theme,reading)
    return out


def resolve_number_or_french(raw, semantic):
    value=unicodedata.normalize("NFKC",str(raw)).strip()
    number_match=re.fullmatch(r"(?:第)?([0-9]{1,2}|[IVX]{1,6})(?:号大牌|号牌)?",value,re.I)
    if number_match:
        token=number_match[1]
        n=int(token) if token.isdigit() else ROMAN.get(token.upper())
        if n==0:return "0"
        if n is None or not 1<=n<=21:return None
        return MAJOR_SEMANTIC_KEYS.get(n,str(n))
    for key,(_,zh,fr,*_) in major_table().items():
        if _fold(value)==_fold(fr) or value==zh:return key
    return semantic


def explanation(key):
    if key in major_table():
        n,zh,fr,image,theme,interpretation=major_table()[key]
        return dict(card_category="大阿尔卡那",name_fr=fr,marseille_title_zh=zh,trump_number=n,
            printed_number_note="Le Mat 在本参考版无编号。" if n is None else "牌号依马赛通行历史图式。",
            image_basis=image,core_meaning=theme,extended_meaning=interpretation)
    family,rank=key[0],key[1:]
    zh,fr,theme,pattern=SUITS[family]
    if rank in PIPS:
        return dict(card_category="小阿尔卡那·点数牌",suit_zh=zh,suit_fr=fr,pip_value=int(rank),
              image_basis="马赛此花色可从"+pattern+"观察；具体纹样依实际版次。",core_meaning=theme,
              extended_meaning=PIPS[rank]+"将该数的排列同"+theme+"联系。")
    name,rank_fr,act=COURTS[rank]
    return dict(card_category="小阿尔卡那·宫廷牌",suit_zh=zh,suit_fr=fr,rank_zh=name,rank_fr=rank_fr,
                image_basis="观察持物、人物面向和与相邻牌之间的关系，细节须按具体印本。",
                core_meaning=act+"。",extended_meaning="可以把人物读作行动角色，再看同组牌是否支持将其指作具体的人。")

