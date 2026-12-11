"""基准出生资料适配器，仅将同案、截止前、已允许此方法的观测送入规则。"""
from __future__ import annotations
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from .core import birth_minor, chenggu, iron_numbers
from .core.calendar import civil_calendar, solar_class
from .core.hexagrams import DAY_CYCLE

ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z")
def _id(value):
    if not isinstance(value, str) or not ID.fullmatch(value):
        raise ValueError("案例、版本和来源标识须使用不含个人信息的稳定编号")
    return value

def _fields(value, required, optional=()):
    if not isinstance(value,dict) or set(required)-set(value) or set(value)-set(required)-set(optional):
        raise ValueError("结构字段不符合约定；必需字段为 " + ", ".join(required))

def _stamp(value):
    if not isinstance(value,str) or "T" not in value:
        raise ValueError("资料可见时间须包含明确时区")
    dt = datetime.fromisoformat(value)
    if dt.utcoffset() is None:
        raise ValueError("资料可见时间须包含明确时区")
    return dt

def _positive(value,lo=1,hi=99999):
    if type(value) is not int or not lo<=value<=hi:
        raise ValueError(f"此数值须为 {lo} 至 {hi} 的整数")
    return value

def _tuple(value,size):
    if not isinstance(value,list) or len(value)!=size:
        raise ValueError(f"须按原始顺序给出 {size} 项")
    return value

FIELD_ROLES={
    "birth_civil_time":"birth_time", "birth_pillars":"birth_time","lunar_birth":"birth_time",
    "sex":"birth_record", "father_age":"birth_record","mother_age":"birth_record",
    "name_basis":"name_record", "era_year":"study_period", "target_domain":"study_design",
    "query_period":"study_period", "heluo_query":"study_period","heluo_calendar":"birth_time",
    "event_civil_time":"divination_time", "event_pillars":"divination_time", "observed_trigrams":"casting",
    "eight_ke_charts":"original_chart", "original_ke":"original_chart","article_numbers":"original_chart",
}
BIRTH = {"birth_civil_time","birth_pillars"}
METHOD_FIELDS={
    "birth_pillars":BIRTH, "yizhangjing":{"birth_civil_time","lunar_birth","sex"},
    "chenggu":{"birth_civil_time","lunar_birth"}, "name_wuge":{"name_basis"}, "huangji_yunshi":{"era_year"},
    "dading_birth":BIRTH|{"query_period"},
    "dading_wenshi":{"event_civil_time","event_pillars","observed_trigrams"},
    "tieban_tianyuan":BIRTH, "heluo_lishu":BIRTH|{"sex","heluo_calendar","heluo_query"},
    "shaozi_chentuan":BIRTH|{"lunar_birth","sex","father_age","mother_age","target_domain","heluo_calendar"},
    "tieban_kefen_record":{"eight_ke_charts","original_ke"},
    "tieban_original_record":{"original_ke","article_numbers"},
}
CATALOG={
 "birth_pillars":("出生四柱辅助资料","computed","日干十神、支藏干、纳音、旬及旬空。仅接受出生时间角色。"),
 "yizhangjing":("一掌经四宫","computed","古本男顺女逆，限非闰月；给每宫星曜和六道。"),
 "chenggu":("称骨","computed","固定现代四表，正月换年，子初换日。闰月十六日后按下月。"),
 "name_wuge":("姓名五格","computed","1939年五格算法；原书9例字、来源已核的笔画、Unicode现代字形笔画分别标记。"),
 "huangji_yunshi":("皇极经世纪年","computed","以建武十年甲午为第2236世首年，只排元会运世年位。"),
 "dading_birth":("大定新编生辰","computed","四柱归宫、正数、先天元数和选定的流年月日。"),
 "dading_wenshi":("大定数问事","computed","占时四柱配原取象，不能从出生四柱代算。"),
 "tieban_tianyuan":("铁版神数田园派首数","partial","四柱取卦及第一条数，内置7条出处索引，仅1条有短条文。"),
 "heluo_lishu":("史应选本河洛理数","computed","先后天、元堂、大限、流年，指定年、月可列月卦与日组。"),
 "shaozi_chentuan":("邵子神数讲义本","partial","需原记父母年龄，父母年龄题禁用；五位人命数部分情况有两个候选位置。"),
 "tieban_kefen_record":("铁板八刻原盘","recorded","录入已见原盘的八卦，若原件明确选刻则精确绑定；不从钟表分钟推刻。"),
 "tieban_original_record":("铁板原件刻分与条目","recorded","仅回读同一版本与同一案例已有刻分及条号。原条未收时返回缺项。"),
}
def list_methods():
    return {k:{"title":v[0],"status":v[1],"scope":v[2],"input_fields":sorted(METHOD_FIELDS[k])}
            for k,v in CATALOG.items()}

