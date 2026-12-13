"""八会、丛辰、鸡骨卜和肩胛骨卜。版别、月份和原始观察必须在推断前确定。"""
from __future__ import annotations

METHODS = ("cn.bahui", "cn.congchen", "cn.chickenbone", "cn.scapula")
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEMS = "甲乙丙丁戊己庚辛壬癸"
SIXTY = tuple(STEMS[i % 10] + BRANCHES[i % 12] for i in range(60))
NEAR_STEM = dict(zip("寅卯午未申酉子丑", "甲乙丙丁庚辛壬癸"))
MINOR = (None, "己酉", "戊辰", "己巳", "戊午", None,
         None, "己卯", "戊戌", "己亥", "戊子", None)
HAN_RECORD = "甲戌 乙酉 申 未 丙午 丁巳 庚辰 辛卯 寅 丑 壬子 癸亥".split()
# 李家浩表二的九店一行，未用另本补缺。第九名的首字为整理者补。
JIUDIAN = ("结", "阳", "交", None, "阴", "达", "外阳", "外害", "外阴", "绝", None, "秀")
CHICKEN_TOPICS = ("送鬼", "婚姻", "盖房", "疾病", "献神", "出行", "牲畜", "打猎", "叫魂")
MIRAN = {
    # 正面依据为 Nishida 的 Text 1–7，仅保留题意撮要，不公开原占者所写的判断。
    "IOL Tib N 58": (1, "狗年秋", None, "问当地收成", False),
    "IOL Tib N 137": (2, None, None, "问当地收成等，文有缺损", False),
    "IOL Tib N 161": (3, None, "左部", "问当地是否有外敌", False),
    "IOL Tib N 266": (4, "兔年春季首月", "中央", "涉及 lag dgra，词义有争议", False),
    "IOL Tib N 744": (5, "兔年秋", "中央", "问谷物收成", False),
    "IOL Tib N 189": (6, None, "右部", "问两类骨兆是否分开，词义有争议", True),
    "IOL Tib N 225": (7, None, "右部", "问水量与肉食供应", True),
}


def _fields(data, required, optional=()):
    if type(data) is not dict or not set(required) <= data.keys() <= set(required) | set(optional):
        raise ValueError("所选版别的字段不符，必填 " + ", ".join(required))


def _choice(value, choices, field):
    if type(value) is not str or value not in choices:
        raise ValueError(field + " 的值不在该版别范围内")
    return value


def _month(value):
    if type(value) is not int or not 1 <= value <= 12:
        raise ValueError("月份须为已经确定的正月至十二月常月序数")
    return value


def _bahui(data):
    _fields(data, ("edition", "month"), ("day_ganzhi",))
    edition = _choice(data["edition"], ("beida_han_suiwei", "kanyujing_lishimingyuan", "qian_daxin"), "edition")
    month = _month(data["month"])
    day = _choice(data["day_ganzhi"], SIXTY, "day_ganzhi") if "day_ganzhi" in data else None
    chart = {"edition": edition, "month": month, "day_ganzhi": day, "source_ids": ["bahui_zhang_cheng"]}
    if edition == "beida_han_suiwei":
        written = HAN_RECORD[month - 1]
        chart.update(written_day=written, written_term="重会" if month == 7 else "会",
                     specificity="干支" if len(written) == 2 else "仅地支")
        if day is not None:
            if len(written) == 2:
                chart["comparison"] = "干支相同" if day == written else "干支不符"
            else:
                chart["comparison"] = "地支相合，原简未记日干" if day[1] == written else "地支不符"
        return chart
    yang = (month + 1) % 12
    yin = (11 - month) % 12
    chart.update(yang_build=BRANCHES[yang], yin_build=BRANCHES[yin])
    if edition == "kanyujing_lishimingyuan":
        stem_position, branch_position = BRANCHES[yang], BRANCHES[yin]
        minor = MINOR[month - 1]
        chart.update(minor_day=minor, minor_scope="正文所列小会")
    else:
        stem_position, branch_position = BRANCHES[(yin + 6) % 12], BRANCHES[(yang + 6) % 12]
        minor = None
        chart.update(minor_day=None, minor_scope="钱氏未定各小会所属月")
    stem = NEAR_STEM.get(stem_position)
    major = stem + branch_position if stem is not None else None
    chart.update(major_stem_position=stem_position, major_branch_position=branch_position, major_day=major)
    if day is not None:
        if day == major:
            chart["comparison"] = "大会"
        elif day == minor:
            chart["comparison"] = "小会"
        else:
            chart["comparison"] = "非大会，小会本版未按月定位" if edition == "qian_daxin" else "不在本月大小会日之列"
    return chart


