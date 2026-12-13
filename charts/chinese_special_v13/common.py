"""Strict input validation shared by the three offline methods."""
def fields(inputs, required=(), optional=()):
    if not isinstance(inputs,dict) or set(required)-inputs.keys() or inputs.keys()-(set(required)|set(optional)):
        raise ValueError("输入字段不符，本方法需要 " + "、".join(required))

def seq(value,length,name):
    if not isinstance(value,list) or len(value)!=length:
        raise ValueError(f"{name} 需要完整的 {length} 项记录")
    return value
