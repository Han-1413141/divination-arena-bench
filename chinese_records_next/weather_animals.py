"""Historical observations only. Lookup fields are traditional analogies, not measurements."""
from datetime import date, datetime
from math import isfinite
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
BRANCHES="子丑寅卯辰巳午未申酉戌亥"
DIRECTIONS=("北","东北","东","东南","南","西南","西","西北")
WIND_ASSOCIATIONS=("中等年成","好年成","洪涝","疾病流行、年成差","严重干旱","较轻的干旱","兵事","戎菽、雨与兵事，字句有异")
WIND_NAMES=("广莫","条","明庶","清明","景","凉","阊阖","不周")
TRIGRAMS=("坎","艮","震","巽","离","坤","兑","乾")
WIND_TERMS=("冬至","立春","春分","立夏","夏至","立秋","秋分","立冬")
WATCHES=("旦至食","食至日昳","日昳至餔","餔至下餔","下餔至日入")
CROPS=("麦","稷","黍","菽","麻")
MAGPIE=("远亲到访","有喜庆","词讼","饮宴与财喜","在外之人归来","喜事","疾病，原篇另有祈安说","牲畜走失","喜庆","免于坎坷","财帛通达","口舌争执")
DOG=("妇人争执","忧闷","仰天而嚎与得财相联系","仰天而嚎与得财相联系","喜事","亲人想念、来信","饮宴","家中破财","家有幼者可忧","官禄或财物","口舌","官非词讼")

def fields(obj, required, optional=()):
    if type(obj) is not dict or set(required)-obj.keys() or obj.keys()-(set(required)|set(optional)):
        raise ValueError("输入字段与所选版本不符")
def choice(value, options, label):
    if not isinstance(value,str) or value not in options:raise ValueError(label+"不在本版范围")
    return value