def _congchen(data):
    _fields(data, ("edition", "xia_month"), ("day_branch",))
    edition = _choice(data["edition"], ("jiudian_lijiahao",), "edition")
    month = _month(data["xia_month"])
    start = (month + 1) % 12
    day = _choice(data["day_branch"], tuple(BRANCHES), "day_branch") if "day_branch" in data else None
    rows = []
    for index, name in enumerate(JIUDIAN):
        status = "缺文" if name is None else "外字据校补" if index == 8 else "据表二释名"
        rows.append({"order_from_jie": index + 1, "day_branch": BRANCHES[(start + index) % 12],
                     "day_name": name, "reading_status": status})
    return {"edition": edition, "xia_month": month, "month_build": BRANCHES[start], "day_rows": rows,
            "selected": next((r.copy() for r in rows if r["day_branch"] == day), None),
            "source_ids": ["congchen_lijiahao", "congchen_shan"]}


def _song_side(markers, role):
    if markers is None:
        return {"role": role, "record_status": "此侧未记", "markers": None}
    if type(markers) is not list:
        raise ValueError("两侧分别提供已记录的签形数组，残缺未记者给 null")
    rows = []
    for marker in markers:
        _fields(marker, ("shape", "alignment", "distance"))
        shape = _choice(marker["shape"], ("直", "曲", "未记"), "shape")
        alignment = _choice(marker["alignment"], ("正", "斜", "未记"), "alignment")
        distance = _choice(marker["distance"], ("附骨", "远骨", "未记"), "distance")
        favorable = (shape == "直" and alignment == "正") or distance == "附骨"
        adverse = (shape == "曲" and alignment == "斜") or distance == "远骨"
        reading = ("吉凶两条兼中，原书未给取舍" if favorable and adverse else
                   "多吉" if favorable else "多凶" if adverse else "无可对应的明确条文")
        rows.append({**marker, "source_tendency": reading})
    return {"role": role, "record_status": "已记", "markers": rows}


def _chicken(data):
    edition = _choice(data.get("edition"), ("lingwai", "dazhai_tao"), "edition")
    if edition == "lingwai":
        _fields(data, ("edition", "left", "right"))
        return {"edition": edition, "left": _song_side(data["left"], "侬，问者"),
                "right": _song_side(data["right"], "人，所问之事"), "source_ids": ["chicken_lingwai"]}
    _fields(data, ("edition", "left_holes", "right_holes", "symmetric", "topic"),
            ("reported_excessive",))
    left, right = data["left_holes"], data["right_holes"]
    if any(type(n) is not int or n < 0 for n in (left, right)):
        raise ValueError("须给原记录左右两侧各自的非负整数孔数")
    symmetric = data["symmetric"]
    if symmetric is not None and type(symmetric) is not bool:
        raise ValueError("symmetric 使用 true、false 或 null")
    if symmetric and left != right:
        raise ValueError("双侧孔数不同，不能记为数目与位置对称")
    excessive = data.get("reported_excessive")
    if excessive is not None and type(excessive) is not bool:
        raise ValueError("reported_excessive 使用原记录判断 true、false 或未记 null")
    topic = _choice(data["topic"], CHICKEN_TOPICS, "topic")
    relation = "相等" if left == right else "主多客少" if left > right else "主少客多"
    tendency = None
    if min(left, right) == 0 or excessive is True:
        tendency = "不利"
    elif relation == "主多客少" and topic in ("送鬼", "婚姻", "盖房", "疾病"):
        tendency = "有利"
    elif relation == "主少客多" and topic in ("献神", "出行", "牲畜", "打猎"):
        tendency = "有利"
    elif relation == "相等" and symmetric:
        if topic in ("献神", "叫魂", "婚姻", "盖房", "打猎"):
            tendency = "有利"
        elif topic in ("送鬼", "疾病"):
            tendency = "不利"
    conditional = tendency if excessive is None and min(left, right) > 0 and tendency == "有利" else None
    return {"edition": edition, "topic": topic, "left_host_holes": left, "right_guest_holes": right,
            "count_relation": relation, "symmetric": symmetric, "reported_excessive": excessive,
            "source_tendency": None if conditional else tendency, "tendency_if_not_excessive": conditional,
            "excess_status": "原记录未评定孔数是否过多" if excessive is None else "据输入记录",
            "source_ids": ["chicken_dazhai"]}


