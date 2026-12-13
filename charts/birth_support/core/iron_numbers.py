"""按版本复算铁版第一条数、河洛命卦和邵子命卦。仅使用已确定的无答案输入。"""
from __future__ import annotations

METHODS = {
    "tieban_tianyuan": "铁版神数（田园派第一条数）",
    "tieban_kefen_record": "铁板神数（八刻原盘录入）",
    "heluo_lishu": "河洛理数（史应选重订本）",
    "shaozi_chentuan": "邵子神数（《陈抟神数秘旨》讲义本）",
}
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
TRIGRAMS = "乾兑离震巽坎艮坤"
BITS = dict(zip(TRIGRAMS, ("111", "110", "101", "100", "011", "010", "001", "000")))
BY_BITS = {bits: name for name, bits in BITS.items()}
HEX_ROWS = (
    "乾 夬 大有 大壮 小畜 需 大畜 泰", "履 兑 睽 归妹 中孚 节 损 临",
    "同人 革 离 丰 家人 既济 贲 明夷", "无妄 随 噬嗑 震 益 屯 颐 复",
    "姤 大过 鼎 恒 巽 井 蛊 升", "讼 困 未济 解 涣 坎 蒙 师",
    "遁 咸 旅 小过 渐 蹇 艮 谦", "否 萃 晋 豫 观 比 剥 坤",
)
HEX = {(upper, lower): name for lower, row in zip(TRIGRAMS, HEX_ROWS)
       for upper, name in zip(TRIGRAMS, row.split())}
PARTS = {name: parts for parts, name in HEX.items()}
LUOSHU = dict(zip("坎坤震巽乾兑艮离", (1, 2, 3, 4, 6, 7, 8, 9)))
BY_LUOSHU = {n: name for name, n in LUOSHU.items()}
STEM_TRIGRAM = dict(zip(STEMS, "乾坤艮兑坎离震巽乾坤"))
BRANCH_TRIGRAM = dict(zip(BRANCHES, "坎坤震乾兑离离艮艮乾巽坎"))
NA_BRANCH = dict(zip(TRIGRAMS, ("子寅辰午申戌", "巳卯丑亥酉未", "卯丑亥酉未巳",
                                   "子寅辰午申戌", "丑亥酉未巳卯", "寅辰午申戌子",
                                   "辰午申戌子寅", "未巳卯丑亥酉")))
HE_TU = {branch: pair for group, pair in (("亥子", (1, 6)), ("寅卯", (3, 8)),
          ("巳午", (2, 7)), ("申酉", (4, 9)), ("辰戌丑未", (5, 10))) for branch in group}
EDITION_TIANYUAN = "tianyuan-zhuohong-jinzhang-2015"
PERIODS = ("冬至至夏至", "夏至至冬至")


def require(data, key):
    if key not in data:
        raise ValueError("缺少排盘输入 " + key)
    return data[key]


def integer(value, low, high, field):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{field} 须为 {low} 至 {high} 的整数")
    return value


def one_of(value, options, field):
    if value not in options:
        raise ValueError(f"{field} 须选自 {list(options)}")
    return value


def read_pillars(data):
    pillars = require(data, "pillars")
    if not isinstance(pillars, list) or len(pillars) != 4:
        raise ValueError("pillars 须依年、月、日、时提供四柱")
    for pillar in pillars:
        if not isinstance(pillar, str) or len(pillar) != 2 or (
            pillar[0] not in STEMS or pillar[1] not in BRANCHES or
            STEMS.index(pillar[0]) % 2 != BRANCHES.index(pillar[1]) % 2
        ):
            raise ValueError("干支不在六十甲子中")
    return pillars


def chart(upper, lower):
    return {"name": HEX[upper, lower], "upper": upper, "lower": lower,
            "lines_bottom_up": [int(x) for x in BITS[lower] + BITS[upper]]}


def flip_and_read(initial, line, swap=False):
    bits = list(initial["lines_bottom_up"])
    bits[line - 1] ^= 1
    lower, upper = (BY_BITS["".join(str(i) for i in part)] for part in (bits[:3], bits[3:]))
    return chart(lower, upper) if swap else chart(upper, lower)


