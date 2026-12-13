"""Three distinct observed wood-wheel procedures. No random draws."""
import json
from pathlib import Path
from .common import fields, seq

DATA = Path(__file__).resolve().parent / "data"

FOCI = dict.fromkeys(("杀生","偷盗","邪淫"),"身") | dict.fromkeys(("妄语","两舌","恶口","绮语"),"口") | dict.fromkeys(("贪欲","嗔恚","邪见"),"意")

MARKS = {"长粗画":("善","久","大"),"短细画":("善","近","小"),"粗深刻":("恶","久","大"),"细浅刻":("恶","近","小")}

def face(mark):
    if not isinstance(mark,str) or mark not in MARKS:raise ValueError("轮面须取长粗画、短细画、粗深刻、细浅刻之一")
    sign,term,strength = MARKS[mark]
    return {"mark":mark,"traditional_class":sign,"traditional_duration":term,"traditional_strength":strength}

def wooden(inputs):
    phase=inputs.get("phase")
    if type(phase) is not int or phase not in (1,2,3):raise ValueError("phase 须明确为整数 1、2、3")
    if phase==1:
        fields(inputs,("phase","wheels"))
        wheels=inputs["wheels"]
        fields(wheels,FOCI)
        rows=[]
        for focus,category in FOCI.items():
            mark=wheels[focus]
            if mark not in ("善","恶","空"):raise ValueError("每一轮的原始记录须为善、恶或空")
            rows.append({"focus":focus,"wheel_group":category,"observed_face":mark})
        return {"phase":phase,"rows":rows,"face_counts":{m:sum(r["observed_face"]==m for r in rows) for m in ("善","恶","空")}}
    if phase==2 and inputs.get("mode","one_focus")=="one_focus":
        fields(inputs,("phase","casts"),("mode",))
        casts=inputs["casts"]
        if not isinstance(casts,list) or not casts:raise ValueError("须至少提供一次实际逐项投掷")
        rows=[]
        for cast in casts:
            fields(cast,("focus","mark"),("wheel","first_face"))
            focus=cast["focus"]
            if not isinstance(focus,str) or focus not in FOCI:raise ValueError("未知的初轮项目")
            wheel=FOCI[focus]
            if cast.get("wheel",wheel)!=wheel:raise ValueError("所掷轮与项目所属身口意不合")
            row={"focus":focus,"wheel":wheel,**face(cast["mark"])}
            if "first_face" in cast:
                if cast["first_face"] not in ("善","恶"):raise ValueError("第二组逐项投掷取初轮已现的善或恶")
                row.update(first_face=cast["first_face"],same_sign_as_first=(cast["first_face"]==row["traditional_class"]))
            rows.append(row)
        return {"phase":phase,"mode":"one_focus","casts":rows}
    if phase==2:
        fields(inputs,("phase","mode","throws"))
        if inputs["mode"]!="repentance_record":raise ValueError("未知第二组模式")
        rows=[]
        for throw in seq(inputs["throws"],3,"第二组三掷"):
            fields(throw,("身","口","意"))
            rows.append({wheel:face(throw[wheel]) for wheel in ("身","口","意")})
        return {"phase":2,"mode":"repentance_record","throws":rows,
                "all_nine_drawn":all(cell["traditional_class"]=="善" for row in rows for cell in row.values())}
    fields(inputs,("phase","throws"))
    rows=[]
    for throw in seq(inputs["throws"],3,"第三组实掷"):
        row=seq(throw,6,"每掷六轮")
        for i,n in enumerate(row):
            if type(n) is not int or n not in (0,i*3+1,i*3+2,i*3+3):
                raise ValueError(f"第 {i+1} 轮只接受空白 0 或 {i*3+1} 至 {i*3+3}")
        rows.append({"faces":list(row),"sum":sum(row)})
    total=sum(row["sum"] for row in rows)
    return {"phase":3,"throws":rows,"total":total,**lookup(total)}

def lookup(total):
    """Return the recorded textual interpretation of a valid three-throw total."""
    if type(total) is not int or not 0<=total<=189:
        raise ValueError("轮相总数须为 0 至 189 之间的整数")
    table=json.loads((DATA/"wheel_glossary.json").read_text(encoding="utf-8"))
    return {"ordinal":total or None,"traditional_text":table["entries"].get(str(total)),
            "blank_rule":"三掷皆空，卷上在一百八十九条之后另述" if not total else None,
            "text_attribution":{"source":table["source"],"revision":table["upstream_url"],
                                "license":table["license_url"],"rights":table["rights"]}}
