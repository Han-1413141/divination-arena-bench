"""Supply the recorded hand and independently sourced playing-card references."""
from collections import Counter
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))

from field_round17.exam import trial
from field_round30.reference import french29 as glossary

require=trial.require
VIEWS=("native","kapherus","hedge","draw_only","question_only")
SCHOOLS=("Kapherus","Hedge")


def evidence(chart):
    native=glossary.assist(chart)
    draw=chart["recorded_draw"]
    require([x["order"] for x in draw]==list(range(1,len(draw)+1)),"Non-consecutive order")
    for raw,card in zip(draw,native["cards"],strict=True):
        require(all(raw[k]==card[k] for k in ("order","role","name_as_reported","card_zh",
                 "orientation_reported","facing_zh")),"Record was changed")
    require(not any(k.startswith("M.") for k in native["sources"]),"Excluded same-thread gloss")
    return native


def basic(chart):
    result=evidence(chart)
    counts=Counter(x["rank"] for x in result["cards"])
    return dict(原牌号=[x["card_zh"] for x in result["cards"]],
                颜色=dict(Counter(x["color_zh"] for x in result["cards"])),
                花色=dict(Counter(x["suit_zh"] for x in result["cards"])),
                相同点数={k:v for k,v in counts.items() if v>1},
                位置分段=result["role_runs"],
                方向次数=dict(Counter(x["orientation_zh"] for x in result["cards"])))


def comparison(chart,system):
    # Use only the original identities, directions and group boundaries.
    alternate=glossary.assist(dict(chart,reading_system=system))
    rows=[]
    for card in alternate["cards"]:
        m,=card["meanings"]
        entry=dict(序号=card["order"],牌=card["card_zh"],常用义=m["common_zh"],延伸义=m["extended_zh"])
        if card["orientation_reported"]=="reversed":
            # Keep the reversal explicit. Non-directional associations are not reversal meanings.
            code=card["name_as_reported"].removesuffix("R")
            general=glossary.TABLES[system][code]
            entry["不分方向时的牌面主题"]=general[0]
            entry["牌面延伸联想"]=general[1]
            entry["原方向"]="逆位，未核实单独的逆位义。"
        rows.append(entry)
    return dict(表名=system,单牌=rows,读法=alternate["rules"])


def views(row):
    chart=row["chart"]
    data=evidence(chart)
    summaries=basic(chart)
    guides={s:comparison(chart,s) for s in SCHOOLS}
    main=dict(牌面统计=summaries,原记体系可查资料=data,另表对照=list(guides.values()),
              说明="对照表用于辅助认识同一副牌，不表示原作者采用了这些读法。"
              "以原始分组、人物朝向和位置说明为准。未注明方向不推定为正位。")
    result=dict(native=dict(chart=chart,reference=main))
    for label,guide in guides.items():
        result[label.lower()]=dict(chart=chart,reference=dict(牌面统计=summaries,指定对照表=guide,
                    说明="仅查指定的对照表，保留原牌名、原始顺序、方向与分组。这是同一手牌的独立对照。"))
    result["draw_only"]=dict(chart=chart,reference={})
    result["question_only"]=dict(chart={},reference={})
    require(tuple(result)==VIEWS,"Unexpected views")
    return result


def all_cases():
    cases,checks={},{}
    for row in trial.read(HERE/"cases.json"):
        case=row["case_id"]
        require(case not in cases and row["method"]=="french_cartomancy","Wrong case")
        cases[case]=views(row)
        cards=cases[case]["native"]["reference"]["原记体系可查资料"]["cards"]
        checks[case]=dict(cards=len(cards),with_own_reference=sum(
            any(x["common_zh"] is not None for x in c["meanings"]) for c in cards),
            with_all_own_references=sum(all(x["common_zh"] is not None for x in c["meanings"]) for c in cards))
    return cases,checks