def direction(inputs):
    if ("from_direction" in inputs)==("from_bearing" in inputs):
        raise ValueError("应提供一种来向依据")
    if "from_direction" in inputs:
        return choice(inputs["from_direction"],DIRECTIONS,"来向"),"原录方位"
    number=inputs["from_bearing"]
    if type(number) not in (int,float) or not isfinite(number) or not 0<=number<360:
        raise ValueError("来风角须为[0,360)内的有限角度")
    return DIRECTIONS[int((number+22.5)//45)%8],"从真北顺时针；最近45度扇区，交界归顺时针一侧，属本程序的现代量角约定"
def wind(inputs):
    profile=choice(inputs.get("edition"),("shiji_zhengdan","fengjiaoshu_juan4"),"版别")
    if profile=="shiji_zhengdan":
        fields(inputs,("edition","lunar_month","lunar_day"),("from_direction","from_bearing","watch","leap_month"))
        if inputs.get("leap_month",False) is not False or any(type(inputs[f]) is not int or inputs[f]!=1 for f in ("lunar_month","lunar_day")):
            raise ValueError("《史记》正旦法限正月初一，不能套其他日期")
    else:
        fields(inputs,("edition",),("from_direction","from_bearing"))
    sector,basis=direction(inputs);index=DIRECTIONS.index(sector)
    result={"edition":profile,"wind_from":sector,"bearing_basis":basis}
    if profile=="fengjiaoshu_juan4":
        result.update(wind_name=WIND_NAMES[index]+"风",trigram=TRIGRAMS[index],
                      corresponding_anchor_term=WIND_TERMS[index],traditional_duration_days=45)
    else:
        result["traditional_association"]=WIND_ASSOCIATIONS[index]
        if sector=="西北":result["text_note"]="《史记》西北条有句读和有无“小雨”之异，本版不改作单一收成判断。"
        if "watch" in inputs:
            name=choice(inputs["watch"],WATCHES,"原书日段")
            result.update(watch=name,crop_of_watch=CROPS[WATCHES.index(name)])
    return result
def calls(inputs):
    fields(inputs,("edition","observed_kind"),("hour_branch","civil_datetime","upward_howl"))
    edition=choice(inputs["edition"],("yuxia_magpie","yuxia_dog"),"版别")
    if ("hour_branch" in inputs)==("civil_datetime" in inputs):raise ValueError("须给原录时支或带时差的当地观测时间之一")
    if "civil_datetime" in inputs:
        value=inputs["civil_datetime"]
        if type(value) is not str or "T" not in value:raise ValueError("时间须为含时差的本地 ISO 时间")
        clock=datetime.fromisoformat(value)
        if clock.utcoffset() is None:raise ValueError("本地时间须注明时差")
        hour=BRANCHES[((clock.hour+1)//2)%12]
        basis="按记录地民用钟时归入两小时段，23:00起子时；未改真太阳时"
    else:
        hour=choice(inputs["hour_branch"],tuple(BRANCHES),"时支")
        basis="原录时支"
    if edition=="yuxia_magpie":
        if inputs["observed_kind"]!="鹊噪" or "upward_howl" in inputs:raise ValueError("鹊噪时法只收原录鹊声")
        traditional=MAGPIE[BRANCHES.index(hour)]
    else:
        if inputs["observed_kind"]!="犬嚎":raise ValueError("犬嚎时法只收原录犬嚎")
        if "upward_howl" in inputs and type(inputs["upward_howl"]) is not bool:raise ValueError("是否仰天须为明确观察")
        traditional=DOG[BRANCHES.index(hour)]
        if hour in ("寅","卯") and inputs.get("upward_howl") is not True:
            traditional=None
    return {"edition":edition,"observed_kind":inputs["observed_kind"],"hour_branch":hour,"clock_basis":basis,
            "traditional_association":traditional,"documented_condition":"仰天而嚎" if edition=="yuxia_dog" and hour in ("寅","卯") else None}
def phenology(inputs):
    fields(inputs,("term",),("ordinal","day_in_term","term_start_date","observation_date","observation"))
    table=json.loads((HERE/"phenology.json").read_text(encoding="utf-8"))
    term=choice(inputs["term"],table,"节气")
    direct="ordinal" in inputs; day_given="day_in_term" in inputs
    date_given="term_start_date" in inputs or "observation_date" in inputs
    if sum((direct,day_given,date_given))!=1:raise ValueError("须选择候序、节内日序、或者两项原录日期之一")
    if direct:
        ordinal=inputs["ordinal"]
        if type(ordinal) is not int or not 1<=ordinal<=3:raise ValueError("候序须为1、2或3")
    else:
        if date_given:
            if not all(k in inputs and type(inputs[k]) is str for k in ("term_start_date","observation_date")):
                raise ValueError("须在同一民用历法下提供节气首日及观测日期")
            dates=[date.fromisoformat(inputs[k]) for k in ("term_start_date","observation_date")]
            day=(dates[1]-dates[0]).days+1
        else:day=inputs["day_in_term"]
        if type(day) is not int or not 1<=day<=15:raise ValueError("本版每候五天，只接收节内第1至15日")
        ordinal=(day-1)//5+1
    observation=choice(inputs.get("observation","not_recorded"),("seen_as_described","observed_to_differ","not_recorded"),"观测状态")
    expected,associated=table[term][ordinal-1]
    return {"edition":"《逸周书》文渊阁四库本卷六时训解","term":term,"ordinal":ordinal,
            "expected_phenomenon_in_source":expected,"day_range":[(ordinal-1)*5+1,ordinal*5],
            "actual_observation_status":observation,
            "if_deviation_traditional_association":associated,
            "applied_to_observation":associated if observation=="observed_to_differ" else None}
def build(method,inputs):
    if type(inputs) is not dict:raise ValueError("须给事前观测字段")
    return {"cn.fengjiao":wind,"cn.birdcall":calls,"cn.phenology":phenology}[method](inputs)
