"""Interpret recorded three-die observations without generating new throws."""
from __future__ import annotations

PLANET = {
    "太阳":"核心意图、主导与可见性",
    "月亮":"感受、安全需要与习惯反应",
    "水星":"讯息往来、思考与调度",
    "金星":"吸引、价值取向与协调",
    "火星":"主动出击、驱动力与冲突",
    "木星":"成长、机会与放大作用",
    "土星":"责任、节制、耐性与边界",
    "天王星":"突变、独立与突破惯例",
    "海王星":"想象、共感与边界模糊",
    "冥王星":"强大压力、控制与深层转变",
    "北交点":"待发展的方向与陌生经验",
    "南交点":"熟悉的模式、积累与惯性",
}

SIGN = {
    "白羊座":"迅速发起、直接争取",
    "金牛座":"稳定、耐久、重实际",
    "双子座":"多变、灵活、善于交换信息",
    "巨蟹座":"重保护、敏感、依赖熟悉环境",
    "狮子座":"展示、投入与自信",
    "处女座":"细致、调整与讲究秩序",
    "天秤座":"比较、平衡与配合",
    "天蝎座":"专注、隐藏与深入",
    "射手座":"探索、向外拓展与冒险",
    "摩羯座":"有节制、按目标逐步推进",
    "水瓶座":"重独立、同伴与非常规路径",
    "双鱼座":"顺应、感受与想象",
}

HOUSE = {
    1:"自我与外在表现", 2:"价值与自身资源", 3:"交流、周围环境与短途移动",
    4:"根基、家与归属", 5:"游戏、创作与表现", 6:"日常事务、服务与训练",
    7:"一对一关系、合作与对手", 8:"共享资源、危机与转化", 9:"远行、视野与信念",
    10:"成就、名次与公众形象", 11:"群体、盟友与期待", 12:"隐蔽、独处与未察觉因素",
}

def sign_traits(sign):
    i = tuple(SIGN).index(sign)
    return {"方式":SIGN[sign], "元素":"火土风水"[i%4], "模式":("开创","固定","变动")[i%3]}


def check(throw):
    if not isinstance(throw,list) or len(throw)!=3:
        raise ValueError("Three recorded faces required")
    body,sign,house=throw
    if body not in PLANET or sign not in SIGN or type(house)!=int or house not in HOUSE:
        raise ValueError("Unknown face")


def guide(throws):
    material=list(throws)
    for throw in material:
        check(throw)
    if not material:
        raise ValueError("No observed throw")
    return {
        "三个骰面依次是":["天体或交点，表示作用","星座，表示方式","宫位，表示领域"],
        "天体与交点":{k:v for k,v in PLANET.items() if any(t[0]==k for t in material)},
        "星座":{k:sign_traits(k) for k in SIGN if any(t[1]==k for t in material)},
        "宫位":{str(k):v for k,v in HOUSE.items() if any(t[2]==k for t in material)},
    }


def shared(left,right):
    """Compare faces, and separately report sign element and modality. No weights."""
    check(left)
    check(right)
    result = [name for i,name in enumerate(("天体或交点","星座","宫位")) if left[i]==right[i]]
    a,b=sign_traits(left[1]),sign_traits(right[1])
    if left[1]!=right[1]:
        result.extend(k for k in ("元素","模式") if a[k]==b[k])
    return result
