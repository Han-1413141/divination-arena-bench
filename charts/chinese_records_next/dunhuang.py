"""篇本限定的敦煌逆刺占与五音名法资料查询。仅使用标准库，不访问网络。"""
from __future__ import annotations

BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
METHODS = {"cn.nici": "逆刺占", "cn.lai": "十二时来法", "cn.wuyin": "五音名法"}
SHELF = "BnF Pelliot chinois 2859 B2"
ED_NICI = "法藏P.2859《逆刺占》，刘永明引文，第47–48页"
ED_LAI = "法藏P.2859《占十二时来法》占病段，刘永明引文，第48页"

# 刘永明 2011 年据写本逐项摘录。未字条的首个数量作“是人”，不采用他本补读。
SEAT_COUNTS = {
    "子": (9,6), "辰": (10,9,6), "午": (8,7), "未": (None,9),
    "申": (13,7,5), "酉": (6,5,4), "亥": (5,4),
}
COLOURS = {
    "青": ("东","财物",None),
    "赤": ("南","官府事务",None),
    "白": ("西",None,"此项录文含疑难字，仅保留方色对应"),
    "黑": ("北","言语争执",None),
    "黄": (None,"田地和房宅","该版把黄色配四季，未在此处给它一个地理方向"),
}
# 仅收录文本所写的主题，省略仪式处方与寿夭判断。主题均为古籍叙述。
# 每行按来问时间索引，不把文本里的身体描述当作当事人的已知症状。
HOUR_TOPICS = {
    "子": (("腹部胀热",), ("丈人","土公")),
    "丑": (("腹胀",), ("死者之鬼",)),
    "寅": (("头痛",), ("土公","司命","死鬼")),
    "卯": (("胸肠不适","四肢举动困难","呕吐之读法"), ("丈人","土公")),
    "辰": (("头部不适","胸中闷","呕吐"), ("东南土公","丈人")),
    "巳": (("吞咽困难",), ("土公","司命")),
    "午": (("心口痛","四肢活动不遂"), ("司命",)),
    "未": (("四肢拘紧",), ("司命",)),
    "申": (("头痛","呕吐、进食困难","睡不安稳"), ("太岁上土公",)),
    "酉": (("四肢举动困难",), ("大神",)),
    "戌": (("腹部疼痛","四肢都痛"), ("外亡",)),
    "亥": (("病情重，未细列症候",), ("厕上神","日煞上土公")),
}
# 区分姓和名。萧氏例只说姓，李焉例也无“焉”的音类。杨氏例名字由帝纪对名。
NAME_RECORDS = {
    "han_li_yan": {
        "person_or_subject":"李焉","witness":"《汉书·王莽传》，王况对李焉所言",
        "surname":"李","surname_tone":"徵","given_name":"焉","given_name_tone":None,
        "authority":["HAN-WANG","ZHENG"],"scope":"史书中的姓音归类"},
    "nanqi_xiao": {
        "person_or_subject":"萧氏","witness":"《南齐书》卷十八《祥瑞志》引苏侃说",
        "surname":"萧","surname_tone":"角","given_name":None,"given_name_tone":None,
        "authority":["NANQI","ZHENG"],"scope":"仅记萧氏的姓音；同段记载其推据未详"},
    "sui_yang_zhong": {
        "person_or_subject":"隋追尊武元帝杨忠","witness":"《隋书·王劭传》所载王劭奏及卷一《高祖纪》",
        "surname":"杨","surname_tone":"商","given_name":"忠","given_name_tone":"宫",
        "authority":["SUI-SHAO","SUI-GAOZU","ZHENG"],"scope":"王劭奏中解释帝号符命时所作的两项归音"},
}

def _fields(data, required, optional=()):
    if not isinstance(data,dict) or set(required)-data.keys() or data.keys()-(set(required)|set(optional)):
        raise ValueError("输入字段须与篇内所选分法一致")

def _enum(value, allowed, name):
    if type(value) is not str or value not in tuple(allowed):
        raise ValueError("无效的"+name)
    return value

def _base(edition,part):
    return {"edition":edition,"source_record":SHELF,"section":part,
            "material_role":"传统文献索引","cluster_family":"P2859-B2","is_observed_outcome":False}

def _nici(data):
    if not isinstance(data,dict):raise ValueError("输入须为字典")
    mode=data.get("mode")
    if mode=="lunar_taboo":
        _fields(data,("mode","lunar_day","day_branch"))
        lunar=data["lunar_day"]
        branch=_enum(data["day_branch"],BRANCHES,"日支")
        if type(lunar) is not int or not 1<=lunar<=30:raise ValueError("农历日必须是1至30的整数")
        marks=[]
        if lunar in (4,7,20):marks.append("月内日序")
        if branch=="子":marks.append("子日")
        return {**_base(ED_NICI,"首段日禁"),"lunar_day":lunar,"day_branch":branch,
                "listed_taboo":bool(marks),"matched_criteria":marks,
                "rule_summary":{"lunar_days":[4,7,20],"day_branches":["子"]}}
    if mode=="five_colours":
        _fields(data,("mode","observed_colour"))
        c=_enum(data["observed_colour"],COLOURS,"原案所记向色")
        direction,topic,note=COLOURS[c]
        return {**_base(ED_NICI,"首段五帝法"),"observed_colour":c,"textual_direction":direction,
                "textual_topic":topic,"edition_note":note}
    if mode=="guest_seat":
        _fields(data,("mode","seat_branch"))
        branch=_enum(data["seat_branch"],BRANCHES,"来人实际坐位")
        if branch not in SEAT_COUNTS:
            raise ValueError("该地支未收入本版核实的七条座位摘录")
        counts=SEAT_COUNTS[branch]
        return {**_base(ED_NICI,"客在支干位坐法·支位占法"),"seat_branch":branch,
                "textual_household_count_options":list(counts),
                "unresolved_reading":"首项所见录文‘是人’，数值待校" if None in counts else None,
                "meaning":"书中列举的候选户口数，不能当作实际家庭人口"}
    raise ValueError("mode 须选 lunar_taboo、five_colours 或 guest_seat")

def _lai(data):
    _fields(data,("arrival_hour_branch","topic"))
    if data["topic"]!="占病":raise ValueError("本版《十二时来法》仅录占病段")
    branch=_enum(data["arrival_hour_branch"],BRANCHES,"来占时支")
    signs,deities=HOUR_TOPICS[branch]
    return {**_base(ED_LAI,"十二时来占病"),"arrival_hour_branch":branch,"topic":"占病",
            "textual_symptom_topics":list(signs),"textual_belief_terms":list(deities),
            "use":"仅供查阅写本如何叙述，非病情记录、病因、诊断或处置建议"}

def _wuyin(data):
    _fields(data,("record_id",))
    key=_enum(data["record_id"],NAME_RECORDS,"史料索引")
    record=NAME_RECORDS[key]
    return {"edition":"五音名法史料索引（汉、齐、隋分列）","record_id":key,
            **{k:(list(v) if isinstance(v,list) else v) for k,v in record.items()},
            "material_role":"文献所载的归音说法","is_observed_outcome":False,
            "scope_note":"《五音定名》十五卷的完整算法未传，本索引不外推其他姓名，不用现代拼音、笔画或五姓宅法补算。"}

def build(method, inputs):
    if method=="cn.nici":return _nici(inputs)
    if method=="cn.lai":return _lai(inputs)
    if method=="cn.wuyin":return _wuyin(inputs)
    raise ValueError("未知方法")
