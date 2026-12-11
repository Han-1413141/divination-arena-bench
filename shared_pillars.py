"""按原盘的年月日时四柱给出十神。本工具不推定原盘是出生盘。"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent
STEMS="甲乙丙丁戊己庚辛壬癸"
BRANCHES="子丑寅卯辰巳午未申酉戌亥"
HIDDEN=dict(zip(BRANCHES,("癸","己癸辛","甲丙戊","乙","戊乙癸","丙庚戊","丁己","己丁乙","庚壬戊","辛","戊辛丁","壬甲")))
RELATIONS=(("比肩","劫财"),("食神","伤官"),("偏财","正财"),("七杀","正官"),("偏印","正印"))
FIELDS=("year","month","day","hour")
def ten_god(day_stem,other):
    if day_stem not in list(STEMS) or other not in list(STEMS):
        raise ValueError("需要两个天干")
    a,b=STEMS.index(day_stem), STEMS.index(other)
    return RELATIONS[((b//2)-(a//2))%5][(b-a)%2]
def build(pillars,role):
    if role not in ("divination_time","birth_time","event_time","reference_chart_time"):
        raise ValueError("须声明四柱取自起卦、出生、事件或参考局时间")
    if len(pillars)!=4:
        raise ValueError("需要有出处的年月日时四柱")
    for pillar in pillars:
        if len(pillar)!=2 or pillar[0] not in STEMS or pillar[1] not in BRANCHES or STEMS.index(pillar[0])%2!=BRANCHES.index(pillar[1])%2:
            raise ValueError("干支无效")
    dm=pillars[2][0]
    return {"basis":role, "day_stem":dm, "rule":"ten_gods_relative_to_day_stem_v1", "pillars":[
        {"position":position,"ganzhi":pillar,"stem":pillar[0],"branch":pillar[1],
         "stem_relation":ten_god(dm,pillar[0]),"hidden_stems":[{"stem":s,"relation":ten_god(dm,s)} for s in HIDDEN[pillar[1]]]}
        for position,pillar in zip(FIELDS,pillars)]}
def recorded(doc):
    if doc["method"]=="liuyao":
        ch=doc["chart"];board=ch[0]["chart"] if isinstance(ch,list) else ch
        v=board["input"];return [v[k] for k in ("year","month_ganzhi","day_ganzhi","hour")]
    if doc["method"]=="qimen":
        return doc["chart"].get("calendar_ganzhi") or doc["chart"].get("calendar",{}).get("year_month_day_hour",[])
    raise ValueError("该分卷没有登记四柱来源")
def cases():
    for filename in ("editions.json", "supplements.json"):
        registry = json.loads((ROOT / filename).read_bytes())
        for edition in registry["editions"]:
            source = ROOT / edition["root"]
            manifest = json.loads((source / "manifest.json").read_bytes())
            for row in manifest["cases"]:
                if filename == "editions.json" or row["method"] in ("liuyao", "qimen"):
                    yield source, row
def by_id(case):
    for src,row in cases():
        if row["id"]==case:
            raw=(src/row["path"]).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=row["sha256"]:raise ValueError("来源摘要变化")
            doc=json.loads(raw)
            return {"event_id":case,"source_sha256":row["sha256"],"chart":build(recorded(doc),("event_time" if case=="LC10" else "reference_chart_time" if doc["method"]=="qimen" else "divination_time"))}
    raise ValueError("没有此案")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--case",required=True)
    print(json.dumps(by_id(p.parse_args().case),ensure_ascii=False,indent=2))
