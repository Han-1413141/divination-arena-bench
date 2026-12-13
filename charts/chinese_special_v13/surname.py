"""Song five-surname system, restricted to attested passages of chapter 1."""
from .common import fields

TONES = {"宫":("土","中央","勾陈"),"商":("金","西","白虎"),"角":("木","东","苍龙"),"徵":("火","南","朱雀"),"羽":("水","北","玄武")}

SURNAMES = {"朱":"角","姚":"角","周":"角","毛":"角","蒋":"商","耿":"商","贾":"商","左":"商","卢":"商","吴":"羽","李":"徵","田":"徵","年":"羽","东方":"商","东门":"宫","东郭":"羽","公西":"商","公丘":"徵","徐":"羽商","刘":"角宫","窦":"角徵","赵":"角"}

ALIASES = str.maketrans("宮徵徴劉竇趙吳東門盧賈蔣東兌離", "宫徵徵刘窦赵吴东门卢贾蒋东兑离")

SIX_PAIRS = [("青龙","卯","白虎","酉"),("天仓","辰","天牢","戌"),("功曹","巳","传送","亥"),("冠带","午","伏尸","子"),("大墓","未","小墓","丑"),("沐浴","申","胎生","寅")]

EIGHT_GENERALS = {"丙":"官国","壬":"金匮","庚":"勾陈","甲":"谷将","坤":"死气","艮":"生气","巽":"朱雀","乾":"玄武"}

CYCLE = "木火土金水"

def norm(value):
    if not isinstance(value,str):raise ValueError("名称须为文字")
    return value.translate(ALIASES)

def five_tones(inputs):
    fields(inputs,(),("surname","tone"))
    if not inputs:raise ValueError("请给出已录姓氏或原案明确采用的姓音")
    surname=norm(inputs["surname"]) if "surname" in inputs else None
    if surname is not None and (not 1<=len(surname)<=4 or any(not ('\u3400'<=c<='\u9fff' or 0x20000<=ord(c)<=0x323af) for c in surname)):
        raise ValueError("姓氏须是所录的汉字姓氏，不接受整段文字")
    candidates=list(SURNAMES.get(surname,""))
    explicit=norm(inputs["tone"]) if "tone" in inputs else None
    if explicit is not None and (explicit not in TONES or (candidates and explicit not in candidates)):
        raise ValueError("指定姓音与本版已收资料不符")
    if not candidates and not explicit:raise ValueError("该姓未收，须给出案件原载的姓音")
    selected=explicit or (candidates[0] if len(candidates)==1 else None)
    out={"surname":surname,"documented_candidates":candidates,"tone":selected,
         "selection":"由原案指定" if explicit else ("本版例表单列" if selected else "原书有异归")}
    if not selected:return out
    element,direction,symbol=TONES[selected]
    i=CYCLE.index(element)
    out.update(element=element,direction=direction,emblem=symbol,
               relations={"同我":element,"生我":CYCLE[(i-1)%5],"我生":CYCLE[(i+1)%5],
                          "克我":CYCLE[(i-2)%5],"我克":CYCLE[(i+2)%5]})
    if selected=="角":
        out["six_oppositions"]=[{"first":{"name":a,"bearing":b},"opposite":{"name":c,"bearing":d}} for a,b,c,d in SIX_PAIRS]
        out["eight_generals"]=[{"bearing":b,"name":name} for b,name in EIGHT_GENERALS.items()]
        out["variant_notes"]={"丙":"卷一录文作官国；异字未统一。"}
    else:
        out["six_oppositions"]=None
        out["eight_generals"]=None
    return out
