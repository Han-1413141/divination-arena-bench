"""中国事件卷盘面说明。只读一个已核验案例的指定方法，Python 标准库。"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
import bench
from paired import Paired


@dataclass(frozen=True)
class Section:
    meaning: str
    fields: tuple
    selector: str = "字段名"
    example: str | None = None


def part(meaning, fields, selector="字段名", example=None):
    return Section(meaning,tuple(fields.split()),selector,example)


HEX = part("本卦是起卦所成之卦。之卦为动爻阴阳互变后的卦。互卦取内爻，错卦逐爻反转阴阳，综卦颠倒上下爻序。按本盘已有字段返回。","base changed nuclear complement reversed","字段名","base")
LINE = part("自下而上为初、二、三、四、五、上爻。查询一个爻位可同时看到该处原盘列出的阴阳与变化。","lines","爻位 1–6","1")
QIPAL = part("按洛书宫号读取该宫原盘所列的门、星、神、干及寄宫项。中宫独立读取，依各盘实际记载说明寄宫。","palaces","宫号 1–9 或宫名","坎")
QICYCLE = part("阴阳遁和局数确定所用盘局。旬首、遁甲所藏之仪、值符和值使按原盘返回。","dun ju xun_head hidden_jia concealed_jia_stem zhi_fu zhi_shi center_hosting horse_palace void_palaces")
QICLOCK = part("起局时刻、干支、节气与三元的原盘资料。题图抄录盘与程序排盘分别沿用自身的记时约定。","calendar clock solar_term yuan calendar_ganzhi ganzhi void_by_pillar")
COMMON_QI = {"palace":QIPAL,"bureau":QICYCLE,"time":QICLOCK}

SECTIONS = {
    "liuyao":{
        "line":LINE,
        "hexagrams":part("本卦与之卦的八宫归属、世应爻位及阴阳卦画。各自的世与应取自该卦在八宫的位置。","base changed","字段名","base"),
        "moving":part("动位按自下而上的爻号列出，动爻详情含原爻和同位变爻。","moving_positions","爻位 1–6；静爻返回空值","1"),
        "shi_ying":part("世、应为八宫排定的两个爻位。返回本卦的世与应及对应爻的已排数据。","base lines","世 或 应","世"),
        "kin":part("本卦所属宫的五行作参照。生宫者为父母，同宫五行为兄弟，宫生者为子孙，宫克者为妻财，克宫者为官鬼。","kin_index","六亲名称","父母"),
        "six_spirits":part("六神按本盘日干起例，自初爻顺排至上爻；每爻的六神与其六亲分别列出。","lines","爻位 1–6","1"),
        "hidden":part("伏神为本盘已排在某可见爻下的六亲，查爻位可列出对应伏神。","hidden","爻位 1–6","1"),
        "relations":part("列盘中已有的卦型、相对爻位的地支关系及已现三合支。","relations"),
        "time":part("月建、日辰、旬空等采用起卦盘提供的时历。月、日与各爻的具体关系见 line。","calendar")},
    "yizhan":{"hexagrams":HEX,"line":LINE,
        "moving":part("六为老阴，九为老阳，动而反转。七为少阳，八为少阴。","moving_positions","爻位 1–6；静爻返回空值","1"),
        "relations":part("得位按奇偶爻位与阴阳相配，居中指二、五爻；初四、二五、三上构成对应爻位。","relations"),
        "texts":part("按本卦与之卦分列卦辞、六条爻辞。爻辞次序从初爻到上爻。","texts","字段名","base_judgment")},
    "meihua_single":{
        "hexagrams":part("依唯一动爻列本、互、变卦。本方法记录互卦所取的本卦或变卦以及取爻位置。","base mutual changed moving_position mutual_basis mutual_lower_positions mutual_upper_positions"),
        "roles":part("动爻所在三爻卦为用，另一卦为体。按体卦五行比较用、体互、用互、变用。","roles","角色键 body/use/body_mutual/use_mutual/changed_use","body"),
        "month_qi":part("本盘已列的月建与当季旺衰卦组。时段跨节令的盘可并列其月令。","month_qi month_qi_by_possible_cast_month month_qi_note")},
    "meihua_time":{"line":LINE,
        "hexagrams":part("时间法所得本卦、互卦和变卦。动爻另列于 moving_line。","hexagrams moving_line"),
        "roles":part("列体用卦、所属五行、变用与互卦各自相对体卦的生克关系。","relations","字段名","base_relation"),
        "time":part("起卦日干支、时支、季节旺衰及已排后续日期。","calendar timing")},
    "qimen":COMMON_QI, "qimen_time":COMMON_QI,
    "daliuren":{
        "heaven_earth":part("地盘十二支各自所临天盘支、所乘天将及盘内附注。以地盘支定位。","heaven_earth","地盘支","子"),
        "lesson":part("四课按一至四顺序列下、上与天将。前两课从日干取课，后两课从日支取课。","lessons","课序 1–4","1"),
        "transmission":part("三传依初传、中传、末传排列，列各传支、天将、六亲、旬遁干与空亡。","transmissions","初/中/末 或 1–3","初"),
        "course":part("课式、月将、日干支、占时支、昼夜、贵人起处与旬空均取自本盘。","course month_general day_gz hour_branch day_night noble_origin general_rule xunkong day_markers")},
    "xiaoliuren":{
        "palaces":part("六宫依大安、留连、速喜、赤口、小吉、空亡循环排列。以农历月、日、时顺次数至所落宫。","palaces","顺序号 1–6","1"),
        "landing":part("月宫为数月所得，日宫从月宫数日，时宫从日宫数时。三段落宫分别可查。","month_palace day_palace hour_palace hour_branch","字段名","hour_palace")},
    "xiaochengtu":{
        "palace":part("九宫地盘配八方卦，天盘分别取本、之的上下卦及上下互卦。本布局中宫留空。","cells","宫号 1–9","1"),
        "path":part("正推从指定宫出发，按天盘卦到对应地盘宫，列出所经位置与重复落点。","forward_paths","起宫 1–9，中宫无路径","1"),
        "diagram":part("原盘记录本、之卦六位阴阳、动爻及九宫空间排列。","grid center base_bottom_to_top changed_bottom_to_top moving_lines")},
    "yilin":{
        "pair":part("本卦检篇、之卦检栏。两卦序号与变爻位置一并列出。","base target hexagram_pair_numbers differing_lines_bottom_up"),
        "verse":part("本卦篇之卦栏的经校录林辞、原栏题、底本叶码与所见外字。","reference_passage source_chapter chapter_row source_leaf printed_target header_note unresolved_graphs original_glyph_images")},
    "taiyi":{
        "bureau":part("盘式依据所用年计、月计、日计或时计，列积算、阴阳遁、局号及相应纪元说明。","count_mode accumulated_units bureau dun cycle_index epoch origin"),
        "station":part("按十六神所在的站位读出神名，使用本盘实际列出的宫支名。","stations","站位","子"),
        "positions":part("本局太乙、天目、计神、始击所居宫位。宫号采用本方法的宫序。","taiyi_palace sky_eye sky_eye_name plan_spirit strike_spirit strike_spirit_name palaces"),
        "generals":part("主算、客算及主客大将、参将的盘内数值。主客是盘法中的两组，未将其指派给具体当事人。","host_count guest_count host_general host_assistant guest_general guest_assistant"),
        "source_check":part("逐局检查列出与当前底本核对的字段数、差异、缺载字段和使用限制。","source_check")}
}

# The native discussion cases retain the archived four lessons and three transmissions.
# A computed paired view is a separate method and does not supply missing fields here.
RECORDED_LIUREN = {
    **SECTIONS["daliuren"],
    "transmission": part("按原盘次序读取初、中、末传。每传只返回该盘已有的支、天将、六亲等字段。",
                         "transmissions", "初/中/末 或 1–3", "初"),
    "calendar": part("逐案保留原记公历当地时刻、四柱、月将和旬空。", "公历当地时刻 原记四柱 原记月将 原记旬空"),
    "record": part("列出原盘转录范围、复算相合的规则组合及参赛时可见资料与本卷的差异。",
                   "版本说明 可复算组合 输入条件"),
}

ELEMENTS = {"木":("火","土"),"火":("土","金"),"土":("金","水"),"金":("水","木"),"水":("木","火")}
QI_NAMES = "坎坤震巽中乾兑艮离"


FIELD_MEANINGS = dict(
    position="爻序，自下而上",title="爻题",role="世应标记",shi="世爻位置",ying="应爻位置",polarity="爻的阴阳",
    changed="变爻或之卦的同位资料",moving="该爻是否发动",moving_positions="动爻位列表",element="所属五行",
    stem="天干",branch="地支",ganzhi="干支",kin="六亲",six_spirit="本爻所临六神",xun_empty="是否旬空",
    month_branch_relation="与月支的盘内关系",day_branch_relation="与日支的盘内关系",month_element_relation="与月建五行的关系",
    day_element_relation="与日辰五行的关系",motion_relation="动爻及其变爻的关系",palace_element="本卦所属宫的五行",
    base="本卦",target="所之之卦",upper="上卦",lower="下卦",bits_bottom_up="由初爻到上爻的阴阳值",
    usual_6_to_9_value="六、七、八、九爻值",base_text="本卦该位爻辞",changed_text="之卦该位爻辞",
    nuclear="互卦",mutual="互卦",complement="错卦",reversed="综卦",paired_position="对应爻位",
    body="体卦",use="用卦",body_mutual="体一侧的互卦",use_mutual="用一侧的互卦",changed_use="用卦发动后之卦",
    half="三爻卦在六爻中的上、下位置",trigram="八卦名",relation_to_body="以体卦为基准的五行关系",
    month_branch="节令月支",vigorous="此月所属旺卦",weak="此月所属衰卦",
    palace="宫位",sky_stem="天盘干",earth_stem="地盘干",hidden_stem="遁干或隐干，依本方法",star="九星",door="八门",
    sky_god="天盘神",earth_god="地盘神",hosted_sky_stem="寄入该宫的天盘干",hosted_earth_stem="寄入该宫的地盘干",
    hosted_star="寄入该宫的星",zhi_fu="值符星及其落宫",zhi_shi="值使门及其落宫",dun="阴遁或阳遁",
    ju="局数",hour_void_branches="时旬所空且落本宫的地支",horse="该项记录的驿马或马星",direction="方位",
    heaven="地盘上所临的天盘支",earth="地盘支",general="所乘十二天将",five_rat_stem="以日干用五鼠遁所配的干",
    xunkong="所在旬的空支或该支是否落空",n="课序",course="取传所用课式",month_general="月将",noble_origin="本盘起贵人的支位",
    ground="地盘固定卦",sky="本宫所布天盘卦",visited="正推路径经过的宫",repeated="路径首个重复的宫",
    source_chapter="林辞所属本卦篇",chapter_row="本篇的栏序",source_leaf="底本叶码",printed_target="所见原栏题",
    reference_passage="所取栏的林辞",count_mode="太乙计式",bureau="局号",host_count="主算",guest_count="客算",
    host_general="主大将宫",host_assistant="主参将宫",guest_general="客大将宫",guest_assistant="客参将宫",
    source_check="本局核心盘的底本核对",different_fields="与指定底本有差异的字段",unattested_fields="底本未核实的字段",
    formal_core_chart_blocked="本版是否排除此局的正式使用",month_palace="月所落宫",day_palace="日所落宫",hour_palace="时所落宫",
    fly_ganzhi="伏神上同位飞神的纳甲干支",fly_kin="飞神六亲",fly_element="飞神五行",fly_to_hidden="飞神对伏神的五行关系",
    visible="该六亲在本卦明现的爻位",moving_to="动而化为该六亲的爻位",hidden="伏神或该六亲伏藏位置",
    matches_position_polarity="阳爻居奇位或阴爻居偶位",central="是否居下卦或上卦的中位",response="对应爻阴阳相异",
    day_gz="日干支",hour_branch="时支",day_night="本盘所用昼夜别",
    zhi_fu_before_hosting="寄宫前的值符位置",xun_head="时柱所处旬之首",concealed_jia_stem="旬首所遁之六仪",
    hidden_jia="旬首所遁之六仪",before_hosting="本项寄宫之前的宫位",hour_void="时柱旬空标记",
    horse_palace="马星所在宫位",original_star="九星原宫的星",original_door="八门原宫的门",branches="该宫对应的地支",
    source_leaf_note="原底本叶码说明",taiyi_palace="太乙本局所在宫",sky_eye="天目所在位置",plan_spirit="计神所在位置",
    strike_spirit="始击所在位置",station="十六神盘所列站位",spirit="本站的神名",
    compared_fields="与指定底本已比字段数",core_fields_agree_in_this_edition="本版核心数位是否与所对底本相合",
    sky_eye_name="天目所乘神名",strike_spirit_name="始击所乘神名",accumulated_units="按当前计式累计的单位数",
    printed_rows="原盘该宫版面行的转写",center_hosting="本局中宫寄星、寄干情况",
    body_element="体卦五行",use_element="用卦五行",body_half="体卦位于上卦或下卦",use_half="用卦位于上卦或下卦",
    base_relation="本卦体用五行关系",changed_relation="体与变用五行关系",mutual_upper_relation="体与上互卦的五行关系",
    mutual_lower_relation="体与下互卦的五行关系",scope="本盘所用编排范围",general_rule="贵人起例的规则版本")


def existing_fields(facts):
    found=set()
    if isinstance(facts,dict):
        found.update(facts)
        for item in facts.values():
            found.update(existing_fields(item))
    elif isinstance(facts,list):
        for item in facts:
            found.update(existing_fields(item))
    return found


def number(value, limit):
    text=str(value)
    if text not in {str(n) for n in range(1,limit+1)}:
        raise ValueError(f"序号须在 1 至 {limit} 之间")
    return int(text)


def select(method,topic,chart,spec,value):
    present={k:chart[k] for k in spec.fields if k in chart}
    if topic in ("line","six_spirits"):
        rows=present["lines"]
        if topic=="six_spirits":
            rows=[{"position":r["position"],"six_spirit":r["six_spirit"]} for r in rows]
        return rows if value is None else rows[number(value,6)-1]
    if topic=="moving":
        rows=[r for r in chart["lines"] if r["position"] in chart["moving_positions"]]
        if value is None:return rows
        pos=number(value,6)
        return next((r for r in rows if r["position"]==pos),None)
    if topic=="shi_ying":
        rows={role:chart["lines"][chart["base"][key]-1] for role,key in (("世","shi"),("应","ying"))}
        return rows if value is None else rows[str(value)]
    if topic=="hidden":
        if value is None:return chart["hidden"]
        pos=number(value,6)
        return [r for r in chart["hidden"] if r["position"]==pos]
    if topic=="palace" and method.startswith("qimen"):
        if value is None:return chart["palaces"]
        token=str(value).removesuffix("宫")
        pos=QI_NAMES.index(token)+1 if token in list(QI_NAMES) else number(token,9)
        return next((r for r in chart["palaces"] if str(r["palace"]).removesuffix("宫") in (str(pos),QI_NAMES[pos-1])),None)
    if topic=="palace" and method=="xiaochengtu":
        if value is None:return {"cells":chart["cells"],"center":chart["center"]}
        pos=number(value,9)
        return chart["center"] if pos==5 else chart["cells"][str(pos)]
    if topic in ("lesson","transmission","heaven_earth","station","palaces"):
        rows=next(iter(present.values()))
        if value is None:return rows
        if topic in ("lesson","palaces"):return rows[number(value,len(rows))-1]
        if topic=="transmission":
            label={"初":"1","初传":"1","中":"2","中传":"2","末":"3","末传":"3"}.get(str(value),value)
            return rows[number(label,3)-1]
        key="earth" if topic=="heaven_earth" else "station"
        for row in rows:
            if row[key]==str(value):return row
        raise ValueError("该盘没有此站位")
    if len(spec.fields)==1:
        data=present[spec.fields[0]]
        if value is None:return data
        if not isinstance(data,dict):raise ValueError("该分区没有下一级键")
        return data[str(value)]
    return present if value is None else present[str(value)]


def explain_unit(unit, method, case_id, topic="index", value=None):
    topics = RECORDED_LIUREN if method == "daliuren_recorded" else SECTIONS.get(method)
    if topics is None or unit.get("method")!=method or unit.get("case_id")!=case_id:
        raise ValueError("方法与事件必须对应当前已核验题包")
    chart=unit["chart"]
    if isinstance(chart,list):
        if len(chart)!=1 or not isinstance(chart[0],dict) or "chart" not in chart[0]:
            raise ValueError("题包未确定唯一盘面")
        chart=chart[0]["chart"]
    if not isinstance(chart,dict):raise ValueError("盘面须为对象")
    specs={k:v for k,v in topics.items() if any(f in chart for f in v.fields)}
    if method=="taiyi" and chart.get("source_check",{}).get("formal_core_chart_blocked"):
        specs={"source_check":specs["source_check"]}
        if topic not in ("index","source_check"):
            raise ValueError("本局底本核对含未决字段，只能查询 source_check")
    index={k:dict(meaning=v.meaning, selector=v.selector, example=v.example,
                  source_fields=[f for f in v.fields if f in chart]) for k,v in specs.items()}
    if method in ("liuyao","meihua_single","meihua_time"):
        index["five_elements"]=dict(meaning="五行相生与相克的直接关系。",selector="木、火、土、金、水",example="木")
    if topic in ("all","index"):
        if value is not None:raise ValueError("all 或 index 不接受下标")
        if topic=="index":
            meaning="本案所用方法中可按项查询的盘面字段。"
            facts=index
        else:
            meaning="本案已排资料、字段释义与可查询项目。"
            facts={"chart":chart,"topics":index}
            for key in ("casting","calendar"):
                if key in unit and unit[key]!=chart.get(key):facts[key]=unit[key]
            if "five_elements" in index:
                facts["five_elements"]={k:{"所生":v[0],"所克":v[1]} for k,v in ELEMENTS.items()}
    elif topic=="five_elements" and topic in index:
        meaning=index[topic]["meaning"]
        elements={k:{"所生":v[0],"所克":v[1]} for k,v in ELEMENTS.items()}
        if value is not None and str(value) not in elements:
            raise ValueError("五行须为木、火、土、金、水之一")
        facts=elements if value is None else elements[str(value)]
    elif topic in specs:
        meaning=specs[topic].meaning
        try:
            facts=select(method,topic,chart,specs[topic],value)
        except (KeyError,IndexError) as err:
            raise ValueError("该盘分区没有这个标识") from err
    else:raise ValueError("本方法与本案没有该分区")
    fields=existing_fields(facts)
    definitions={k:v for k,v in FIELD_MEANINGS.items() if k in fields}
    if method in ("daliuren","daliuren_recorded") and "hidden_stem" in fields:definitions["hidden_stem"]="所在支的旬遁干"
    if method.startswith("qimen") and "hidden_stem" in fields:definitions["hidden_stem"]="该宫原盘所标暗干"
    if method in ("daliuren","daliuren_recorded"):
        for k,v in (("lower","本课下位的干或支"),("upper","本课上神的地支")):
            if k in fields:definitions[k]=v
    result=dict(method=method,case_id=case_id,topic=topic,meaning=meaning,facts=facts,field_meanings=definitions)
    bench.public_only(result)
    return result


def guide(method, case_id, topic="index", value=None):
    if method == "daliuren_recorded":
        from assist import editions
        edition = editions().get(case_id)
        if edition is None or edition.index[case_id]["method"] != method:
            raise ValueError("当前案号没有大六壬原盘")
        return explain_unit(edition.unit(case_id), method, case_id, topic, value)
    if method not in SECTIONS or not isinstance(case_id,str) or not bench.ID.fullmatch(case_id):
        raise ValueError("方法或案例编号无效")
    if method not in ("liuyao","qimen"):
        pack=Paired(method)
        if case_id not in pack.index:raise ValueError("本方法没有该案的预排盘")
        return explain_unit(pack.unit(case_id),method,case_id,topic,value)
    for edition in bench.read(ROOT/"editions.json")["editions"]:
        path=ROOT/edition["root"]
        raw=(path/"manifest.json").read_bytes()
        if hashlib.sha256(raw).hexdigest()!=edition["manifest_sha256"]:
            raise ValueError("分卷清单摘要不符")
        entry=next((r for r in json.loads(raw)["cases"] if r["id"]==case_id and r["method"]==method),None)
        if entry:
            return explain_unit(bench.Edition(path).unit(case_id),method,case_id,topic,value)
    raise ValueError("本方法没有该案的预排盘")


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--method",choices=(*SECTIONS, "daliuren_recorded"),required=True)
    p.add_argument("--case",required=True)
    p.add_argument("--topic",default="index")
    p.add_argument("--value")
    args=p.parse_args()
    try: result=guide(args.method,args.case,args.topic,args.value)
    except (ValueError, KeyError) as err: p.error(str(err))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
