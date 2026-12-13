"""传统相马记述和马匹外观档案。仅用标准库，离线查录。"""
from copy import deepcopy
from datetime import date
import re

METHODS = {"cn.horse": "相马（《齐民要术》形态组合及《尔雅》白足、额斑）"}
BODY_VALUES = {
    "头大小": ("大", "中", "小"), "颈大小": ("大", "中", "小"),
    "脊强弱": ("强", "中", "弱"), "腹大小": ("大", "中", "小"),
    "胫大小": ("大", "中", "小"), "蹄大小": ("大", "中", "小"),
    "耳是否缓": ("缓", "不缓"), "颈长短": ("长", "中", "短"),
    "颈是否折": ("折", "不折"), "上部长短": ("长", "中", "短"),
    "下部长短": ("长", "中", "短"), "髂大小": ("大", "中", "小"),
    "胁长短": ("长", "中", "短"), "髋深浅": ("深", "中", "浅"),
    "体厚薄": ("厚", "中", "薄")
}
# 原书没有给长短、大小等定量阈值。所有字段由观察记录明确提供。
RULES = (
    ("一羸", (("头大小", "大"), ("颈大小", "小"))),
    ("二羸", (("脊强弱", "弱"), ("腹大小", "大"))),
    ("三羸", (("胫大小", "小"), ("蹄大小", "大"))),
    ("一驽", (("头大小", "大"), ("耳是否缓", "缓"))),
    ("二驽", (("颈长短", "长"), ("颈是否折", "不折"))),
    ("三驽", (("上部长短", "短"), ("下部长短", "长"))),
    ("四驽", (("髂大小", "大"), ("胁长短", "短"))),
    ("五驽", (("髋深浅", "浅"), ("体厚薄", "薄"))),
)
LEGS = ("左前", "右前", "左后", "右后")
PATTERNS = {
    ("左前",): "踦", ("右前",): "啟", ("左后",): "馵", ("右后",): "驤",
    ("左前", "右前"): "騱", ("左后", "右后"): "翑"
}
AUX_MARKINGS = ("额有白毛", "额白下达鼻梁", "面额皆白", "四蹄角质皆白")
MARK_VALUES = {key: ("是", "否") for key in LEGS + AUX_MARKINGS}

# 这里只存可供观察的独立档案事实；运行时不打开校验例、原网页和其他文件。
RECORDS = {
    "MV-B179-1928": {
        "subject": "Phar Lap", "kind": "馆藏原始赛马登记证",
        "source_ids": ["MV", "RA"], "document_date": "1928-12-03",
        "physical_description": {"毛色": "栗色", "性别": "骟马", "额": "白星",
                                 "左后": "腿及球节有白毛", "右后": "蹄冠有白毛", "两前足": "原证未记"},
        "markings": {"左后": "是", "右后": "是", "额有白毛": "是"},
    },
    "VA-CC-SECRETARIAT": {
        "subject": "Secretariat", "kind": "郡政府回顾文章，正文引述农场出生簿",
        "source_ids": ["VA"], "document_date": None,
        "physical_description": {"左前": "毛色与躯体相同，无白袜", "其余三足": "膝下袜状白毛",
                                 "额斑": "所用段落未记"},
        "markings": {"左前": "否", "右前": "是", "左后": "是", "右后": "是"},
    },
}


def _object(value, label):
    if type(value) is not dict or any(type(key) is not str for key in value):
        raise ValueError(f"{label}须为以字符串为键的对象")
    return value


def _keys(value, allowed, required):
    if any(key not in allowed for key in value) or not required <= value.keys():
        raise ValueError("字段缺失或超出本模式范围")


def _read_observations(value, domains):
    _object(value, "observations")
    for key, item in value.items():
        if key not in domains or type(item) is not str or item not in domains[key] + ("未记",):
            raise ValueError(f"无法识别的观察字段或取值 {key}")
    return {key: value.get(key, "未记") for key in domains}