def lookup_tianyuan_article(article_number, edition=EDITION_TIANYUAN):
    """仅查本证据库已定位的同一版本。其余条号清楚返回未收录。"""
    if edition != EDITION_TIANYUAN:
        raise ValueError("此索引不能查其他版本的条文")
    integer(article_number, 1, 20000, "article_number")
    positions = {6729:0, 6825:1, 6921:2, 7017:3, 7113:4, 7209:5, 7305:6}
    position = positions.get(article_number)
    return {"article_number": article_number, "edition": edition,
            "printed_text": "勤儉持家，衣祿無虧" if position == 0 else None,
            "source": "TY" if position is not None else None,
            "printed_position": position, "status": "已定位并收一句" if position == 0 else
                    "原刊可查，仅收索引" if position is not None else "本版未入库"}


def _tianyuan(data):
    pillars = read_pillars(data)
    mapped = []
    for pillar in pillars:
        upper, lower = STEM_TRIGRAM[pillar[0]], BRANCH_TRIGRAM[pillar[1]]
        mapped.append({"pillar": pillar, **chart(upper, lower),
                       "upper_number": LUOSHU[upper], "lower_number": LUOSHU[lower]})
    year = mapped[0]
    branches = NA_BRANCH[year["lower"]][:3] + NA_BRANCH[year["upper"]][3:]
    values = [30 * (1 + BRANCHES.index(branch) // 2) for branch in branches]
    article = 1000 * year["upper_number"] + sum(values) + year["lower_number"]
    # 仅原作者明确给出的这个条号有书证及所列六个关联数，不外推等差关系。
    reference = lookup_tianyuan_article(article)
    related = [6825,6921,7017,7113,7209,7305] if article == 6729 else []
    return {"edition": EDITION_TIANYUAN, "four_pillar_charts": mapped,
            "year_line_branches": list(branches), "year_line_numbers": values,
            "lower_sum": sum(values[:3]), "upper_sum": sum(values[3:]),
            "first_article": article, "article_text": reference["printed_text"],
            "article_text_status": reference["status"],
            "associated_ids_recorded": related,
            "article_index": [reference]+[lookup_tianyuan_article(n) for n in related]}


def _record(data):
    candidates = require(data, "candidate_hexagrams")
    if not isinstance(candidates, list) or len(candidates) != 8 or any(
        not isinstance(h, str) or h not in PARTS for h in candidates
    ):
        raise ValueError("candidate_hexagrams 须含按一至八刻排列的八个规范卦名")
    digits = {t: [(STEMS.index(g)+1)%10 for g in STEMS if STEM_TRIGRAM[g] == t] for t in TRIGRAMS}
    def candidate(i,h):
        upper,lower = PARTS[h]
        return {"ke":i, **chart(upper,lower), "hundreds_digit_candidates":digits[upper],
                "units_digit_candidates":digits[lower]}
    return {"edition": "eight-ke-archival-transcription-v1",
            "origin": "原盘录入，各候选的生成口诀未公开", "selected_ke": None,
            "candidates": [candidate(i,h) for i,h in enumerate(candidates, 1)]}


def _prenatal(data):
    pillars = read_pillars(data)
    sex = one_of(require(data, "sex"), ("男", "女"), "sex")
    heaven_upper = (sex == "男") == (STEMS.index(pillars[0][0]) % 2 == 0)
    terms = [[LUOSHU[STEM_TRIGRAM[p[0]]], *HE_TU[p[1]]] for p in pillars]
    raw = [sum(n for row in terms for n in row if n % 2 == parity) for parity in (1, 0)]
    reduced = []
    for n, limit in zip(raw, (25, 30)):
        remainder = n - limit if n > limit else n
        reduced.append(remainder % 10 or remainder // 10)
    yuan = data.get("yuan")
    if yuan is not None:
        one_of(yuan, ("上元", "中元", "下元"), "yuan")
    if "pillar_year" in data:
        year = integer(data["pillar_year"], 1, 9999, "pillar_year")
        stem_branch = STEMS[(year-4) % 10] + BRANCHES[(year-4) % 12]
        if pillars[0] != stem_branch:
            raise ValueError("pillar_year 与年柱不符，须给所属干支年的公元年号")
        calculated = ("上元","中元","下元")[((year-1864)//60)%3]
        if yuan is not None and yuan != calculated:
            raise ValueError("yuan 与 pillar_year 不一致")
        yuan = calculated
    def trigram(n):
        if n != 5:
            return BY_LUOSHU[n]
        if yuan is None:
            raise ValueError("遇五数寄宫时缺少 yuan（三元）或 pillar_year")
        if yuan == "上元":
            return "艮" if sex == "男" else "坤"
        if yuan == "下元":
            return "离" if sex == "男" else "兑"
        return "艮" if heaven_upper else "坤"
    tian, di = map(trigram, reduced)
    return {"pillars": pillars, "sex": sex, "pillar_numbers": terms,
            "heaven_number": raw[0], "earth_number": raw[1],
            "heaven_reduced": reduced[0], "earth_reduced": reduced[1],
            "heaven_trigram": tian, "earth_trigram": di, "heaven_is_upper": heaven_upper,
            "prenatal": chart(tian,di) if heaven_upper else chart(di,tian)}


def _moving_line(hexagram, branch, sex, half):
    hour = BRANCHES.index(branch)
    half_index = hour % 6
    matching = [i for i,x in enumerate(hexagram["lines_bottom_up"],1) if x == int(hour < 6)]
    opposite = [i for i in range(1,7) if i not in matching]
    if len(matching) in (0,6):
        special = (hexagram["name"],sex) in (("乾","女"),("坤","男"))
        if special and half is None:
            raise ValueError("纯乾女命或纯坤男命需要 solstice_half")
        reverse = special and half == (PERIODS[0] if sex == "女" else PERIODS[1])
        positions = (6,5,4) if reverse and hour < 6 else (3,2,1) if reverse else (
                     (1,2,3) if hour < 6 else (4,5,6))
        return positions[half_index % 3]
    sequence = matching * (2 if len(matching) <= 3 else 1) + opposite
    return sequence[half_index]


def _phase_years(hexagram, moving, age):
    rows = []
    for offset in range(6):
        index = (moving - 1 + offset) % 6
        years = 9 if hexagram["lines_bottom_up"][index] else 6
        rows.append({"line": index+1, "age_from": age, "age_through": age+years-1})
        age += years
    return rows


def _annuals(hexagram,limits,birth_year):
    rows = []
    for segment in limits:
        current = hexagram
        line = segment["line"]
        positive = bool(hexagram["lines_bottom_up"][line-1])
        first_age = segment["age_from"]
        for age in range(first_age,segment["age_through"]+1):
            offset = age-first_age
            stem = STEMS[(STEMS.index(birth_year[0])+age-1)%10]
            branch = BRANCHES[(BRANCHES.index(birth_year[1])+age-1)%12]
            if not positive:
                active = (line-1+offset)%6+1
            elif offset == 0:
                active = line
            elif offset == 1:
                active = (line+2)%6+1
            elif offset == 2:
                active = line
            else:
                active = (line+offset-3)%6+1
            change = not (positive and offset == 0 and STEMS.index(stem)%2 == 0)
            if change:
                current = flip_and_read(current,active)
            rows.append({"age":age,"year_ganzhi":stem+branch,"hexagram":current["name"],
                         "line":active,"line_flipped":change})
    return rows


def _months(year_chart, year_line):
    current = year_chart
    rows = []
    for i in range(6):
        odd_line = (year_line+i)%6+1
        current = flip_and_read(current,odd_line)
        even_line = (odd_line+2)%6+1
        even = flip_and_read(current,even_line)
        rows.extend([{"month":2*i+1,"hexagram":current["name"],"line":odd_line},
                     {"month":2*i+2,"hexagram":even["name"],"line":even_line}])
    return rows


def _day_groups(month_chart,month_line):
    groups = []
    for i in range(5):
        new_line = (month_line+i)%6+1
        daily_chart = flip_and_read(month_chart,new_line)
        groups.append({"day_slots":[i*6+1,i*6+6],"hexagram":daily_chart["name"],
                       "governing_lines_in_order":[1,2,3,4,5,6]})
    return groups


def _heluo(data):
    result = _prenatal(data)
    half = data.get("solstice_half")
    if half is not None:
        one_of(half, PERIODS, "solstice_half")
    month_branch = result["pillars"][1][1]
    # 月柱以节交接。除子月、午月横跨二至，其余月支足以给出所处的半年。
    inferred_half = PERIODS[0] if month_branch in "丑寅卯辰巳" else PERIODS[1] if month_branch in "未申酉戌亥" else None
    if half is not None and inferred_half is not None and half != inferred_half:
        raise ValueError("solstice_half 与实际节月月柱冲突")
    half = half or inferred_half
    line = _moving_line(result["prenatal"], result["pillars"][3][1], result["sex"], half)
    swap = True
    if "month_polarity" in data:
        one_of(data["month_polarity"], ("阳令","阴令"), "month_polarity")
    if result["prenatal"]["name"] in ("坎","屯","蹇") and line in (5,6):
        season = "阳令" if BRANCHES.index(month_branch) % 2 == 0 else "阴令"
        if "month_polarity" in data and data["month_polarity"] != season:
            raise ValueError("此实现按月支阴阳分令，month_polarity 与月柱冲突")
        swap = (line, season) in ((5,"阳令"), (6,"阴令"))
    later = flip_and_read(result["prenatal"], line, swap)
    new_line = (line+2)%6+1 if swap else line
    first = _phase_years(result["prenatal"], line, 1)
    second = _phase_years(later,new_line,first[-1]["age_through"]+1)
    year_pillar = result["pillars"][0]
    years = _annuals(result["prenatal"],first,year_pillar) + _annuals(later,second,year_pillar)
    extra = {}
    if "query_month" in data and "query_age" not in data:
        raise ValueError("查询月卦须提供 query_age（虚岁）")
    if "query_age" in data:
        year_row = years[integer(data["query_age"],1,len(years),"query_age")-1]
        monthly = _months(chart(*PARTS[year_row["hexagram"]]),year_row["line"])
        extra.update(selected_annual=year_row, selected_year_months=monthly)
        if "query_month" in data:
            month = monthly[integer(data["query_month"],1,12,"query_month")-1]
            extra["selected_month_day_groups"] = _day_groups(chart(*PARTS[month["hexagram"]]),month["line"])
            extra["day_slot_basis"] = "本术数以交节时刻起第一日时段，六日一卦共三十位，不等同于农历日号"
    return {**result, "edition": "heluo-shi-yingxuan-juan1", "yuantang": line,
            "postnatal": later, "postnatal_yuantang": new_line, "swapped": swap,
            "prenatal_limits": first,
            "postnatal_limits": second, "annuals":years, **extra}


def _age_code(age, mother):
    quotient, remainder = divmod(age - 1, 12)
    return (remainder+1)*1000 + (quotient + (4 if mother else 0))*10 + 502


def _shaozi(data):
    result = _prenatal(data)
    # 这些条号可逆推父母年龄和本人生辰，不能用于以其为目标的题。
    one_of(require(data, "target_domain"), ("chart_fixture","career","education","property",
           "travel","competition","other_unrelated_event"), "target_domain")
    father = integer(require(data,"father_age_at_birth"), 1,120,"father_age_at_birth")
    mother = integer(require(data,"mother_age_at_birth"), 1,120,"mother_age_at_birth")
    month = integer(require(data,"lunar_month"),1,12,"lunar_month")
    day = integer(require(data,"lunar_day"),1,30,"lunar_day")
    leap = require(data,"leap_month")
    if type(leap) is not bool:
        raise ValueError("leap_month 须为布尔值")
    normal = ("丰","震","恒","解","小过","豫")
    intercalary = ("明夷","复","升","师","谦","坤")
    month_hex = (intercalary if leap else normal)[(month-1)//2]
    upper, lower = PARTS[month_hex]
    div_group, div_index = divmod(day-1,5)
    qi_number = (div_group+1+(0 if month % 2 else 6))*1000 + (div_index+1)*10
    hex_number = 100*(TRIGRAMS.index(lower)+1) + TRIGRAMS.index(upper)+1
    h,e,person = _age_code(father,False), _age_code(mother,True), qi_number + hex_number
    result.update(edition="shaozi-chentuan-shang-zhong", heaven_code=h, earth_code=e,
                  person_code=person, birth_month_hexagram=month_hex,
                  birth_hex_number=hex_number, birth_qi_number=qi_number)
    # 天、地命数在模9下，整千组与拆为十进制位的差恒为9的倍数；
    # 即使索引过万，后天上下卦仍唯一。人命数的动爻按模6，差别保留。
    if any(not all(1 <= int(c) <= 8 for c in str(code)[-3:]) for code in (h,e,person)):
        result.update(postnatal=None, moving_line=None, changed=None,
                      postnatal_status="一项条号超出本版百十个位取一至八的目录")
        return result
    def digit_sum(value):
        return sum(map(int,str(value)))
    # 所用讲义附表8列六巽、七巽；保留原表，不自行更字。
    sequence = "艮兑坎离震巽巽坤乾"
    first = sequence[(digit_sum(h) + result["heaven_number"] - 1) % 9]
    second = sequence[(digit_sum(e) + result["earth_number"] - 1) % 9]
    after = chart(first,second) if result["heaven_is_upper"] else chart(second,first)
    moving = (digit_sum(person)-1)%6+1
    if person >= 10000:
        group_sum = person//1000 + digit_sum(person%1000)
        group_line = (group_sum-1)%6+1
        return {**result,"postnatal":after,"moving_line":None,"changed":None,
                "postnatal_status":"后天卦确定，五位人命数的动爻保留两种读法",
                "moving_line_candidates":[
                    {"interpretation":"按十进制逐位相加","moving_line":moving,
                     "changed":flip_and_read(after,moving)},
                    {"interpretation":"整千组为首位","moving_line":group_line,
                     "changed":flip_and_read(after,group_line)}]}
    return {**result, "postnatal": after, "moving_line": moving, "changed": flip_and_read(after,moving),
            "postnatal_status": "按讲义附表8"}



def build(method: str, inputs: dict) -> dict:
    """输入固定为相应版本所需的起盘资料，拒收附加反馈、答案或整段原始文本。"""
    if not isinstance(inputs,dict) or method not in METHODS:
        raise ValueError("未知方法或非对象输入")
    base = {"pillars","sex","yuan","pillar_year"}
    allowed = {
        "tieban_tianyuan": {"pillars"},
        "tieban_kefen_record": {"candidate_hexagrams"},
        "heluo_lishu": base | {"solstice_half","month_polarity","query_age","query_month"},
        "shaozi_chentuan": base | {"target_domain","father_age_at_birth","mother_age_at_birth",
                                  "lunar_month","lunar_day","leap_month"},
    }[method]
    if method != "tieban_kefen_record":
        allowed.add("civil_time")
    if set(inputs) - allowed:
        raise ValueError("含该版本未声明的输入字段")
    raw = dict(inputs)
    time_basis = None
    if "civil_time" in raw:
        # 与项目六爻、奇门共用已锁版本的历算。此分支以东八区标准时为输入。
        from .calendar import civil_calendar as _calendar
        from datetime import datetime
        clock = raw.pop("civil_time")
        cal = _calendar(clock)
        time_basis = cal["time_basis"]
        add = {"pillars":cal["ganzhi"]}
        if method in ("heluo_lishu","shaozi_chentuan"):
            civil_year = datetime.fromisoformat(clock).year
            year_pillar = cal["ganzhi"][0]
            add["pillar_year"] = next(y for y in (civil_year,civil_year-1)
                                      if STEMS[(y-4)%10]+BRANCHES[(y-4)%12] == year_pillar)
        if method == "heluo_lishu":
            yin_half_terms = ("夏至","小暑","大暑","立秋","处暑","白露","秋分","寒露","霜降","立冬","小雪","大雪")
            add["solstice_half"] = PERIODS[int(cal["term"] in yin_half_terms)]
        if method == "shaozi_chentuan":
            add.update(lunar_month=abs(cal["lunar_month"]),leap_month=(cal["lunar_month"]<0),lunar_day=cal["lunar_day"])
        for key,value in add.items():
            if key in raw and (raw[key] != value or type(raw[key]) != type(value)):
                raise ValueError(f"{key} 与 civil_time 换算不一致")
            raw[key] = value
    output = {"method": method, **{"tieban_tianyuan": _tianyuan, "tieban_kefen_record": _record,
            "heluo_lishu": _heluo, "shaozi_chentuan": _shaozi}[method](raw)}
    if time_basis is not None:
        output["time_basis"] = time_basis
    return output