def _collect(case,method):
    _fields(case,("case_id","information_cutoff","observations"))
    case_id=_id(case["case_id"])
    cutoff=_stamp(case["information_cutoff"])
    if not isinstance(case["observations"],list):
        raise ValueError("observations须为按来源记录的列表")
    found, refs={},{}
    for row in case["observations"]:
        _fields(row,("case_id","field","role","source_id","available_at","allowed_methods","value"))
        if row["case_id"] != case_id: raise ValueError("观测来自不同案例")
        key=row["field"]
        if key not in FIELD_ROLES or row["role"]!=FIELD_ROLES[key]:
            raise ValueError("资料角色与字段不对应")
        methods=row["allowed_methods"]
        if not isinstance(methods,list) or not methods or any(m not in METHOD_FIELDS or key not in METHOD_FIELDS[m] for m in methods):
            raise ValueError("此术数不能使用该项资料")
        source=_id(row["source_id"])
        when=_stamp(row["available_at"])
        if method not in methods or when>cutoff: continue
        if key in found: raise ValueError("同一字段存在多份记录，请先解决冲突")
        found[key]=row["value"];refs[key]=source
    return found, refs

def _pillars(record):
    a=_tuple(record,4)
    if any(not isinstance(p,str) or p not in DAY_CYCLE for p in a):
        raise ValueError("四柱须按年、月、日、时抄录")
    return birth_minor._printed_pillars(dict(zip(birth_minor.PILLAR_FIELDS,a,strict=True)))

def _known_pillars(values,prefix):
    raw=values.get(prefix+"_pillars")
    clock=values.get(prefix+"_civil_time")
    pillars=_pillars(raw) if raw is not None else None
    cal=civil_calendar(clock) if clock is not None else None
    if cal and pillars and cal["ganzhi"]!=pillars:
        raise ValueError("时刻与同源四柱不一致，请标明原局历界、择一输入")
    return pillars or (cal["ganzhi"] if cal else None),cal

def _lunar(values):
    if "lunar_birth" not in values: return None
    lunar=values["lunar_birth"]
    _fields(lunar,("lunar_year_ganzhi","lunar_month","lunar_day","is_leap_month","hour_branch"))
    if lunar["lunar_year_ganzhi"] not in DAY_CYCLE or lunar["hour_branch"] not in tuple(birth_minor.BRANCHES):
        raise ValueError("原始农历须有有效的年干支和时支")
    _positive(lunar["lunar_month"],1,12);_positive(lunar["lunar_day"],1,30)
    if type(lunar["is_leap_month"]) is not bool:raise ValueError("闰月标识须为布尔值")
    return lunar

def _aux(pillars):
    import shared_pillars
    solar_class()
    from lunar_python.util import LunarUtil
    result=shared_pillars.build(pillars,"birth_time")
    for row in result["pillars"]:
        gz=row["ganzhi"]
        row.update(nayin=LunarUtil.NAYIN[gz],xun=LunarUtil.getXun(gz),xunkong=LunarUtil.getXunKong(gz))
    return result

def _ke(record):
    _fields(record,("edition","ke","source_locator"),("fen","divisions_per_ke","fen_index_base"))
    _id(record["edition"]);_id(record["source_locator"]);_positive(record["ke"],1,8)
    unit={"fen","divisions_per_ke","fen_index_base"}
    if set(record)&unit:
        if not unit<=set(record):raise ValueError("原件分数须同时注明每刻分数及从0或1起算")
        count=_positive(record["divisions_per_ke"],1,10000);base=_positive(record["fen_index_base"],0,1)
        _positive(record["fen"],base,base+count-1)
    return dict(record)