def _qimin(raw):
    observations = _read_observations(raw, BODY_VALUES)
    compared = []
    for label, terms in RULES:
        missing = [key for key, target in terms if observations[key] == "未记"]
        different = [key for key, target in terms if observations[key] not in (target, "未记")]
        verdict = "不符" if different else "待补观察" if missing else "符合"
        compared.append({
            "原书次序": label, "需有的观察": dict(terms), "对照": verdict,
            "未记字段": missing, "不符字段": different,
        })
    return {"edition": "QIMIN-SBCK071-6-56", "observations": observations,
            "classical_comparisons": compared,
            "classical_labels_matched": [row["原书次序"] for row in compared if row["对照"] == "符合"],
            "scope": "判断来料与原书形态组合是否相合。古人的羸、驽称谓只随原书显示。"}


def _erya(raw):
    observed = _read_observations(raw, MARK_VALUES)
    if observed["额有白毛"] == "否" and any(observed[key] == "是" for key in ("额白下达鼻梁", "面额皆白")):
        raise ValueError("额部白毛记录前后矛盾")
    if observed["面额皆白"] == "是" and observed["额白下达鼻梁"] == "否":
        raise ValueError("面额皆白与额至鼻梁无连续白毛矛盾")
    white = tuple(leg for leg in LEGS if observed[leg] == "是")
    missing = [leg for leg in LEGS if observed[leg] == "未记"]
    name = PATTERNS.get(white) if not missing else None
    independent = []
    for key, term in zip(AUX_MARKINGS, ("馰顙", "縣", "駹", "首")):
        if observed[key] == "是":
            independent.append({"部位条件": key, "原书名": term})
    return {"edition": "ERYA-RUAN-10-19", "observations": observed,
            "white_legs_recorded": list(white), "legs_unrecorded": missing,
            "leg_pattern_name": name,
            "leg_pattern_status": "四足记录未齐" if missing else "已对上位置" if name else "未收这种位置组合",
            "other_markings": independent,
            "scope": "白足按四足已知的位置组合查六个名目。额斑与蹄角质另列；并存标记只逐项查对应部位。"}


def _archive(record_id, cutoff=None):
    if type(record_id) is not str:
        raise ValueError("record_id 须为档案号")
    if record_id not in RECORDS:
        raise ValueError("未收此档案号")
    record = deepcopy(RECORDS[record_id])
    if cutoff is not None:
        if type(cutoff) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", cutoff):
            raise ValueError("截止日期使用 YYYY-MM-DD")
        wanted = date.fromisoformat(cutoff)
        if record["document_date"] is None:
            raise ValueError("来源只有回顾材料，不能按事前文件日期提取")
        if wanted < date.fromisoformat(record["document_date"]):
            raise ValueError("截止时间早于原始文件")
    return {"record_id": record_id, "source_ids": record["source_ids"],
            "subject": record["subject"], "record_kind": record["kind"],
            "document_date": record["document_date"], "documented_at_or_before": cutoff,
            "physical_description": record["physical_description"],
            "erya_comparison": _erya(record["markings"]),
            "scope": "截止日期只检原始文件的形成时间。档案为外观复核例；网页上线日期及当时其他人能否看到须另证。"}


def build(method, inputs):
    if method != "cn.horse":
        raise ValueError("未收此术数")
    _object(inputs, "inputs")
    mode = inputs.get("mode")
    if mode in ("qimin", "erya"):
        _keys(inputs, {"mode", "observations"}, {"mode", "observations"})
        result = (_qimin if mode == "qimin" else _erya)(inputs["observations"])
    elif mode == "archive":
        _keys(inputs, {"mode", "record_id", "documented_at_or_before"}, {"mode", "record_id"})
        if "documented_at_or_before" in inputs and inputs["documented_at_or_before"] is None:
            raise ValueError("明确给出的截止日期不能为空")
        result = _archive(inputs["record_id"], inputs.get("documented_at_or_before"))
    else:
        raise ValueError("mode 可选 qimin、erya 或 archive")
    return {"method": method, "mode": mode, **result}
