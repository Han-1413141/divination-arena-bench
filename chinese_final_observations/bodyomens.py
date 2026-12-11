"""据《玉匣记》固定录本及阮元本《毛诗注疏》整理的身体征兆条目。"""
from datetime import datetime
from re import fullmatch

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
EDITION = "yuxia_2637999"
MAOSHI = "maoshi_ruan_zhengjian"
# 收录古书的分类关系。用现代汉语分项自编，没有把条目所说之事记成发生事实。
SINGLE = {
    "喷嚏": ("遇善人，共进酒食","女子一语读法存疑，有客请托","与女子相逢，有酒食","财喜、客至，末语断句存疑","宴饮，吉","有人来求财，有喜","酒宴，来者称谓存疑","相聚饮食","梦中受惊，宴饮不利","女子来询问或请求","女子有相会和好之意","虚惊后转吉"),
    "耳热": ("僧道来商议","有喜事","相聚宴饮","远客相见","得财、通达","财物损失","有喜事","客来请托","宴饮作乐","女子到来，涉及婚姻","争执诉讼","言语争论"),
    "面热": ("喜事、得财","忧烦","客来聚会","宴饮，外人前来","相逢有喜，前半语有疑","有人来见，事急","亲人相见同坐","争讼与是非","与高人会面","高人来见","酒食自至","诉讼和不安"),
    "肉颤": ("尊长来到","吉庆临身","凶事转吉","得财","有凶事","宾友见面","忧疑，本人无碍","有喜事","口舌可解","因财招祸","远人归来","喜庆"),
    "心惊": ("女子带来喜事","有坏事上门","来客与酒食","外客与酒食","成名而喜","女子思念，有喜","酒食自至","女子挂念","喜事来临","收到喜讯","贵人将至","恶人出现"),
}
SIDED = {
    "耳鸣": (
        ("友人挂念","财物损失"),("言语纠纷","诉讼"),("失财","心急"),("遇坎坷","客人来"),
        ("远行","客人来"),("凶事","大吉"),("远方有信","亲人来"),("有饮食","有人来"),
        ("有行人","大吉"),("失财","大吉"),("宴饮","客人来"),("大吉","酒食")),
    "眼跳": (
        (None,"酒食"),("忧疑","有人悲伤"),("远人来","喜事"),("贵人来","平安"),
        ("客人来","受损"),("酒食","凶事"),("饮食","凶事"),("吉庆","小喜"),
        ("财利","女子挂念"),("来客","亲人来"),("宴饮","聚财"),("有客人","官事")),
}
PARTS = {"喷嚏":"鼻","耳热":"耳","面热":"面","肉颤":"肌肉（原节不分部位）","心惊":"心惊（原书用语）","眼跳":"眼","耳鸣":"耳"}
# 波及实义的缺讹分别标注，不在这一版本里静默替字。表内“在”“有”依前后成对位置认侧。
NOTES = {
    ("眼跳","子","左"):"该录本作「責人」。词义未定，本条留空。",
    ("眼跳","丑","左"):"该录本首字作「在」，由左右栏次归左。",
    ("眼跳","卯","右"):"该录本本应标侧处作「有」，按对列位置归右。",
    ("眼跳","亥","右"):"该录本本应标侧处作「有」，按对列位置归右。",
    ("喷嚏","丑",None):"该录本前半作「女人默息」，未订作思念。",
    ("喷嚏","卯",None):"该录本文句有断裂，仅列可辨的财喜与来客。",
    ("喷嚏","午",None):"该录本作「各旅」，保留称谓存疑。",
    ("面热","辰",None):"该录本作「远务」，未断定所指。",
}

def _clock(value):
    if not isinstance(value,str) or not fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d{1,6})?)?([+-]\d{2}:\d{2}|Z)",value):
        raise ValueError("须给当地带 UTC 时差的 ISO 日期时间")
    dt = datetime.fromisoformat(value.replace("Z","+00:00"))
    return BRANCHES[((dt.hour+1)//2)%12]

def build(method, inputs):
    if method != "cn.bodyomens" or type(inputs) is not dict:
        raise ValueError("仅收身体征兆的事前输入")
    allowed = {"edition","sign","side","hour_branch","civil_datetime"}
    if not {"edition","sign"} <= inputs.keys() or set(inputs)-allowed:
        raise ValueError("仅接收版别、征兆、原记侧别与时刻")
    edition = inputs["edition"]
    sign = inputs["sign"]
    if type(edition) is not str or edition not in (EDITION,MAOSHI):
        raise ValueError("未知版本")
    if type(sign) is not str or sign not in PARTS or (edition==MAOSHI and sign!="喷嚏"):
        raise ValueError("该版本无此征兆")
    if "hour_branch" in inputs and "civil_datetime" in inputs:
        raise ValueError("原记时支与钟时只选一种")
    side = inputs.get("side")
    if side is not None and (type(side) is not str or side not in ("左","右","双侧")):
        raise ValueError("侧别可记左、右、双侧或未知 null")
    if sign not in SIDED and side is not None:
        raise ValueError("该项不据侧别，不接收侧别参数")
    hour = inputs.get("hour_branch")
    clock = inputs.get("civil_datetime")
    if "civil_datetime" in inputs:
        hour = _clock(clock)
        basis = "记录所在地的民用钟时，每两小时一支，23时起子，未换算真太阳时"
    elif hour is not None:
        if type(hour) is not str or len(hour)!=1 or hour not in BRANCHES:
            raise ValueError("时支须为十二地支之一")
        basis = "观察记录给出的时支"
    else:
        basis = "未记时刻"
    result = {"method":method,"edition":edition,"sign":sign,"body_region":PARTS[sign],
              "observed_side":side,"observed_hour_branch":hour,"observed_civil_datetime":clock,
              "clock_basis":basis,"historical_entries":[],"independent_outcome":None}
    if edition == MAOSHI:
        result.update(status="原注习俗见证",time_used_for_lookup=False,
                      historical_entries=[{"commentary":"郑笺","association":"喷嚏与他人谈及自己相联系","source_section":"《邶风·终风》第三章郑笺"}],
                      textual_note="毛传对此字另作解释，孔疏列两解。此处只取郑笺所记俗语。")
        return result
    missing = []
    if hour is None:
        missing.append("时支")
    if sign in SIDED and side is None:
        missing.append("侧别")
    result.update(time_used_for_lookup=hour is not None and not missing,missing_fields=missing,
                  status="缺少原记条件" if missing else "已定位旧表")
    if missing:
        return result
    index = BRANCHES.index(hour)
    sides = ("左","右") if side=="双侧" else (side,)
    for current_side in sides:
        meaning = SINGLE[sign][index] if sign in SINGLE else SIDED[sign][index][int(current_side=="右")]
        note = NOTES.get((sign,hour,current_side))
        result["historical_entries"].append({"source_section":"杂占篇·占"+({"喷嚏":"嚏喷"}.get(sign,sign))+"法","side":current_side,"hour_branch":hour,"association":meaning,"textual_note":note})
    return result
