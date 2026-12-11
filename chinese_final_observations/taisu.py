"""太素脉文献查询。公开输入只含版本和历史条目标识。"""

METHODS = {"cn.taisu": "太素脉法（历史版本、部位名称与原书索引）"}
BERLIN = "berlin_libri_sin_79"
KYOTO = "kyoto_bb1917593x"

# 页号从 1 起算，指馆方 IIIF 影像的顺序。保持附序和正文各自的范围。
SECTIONS = {"序": (9, 16), "上卷": (17, 114), "下卷": (115, 217)}
POSITIONS = ("寸", "关", "尺")
# 第31帧给出四名称及阴阳分组。第32、33帧分别出现四项的释词。
TERM_LEAVES = {"轻": ("阳", 32), "清": ("阳", 32), "重": ("阴", 33), "浊": ("阴", 32)}
KYOTO_VOLUMES = {
    "卷一至二": ((1, 2), "48275"), "卷三至四": ((3, 4), "48275A"),
    "卷五至六": ((5, 6), "48275B"), "卷七": ((7,), "48275C"),
}


def build(method, inputs):
    """按版本和条目返回历史上可复核的位置，不接收人的观察或结局。"""
    if type(method) is not str or method not in METHODS:
        raise ValueError("本模块只收录 cn.taisu")
    if type(inputs) is not dict or set(inputs) != {"edition", "entry"}:
        raise ValueError("仅接受 edition 和 entry 两项文献索引")
    edition, entry = inputs["edition"], inputs["entry"]
    if type(edition) is not str or type(entry) is not str:
        raise ValueError("版本与条目须为字符串")
    if edition == BERLIN:
        result = {"work": "家傳太素脉秘訣", "holding": "柏林国立图书馆，Libri sin. 79",
                  "extent_juan": 2, "edition": edition, "entry": entry}
        if entry in SECTIONS:
            start, end = SECTIONS[entry]
            result.update(record_kind="卷次定位", section=entry, scan_range=[start, end])
        elif entry in POSITIONS:
            result.update(record_kind="三部名称索引", section="上卷", historical_position=entry,
                          position_names=list(POSITIONS), scan_range=[26, 27])
        elif entry in TERM_LEAVES:
            polarity, leaf = TERM_LEAVES[entry]
            result.update(record_kind="四营名词索引", section="上卷", historical_term=entry,
                          traditional_yinyang=polarity, group_scan=31, gloss_scan=leaf)
        else:
            raise ValueError("本版仅收录序、上卷、下卷、寸关尺和四营名称")
    elif edition == KYOTO and entry in KYOTO_VOLUMES:
        volumes, accession = KYOTO_VOLUMES[entry]
        result = {"edition": edition, "entry": entry, "work": "鍥太上天寳太素張神仙脉訣玄微綱領宗統",
                  "record_kind": "馆藏分册定位", "holding": "京都大学附属图书馆",
                  "extent_juan": 7, "edition_year": 1599, "juan": list(volumes),
                  "shelfmark": "7-02||タ||1", "accession": accession}
    else:
        raise ValueError("未收录该版本与条目组合")
    result["independent_outcome"] = None
    return result
