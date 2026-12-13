"""Only the reported draw and deterministic reference data enter a trial."""
from pathlib import Path
import sys
from functools import lru_cache

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT))
from field_round17.exam import trial
from field_round24.plates24 import assist as italian
from field_round25 import lots, shenshu
from field_round16.geomancy.rebuild_charts import FIGURES, make_shield

require=trial.require


@lru_cache(maxsize=1)
def characters():
    return trial.read(HERE/"characters.json")


FIGURES_ZH = {
    "Via": ("道路","往来、移动，形势变化"),
    "Populus": ("人群","环境、群体，顺应外部因素"),
    "Fortuna Major": ("大吉","内部实力、持久的支持"),
    "Fortuna Minor": ("小吉","外界助力、较短的机会"),
    "Acquisitio": ("获得","收取、积累，向内汇集"),
    "Amissio": ("失去","放手、消耗，向外流动"),
    "Laetitia": ("喜悦","上扬、振作，情绪高涨"),
    "Tristitia": ("忧愁","下沉、负担，安定不动"),
    "Puer": ("少年","主动、急促，也可指争执"),
    "Puella": ("少女","协调、吸引，也可指妥协"),
    "Albus": ("白","澄明、思虑，冷静判断"),
    "Rubeus": ("红","强烈欲望、激动，局势动荡"),
    "Conjunctio": ("结合","相会、交换，事物交接"),
    "Carcer": ("囚禁","约束、边界，封存或延迟"),
    "Caput Draconis": ("龙首","入口、开端，新的连接"),
    "Cauda Draconis": ("龙尾","出口、终结，分离或清除"),
}


def shield(row):
    chart=row["chart"]
    observed=chart["shield"]
    inputs=chart["input"]["four_mothers_in_cast_order"]
    marks=make_shield([v["marks"] for v in inputs])
    require(len(observed) in (15,16) and set(FIGURES.values())==set(FIGURES_ZH),"Invalid figure count")
    require(all(v["figure"]==FIGURES[v["marks"]] for v in inputs),"Incorrect mother")
    used={}
    for n, position in enumerate(observed,1):
        value=marks[n-1]
        name=FIGURES[value]
        require(position["position"]==n and value==position["marks"] and name==position["figure"],
                "Cannot reproduce source shield")
        zh, meaning=FIGURES_ZH[name]
        used.setdefault(name,dict(图名=zh,常见含义=meaning,点形=value,所在位次=[]))["所在位次"].append(n)
    return dict(读图=row["reference"],图形对照=used,
                辅助说明="自上而下依火、风、水、土读四行，1 为单点，2 为双点。按原文保留十五或十六位。")


def assist(row):
    method=row["method"]
    chart=row["chart"]
    if method=="vera_sibilla":
        return italian(row)
    if method=="is.raml":
        return shield(row)
    if method=="wordtell":
        glyph=chart["原字"]
        record=characters()[glyph]
        require(len(glyph)==1 and record["部件"] and record["部首"],"Missing character")
        clean={k:v for k,v in record.items() if k!="来源"}
        return dict(row["reference"],字形资料=dict(原字=glyph,码位=f"U+{ord(glyph):04X}",**clean))
    if method=="omikuji":
        require(chart["section"]=="失物" and chart["sense_zh"],"Missing section")
        return dict(范围=row["reference"],栏目="失物",栏目义="遗失的物品及其去向。")
    if method in shenshu.NAMES:
        lot,=chart["lots"]
        bound=shenshu.recorded(method,lot)
        return dict(lots.annotate(chart["lots"],row["reference"]),所据条目=bound)
    require(method=="lot_oracle","Unhandled system")
    return lots.annotate(chart["lots"],row["reference"])


def all_cases():
    rows=trial.read(HERE/"cases.json")
    views,checks={},{}
    for row in rows:
        case=row["case_id"]
        require(case not in views,"Repeated item")
        ref=assist(row)
        views[case]={"native":dict(chart=row["chart"],reference=ref)}
        checks[case]=dict(recorded_method=row["method"],reference_sha256=trial.digest(ref))
    return views,checks
