"""清华简《筮法》与马王堆帛书刑德的离线资料。仅从题面已经确定的观察起算。"""
from __future__ import annotations

GLYPH_VALUES = (1, 4, 5, 6, 8, 9)
# 卦画按纸面自上而下，与通常自初爻向上的输入不同。
TRIGRAM_BY_TOP_DOWN = {"111":"乾","000":"坤","001":"震","110":"巽",
                       "010":"劳","101":"罗","100":"艮","011":"兑"}
DIRECTIONS = {"乾":"西北","坤":"西南","震":"东","巽":"东南","劳":"南","罗":"北","艮":"东北","兑":"西"}
SEASON_NUMBERS = {"春":8,"夏":5,"秋":9,"冬":4}
STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
SIXTY = tuple(STEMS[i%10]+BRANCHES[i%12] for i in range(60))
ELEMENT_DIRECTIONS = {"木":"东","火":"南","土":"中","金":"西","水":"北"}
XINGDE_A = {
    11: ("金","金","85"),
    14: ("木","土","85–86"),
    15: ("木","木","140"),
    16: ("金","金","140"),
}

def _validate_fields(inputs, required, optional=()):
    if not isinstance(inputs,dict) or set(required)-inputs.keys() or inputs.keys()-(set(required)|set(optional)):
        raise ValueError("输入字段不符，可用字段为 "+", ".join(sorted(set(required)|set(optional))))

def _shuzi(inputs):
    _validate_fields(inputs,["right_top_to_bottom","left_top_to_bottom"],["season"])
    season=inputs.get("season")
    if "season" in inputs and (not isinstance(season,str) or season not in SEASON_NUMBERS):
        raise ValueError("season 应为春、夏、秋或冬")
    cells={}
    marks=[]
    missing=[]
    for side in ("right","left"):
        raw=inputs[side+"_top_to_bottom"]
        if not isinstance(raw,list) or len(raw)!=6 or any(
            value is not None and (type(value) is not int or value not in GLYPH_VALUES) for value in raw
        ):
            raise ValueError("左右每列须依图从上而下给6个数。接受1、4、5、6、8、9，字缺用null。")
        for start,half in ((0,"upper"),(3,"lower")):
            digits=raw[start:start+3]
            bits=[None if n is None else n%2 for n in digits]
            name=None if None in bits else TRIGRAM_BY_TOP_DOWN["".join(map(str,bits))]
            cell=side+"_"+half
            cells[cell]={"digits_top_to_bottom":digits,"polarity_top_to_bottom":[
                None if b is None else "阳" if b else "阴" for b in bits],
                "trigram_normalized_name":name,"modern_equivalent":{"劳":"坎","罗":"离"}.get(name,name),
                "position_in_section_24":DIRECTIONS.get(name)}
            for offset,n in enumerate(digits,1):
                position={"cell":cell,"row_from_top":start+offset}
                if n is None: missing.append(position)
                elif n in SEASON_NUMBERS.values():marks.append({**position,"number":n})
    trace=None
    if season:
        token=SEASON_NUMBERS[season]
        locations=[m for m in marks if m["number"]==token]
        trace={"season":season,"section_2_number":token,"observed_at":locations,
               "presence":True if locations else None if missing else False}
    return {"edition":"清华简肆《筮法》第二节得及第二十四节卦位",
            "column_order":"左右独立录入，均从上往下；不推导本卦与之卦",
            "trigrams":cells,"special_marks":marks,"unread_positions":missing,"seasonal_mark":trace}

def _place(element):
    return {"element":element,"direction":ELEMENT_DIRECTIONS[element]}

def _xingde(inputs):
    if not isinstance(inputs,dict):
        raise ValueError("输入须为对象")
    ed=inputs.get("edition")
    if ed=="yinyang_wuxing_b_dayou":
        _validate_fields(inputs,["edition","taiyin_year"])
        y=inputs["taiyin_year"]
        if y not in SIXTY: raise ValueError("须给出帛书太阴纪年的六十干支之一")
        i=SIXTY.index(y)
        # 校图中刑位四年一周，德位五年一周，图中子午日标每十年复始。
        xing,de="水木金火"[i%4],"木金火水土"[i%5]
        return {"edition":"《阴阳五行》乙篇《太阴刑德大游图》，高洁、程少轩表一校读",
                "taiyin_year":y,"cycle_index":i+1,"xing":_place(xing),"de":_place(de),
                "at_same_position":xing==de,"diagram_ziwu_label":SIXTY[(6*i)%60],
                "label_reading":"图内的子午日标；高、程读为立春，所指另有分歧。"}
    if ed=="xingde_a_text":
        _validate_fields(inputs,["edition","year_as_written"])
        y=inputs["year_as_written"]
        if type(y) is not int or y not in XINGDE_A:
            raise ValueError("只收甲篇85至86行和140行能明确复核的第11、14、15、16年")
        xing,de,line=XINGDE_A[y]
        return {"edition":"《刑德》甲篇，原篇所记年数","year_as_written":y,"line":line,
                "xing":_place(xing),"de":_place(de),"at_same_position":xing==de,
                "basis":"原篇行文所记方位；未折算公历年或与太阴纪年对接。"}
    if ed=="xingde_b_solstice_gao_cheng":
        _validate_fields(inputs,["edition","solstice","solstice_day"])
        term=inputs["solstice"]
        day=inputs["solstice_day"]
        if term not in ("冬至","夏至") or day not in SIXTY:
            raise ValueError("须给出冬至/夏至和原用历法中该日的六十干支")
        branches="子午" if term=="冬至" else "卯酉"
        start=SIXTY.index(day)
        delta=next(k for k in range(6) if SIXTY[(start+k)%60][1] in branches)
        return {"edition":"《刑德》乙篇岁徙，高洁、程少轩含日至当日的读法",
                "solstice":term,"solstice_day":day,"moving_mark":"德" if term=="冬至" else "刑",
                "eligible_branches":list(branches),"days_after_solstice":delta,"sexagenary_day":SIXTY[(start+delta)%60],
                "basis":"在所据历法的二至日及其后取第一个合支日。其他校读对起算点有分歧。"}
    raise ValueError("须指定已实现的刑德篇本及计算方法")

def build(method,inputs):
    if method=="cn.shuzi":return _shuzi(inputs)
    if method=="cn.xingde":return _xingde(inputs)
    raise ValueError("未知方法 "+str(method))