def _scapula(data):
    edition = _choice(data.get("edition"), ("miran_nishida", "padma_fig2", "padma_fig3"), "edition")
    if edition == "miran_nishida":
        _fields(data, ("edition", "record_id"))
        rid = _choice(data["record_id"], (*MIRAN, "73 RMF 25:16"), "record_id")
        if rid == "73 RMF 25:16":
            return {"edition": edition, "record_id": rid, "writing_support": "肩胛骨",
                    "species_attribution": "研究者判断为羊的可能性最大", "find_year": 1973,
                    "bone_length_cm": 17.5, "bone_width_cm": [2.3, 10.7], "inscribed_lines": 5,
                    "inscribed_face": "肩胛冈所在面", "text_form": "祈请",
                    "diviners_reading_present_in_source": False, "source_ids": ["scapula_nishida"]}
        n, time, area, topic, reading = MIRAN[rid]
        return {"edition": edition, "record_id": rid, "text_number": n, "writing_support": "木简",
                "time_as_written": time, "bone_field_referred_to": area,
                "field_status": "释者拟补" if n == 5 else "未见明确部位" if area is None else "据释文",
                "topic_summary": topic, "diviners_reading_present_in_source": reading,
                "source_ids": ["scapula_nishida"]}
    _fields(data, ("edition", "mark"))
    mark = _choice(data["mark"], PADMA[edition], "mark")
    figure_n, topic, association = PADMA[edition][mark]
    return {"edition": edition, "observed_mark": mark, "figure_entry": figure_n, "domain": topic,
            "source_association": association, "source_ids": ["scapula_huber"]}


# 同一位讲述者给出的两幅不同图；同形的骨柄横裂在两图里取义不同。
PADMA = {
    "padma_fig2": {"骨柄横裂": (11, "一般事项", "诸事不利"),
                   "子与表亲缘位开裂": (13, "一般事项", "不利"),
                   "苯教喇嘛缘位开裂": (14, "一般事项", "不利")},
    "padma_fig3": {"骨柄横裂": (7, "传统狩猎占问", "有利"),
                   "烧痕穿孔": (2, "天气", "有雨"),
                   "烧痕上方纵裂": (1, "传统狩猎占问", "不利"),
                   "烧痕右方横裂": (3, "传统狩猎占问", "有利"),
                   "烧痕旁骨冈开裂": (4, "传统狩猎占问", "有利"),
                   "烧痕下方纵裂": (5, "传统狩猎占问", "有利")},
}


def build(method, inputs):
    if type(inputs) is not dict:
        raise ValueError("inputs 应为含版别的对象")
    handlers = dict(zip(METHODS, (_bahui, _congchen, _chicken, _scapula)))
    if type(method) is not str or method not in handlers:
        raise ValueError("不支持的术数")
    return {"method": method, **handlers[method](inputs)}