def read_catalog(blob=None):
    default={"edition":iron_numbers.EDITION_TIANYUAN, "source_id":"TY","rights":"quoted_original",
             "entries":[{"number":n,"locator":f"TY-article-{n}","text":iron_numbers.lookup_tianyuan_article(n)["printed_text"]}
                        for n in (6729,6825,6921,7017,7113,7209,7305)]}
    catalogs=[default] if blob is None else [default,blob]
    out={}
    for cat in catalogs:
        _fields(cat,("edition","source_id","rights","entries"),("source_reference","rights_reference"))
        ed=_id(cat["edition"]);source=_id(cat["source_id"])
        if cat is not default and cat["rights"] not in ("public_domain","permission_obtained","open_license"):
            raise ValueError("外加条文目录须标明允许本用途的权利依据")
        if cat is not default:
            for ref in ("source_reference","rights_reference"):
                if not isinstance(cat.get(ref),str) or not cat[ref].strip():
                    raise ValueError("外部目录须写明版本出处和可核验的授权位置")
        if not isinstance(cat["entries"],list):raise ValueError("条目录须为列表")
        for row in cat["entries"]:
            _fields(row,("number","locator","text"),("text_sha256",))
            n=_positive(row["number"]);loc=_id(row["locator"]);txt=row["text"]
            if txt is not None and (not isinstance(txt,str) or not txt.strip() or len(txt)>4096):
                raise ValueError("条文须为该条的核定原句或null")
            if cat is not default and txt is not None:
                if row.get("text_sha256")!=hashlib.sha256(txt.encode("utf-8")).hexdigest():
                    raise ValueError("外加原文与其登记摘要不一致")
            if (ed,n) in out: raise ValueError("同版本条目重复")
            out[ed,n]={"edition":ed,"article":n,"source_id":source,"source_locator":loc,
                       "text":txt,"status":"text_available" if txt else "index_only"}
    return out

def lookup_article(edition,number,catalog=None):
    _id(edition);_positive(number)
    return read_catalog(catalog).get((edition,number),{"edition":edition,"article":number,"text":None,"status":"not_in_catalog"})

