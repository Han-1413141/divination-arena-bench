"""Edition-bound, offline chart support. No network, answer store or retained sessions."""
from .golden_mouth import golden_mouth
from .surname import five_tones
from .wheel import wooden, lookup as wheel_lookup

VERSION = "1.3.0"
METHODS = {"zhanchamulun":"占察木轮","wuyin_xingli":"五音姓利（五姓宅法）","jinkoujue":"六壬神课金口诀"}
EDITION = {"zhanchamulun":"T17n0839 卷上，三种轮相","wuyin_xingli":"《重校正地理新书》卷一五姓所属",
           "jinkoujue":"《六壬神课金口诀古本》四位，本版贵人法"}
_BUILD = {"zhanchamulun":wooden,"wuyin_xingli":five_tones,"jinkoujue":golden_mouth}

def build(method,inputs):
    if not isinstance(method,str) or method not in METHODS or not isinstance(inputs,dict):
        raise ValueError("须给出已登记的方法名和结构化输入")
    return {"schema_version":VERSION,"method":method,"edition":EDITION[method],
            "inputs":inputs,"chart":_BUILD[method](inputs)}

def lookup(method, number):
    if method!="zhanchamulun":
        raise ValueError("本编号查询仅适用于占察木轮第三组")
    return wheel_lookup(number)
