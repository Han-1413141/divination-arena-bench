"""Per-position lookup of recorded objects. Only source attestations and fixed lexical information."""
import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from method_support.world_charts import runes, ELDER


@lru_cache(maxsize=1)
def readings():
    cards = json.loads((HERE/"rezy_reference/lexicon.json").read_bytes())["cards"]
    if sorted(r["number"] for r in cards)!=list(range(1,41)):
        raise ValueError("Wrong numbered deck")
    index={}
    for row in cards:
        fields={k:v for k,v in row.items() if k not in ("aliases","source_url")}
        for key in [row["name_ru"],*row["aliases"],str(row["number"])]:
            previous=index.setdefault(key.casefold(),fields)
            if previous!=fields:
                raise ValueError("Ambiguous transliteration")
    other=json.loads((HERE/"cardlook/lookup.json").read_bytes())
    return index,other


def lookup(system,name,orientation="unmarked"):
    if orientation not in ("upright","reversed","unmarked"):
        raise ValueError("Unsupported orientation")
    if system=="elder_futhark":
        entry=runes("runes",{"draws":[dict(name=name,orientation=orientation)]})["draws"][0]
        return dict(entry,释义范围="符名和古英语符文诗的平行意象。方向照录，未规定统一逆位断语。")
    index,other=readings()
    if system=="slavic_rezy":
        row=index.get(str(name).casefold())
        if not row:
            raise ValueError("Unknown sign")
        return dict(row,orientation=orientation,说明="简答和可能性是出版方占测表的传统用语，不是本案反馈或统计概率。")
    if name not in other.get(system,{}):
        raise ValueError("No entry in this name list")
    item=other[system][name]
    return dict(原名=name,朝向=orientation,中文=item["zh"],对照=item["alias"],核心=item["core"],
                联想=item["extension"],依据范围=item["evidence"])


def spread(chart):
    result=[]
    for position,marks in zip(chart["positions"],chart["orientation"],strict=True):
        label,*draws=position
        if not draws:
            raise ValueError("Empty position")
        result.append(dict(位置=label,顺序资料=[lookup(chart["system"],name,direction)
                         for name,direction in zip(draws,marks,strict=True)]))
    if not result:
        raise ValueError("Missing positions")
    return dict(逐位资料=result,朝向说明="unmarked 表示未标明，reversed 表示逆位。只采用实际列出的方向和顺序。")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("system",choices=("elder_futhark","slavic_rezy","symbolon","gypsy_tarot","gypsy_oracle","kipper"))
    cli.add_argument("name")
    cli.add_argument("--orientation",default="unmarked")
    args=cli.parse_args()
    print(json.dumps(lookup(args.system,args.name,args.orientation),ensure_ascii=False,indent=2))