def _report(method,values,catalog=None):
    get=lambda k: values.get(k)
    if method=="name_wuge": return birth_minor.build(method,values["name_basis"])
    if method=="huangji_yunshi":return birth_minor.build(method,values["era_year"])
    if method=="tieban_original_record":
        if "original_ke" not in values and "article_numbers" not in values:raise KeyError("original_ke 或 article_numbers")
        out={}
        if "original_ke" in values:out["exact_original_ke"]=_ke(values["original_ke"])
        if "article_numbers" in values:
            ar=values["article_numbers"];_fields(ar,("edition","numbers","source_locator"))
            ed=_id(ar["edition"]);_id(ar["source_locator"])
            if "exact_original_ke" in out and out["exact_original_ke"]["edition"]!=ed:
                raise ValueError("刻分和条号的版本不一致")
            ns=ar["numbers"]
            if not isinstance(ns,list) or not ns or len(set(ns))!=len(ns):raise ValueError("须列原件中的不同条号")
            out["source_locator"]=ar["source_locator"]
            out["articles"]=[lookup_article(ed,n,catalog) for n in ns]
        return out
    if method=="tieban_kefen_record":
        e=values["eight_ke_charts"];_fields(e,("edition","mapping_version","ordered_hexagrams","source_locator"))
        _id(e["edition"]);_id(e["source_locator"])
        if e["mapping_version"]!="xinyi-eight-ke-public-example":
            raise ValueError("此原盘适配器仅核对过心易派公开例的纳干位置")
        out=iron_numbers.build(method,dict(candidate_hexagrams=e["ordered_hexagrams"]))
        out.update(record_edition=e["edition"],mapping_version=e["mapping_version"],source_locator=e["source_locator"])
        if "original_ke" in values:
            ke=_ke(values["original_ke"])
            if ke["edition"]!=e["edition"]:raise ValueError("八刻和选刻的版本不一致")
            out.update(selected_ke=ke["ke"],exact_original_ke=ke,selected_chart=out["candidates"][ke["ke"]-1])
        return out
    if method=="dading_wenshi":
        obs=values["observed_trigrams"]
        _fields(obs,("observation_type","first_observed_trigram","second_observed_trigram"))
        pillars,calendar=_known_pillars(values,"event")
        if not pillars:raise KeyError("event_civil_time 或 event_pillars")
        return birth_minor.build(method,dict(obs,**dict(zip(birth_minor.PILLAR_FIELDS,pillars,strict=True))))
    if method in ("yizhangjing","chenggu"):
        clock=get("birth_civil_time");lunar=_lunar(values)
        sex=values["sex"] if method=="yizhangjing" else None
        if clock is None and lunar is None:raise KeyError("birth_civil_time 或 lunar_birth")
        def by_lunar():
            if method=="chenggu":return chenggu._chenggu(lunar)
            raw=dict(lunar);raw["year_branch"]=raw.pop("lunar_year_ganzhi")[1]
            return birth_minor.build(method,dict(sex=sex,**raw))
        def by_clock():
            if method=="chenggu":return chenggu._chenggu(dict(local_civil_datetime=clock))
            return birth_minor.build(method,dict(local_datetime=clock,sex=sex))
        if clock is None:return by_lunar()
        result=by_clock()
        if lunar is not None:
            source=by_lunar()
            if method=="chenggu":
                if result!=source:raise ValueError("公历换算与原抄农历不符")
            else:
                n=result["normalized_input"]
                if any(n[key]!=lunar[key] for key in ("lunar_month","lunar_day","is_leap_month","hour_branch")) or n["year_branch"]!=lunar["lunar_year_ganzhi"][1]:
                    raise ValueError("公历换算与原抄农历不符")
        return result
    pillars,cal=_known_pillars(values,"birth")
    if not pillars:raise KeyError("birth_civil_time 或 birth_pillars")
    if method=="birth_pillars":return _aux(pillars)
    if method=="dading_birth":
        fields=dict(zip(birth_minor.PILLAR_FIELDS,pillars,strict=True))
        if "query_period" in values:fields["period_request"]=values["query_period"]
        return birth_minor.build(method,fields)
    data={"pillars":pillars}
    if method=="tieban_tianyuan":return iron_numbers.build(method,data)
    sex=values["sex"]
    if sex not in ("male","female"):raise ValueError("本版性别字段使用 male 或 female")
    data["sex"]="男" if sex=="male" else "女"
    if cal:data["civil_time"]=values["birth_civil_time"]
    if "heluo_calendar" in values:
        item=values["heluo_calendar"];_fields(item,(),("yuan","pillar_year","solstice_half","month_polarity"))
        data.update(item)
    if method=="heluo_lishu":
        if "heluo_query" in values:
            item=values["heluo_query"];_fields(item,("query_age",),("query_month",));data.update(item)
        return iron_numbers.build(method,data)
    data.update(father_age_at_birth=values["father_age"],mother_age_at_birth=values["mother_age"],
                target_domain=values["target_domain"])
    lunar=_lunar(values)
    if lunar is None and not cal:raise KeyError("lunar_birth 或 birth_civil_time")
    if lunar:
        if lunar["hour_branch"]!=pillars[3][1]:raise ValueError("原件农历时支与时柱不符")
        data.update(lunar_month=lunar["lunar_month"],lunar_day=lunar["lunar_day"],leap_month=lunar["is_leap_month"])
    return iron_numbers.build(method,data)

def chart(case,method,catalog=None):
    if method not in CATALOG: raise ValueError("未登记此版术数")
    values,refs=_collect(case,method)
    result={"case_id":case["case_id"],"method":method,"title":CATALOG[method][0],"capability":CATALOG[method][1],"input_sources":refs}
    try:result["chart"]=_report(method,values,catalog)
    except KeyError as ex:
        result.update(status="missing_input",missing=[str(ex.args[0])]);return result
    except ValueError as ex:
        if str(ex).startswith(("遇五数寄宫时缺少", "纯乾女命或纯坤男命需要")):
            result.update(status="missing_input",missing=[str(ex)]);return result
        raise
    result["status"]="ok"
    return result
