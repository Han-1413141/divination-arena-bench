"""单盘牌义查询。输入只使用 method、题号以及 chart；不读取其他题包。"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
import re
import unicodedata
from . import marseille, thoth

HERE=Path(__file__).resolve().parent
TAROT=("tarot","tarot_rws")
LEN=("petit_lenormand","lenormand")
MOON=("oracle_cards","moon_oracle")
TRUMPS="The Fool|The Magician|The High Priestess|The Empress|The Emperor|The Hierophant|The Lovers|The Chariot|Strength|The Hermit|Wheel of Fortune|Justice|The Hanged Man|Death|Temperance|The Devil|The Tower|The Star|The Moon|The Sun|Judgement|The World".split("|")
RANKS="Ace Two Three Four Five Six Seven Eight Nine Ten Page Knight Queen King".split()
ZH_RANKS="王牌 二 三 四 五 六 七 八 九 十 侍从 骑士 王后 国王".split()
SUITS={"w":("权杖","Wands","жезлов"),"c":("圣杯","Cups","кубков"),"s":("宝剑","Swords","мечей"),"p":("星币","Pentacles","пентаклей")}
RU_RANKS="туз двойка тройка четвёрка пятёрка шестёрка семёрка восьмёрка девятка десятка паж рыцарь королева король".split()
LEN_EN="Rider|Clover|Ship|House|Tree|Clouds|Snake|Coffin|Bouquet|Scythe|Whip|Birds|Child|Fox|Bear|Stars|Stork|Dog|Tower|Garden|Mountain|Crossroads|Mice|Heart|Ring|Book|Letter|Man|Woman|Lily|Sun|Moon|Key|Fish|Anchor|Cross".split("|")
MOON_WORDS={"牢房":("темница","囚禁人的房间，可指地牢或监牢。"),"锚":("якорь","将船只固定在水域的一种器具。"),
            "圣水":("святая вода","在宗教仪式中被视作神圣的水。"),"塔":("башня","高耸的塔状建筑。"),
            "惩罚":("наказание","对某种行为施加的处罚。")}
SUIT_NOTES={"w":"意志与行动、推动事务的方式","c":"情感、想象与人际回应","s":"观念、辨别、语言及冲突","p":"物质、实际技艺与资源"}
READING={
    "tarot":["先看原记录赋予的位置，再以每张的象征解释该位置。没有指定牌位的牌组按给出的顺序阅读。",
             "观察相邻牌的活动是否相互加强或牵制，同一花色接连出现时，可将它们的共同主题与不同阶段联系起来。",
             "跳牌、底牌、综合牌分别保留原记录的功能。原记录只给等号或括注时，保留这种联系，计算过程与优先次序均以原例为准。"],
    "petit_lenormand":["当代小雷诺曼常以相邻两牌组成短语，先读前一张的对象，再由后一张限定其性质。词序和题面决定组合能否反读。",
             "有三张线性主牌时可以先读相邻二组，再考察中间一张如何衔接前后。原阵另设结果位时按该位作用读。",
             "人物牌的指代以原问约定为准。场上距离、指向、云的明暗侧和镰刀刃口都需要原牌面或原排列的明确信息。"],
    "moon_oracle":["保留原牌次序、底牌与原记录所报的综合牌。词义只解释俄文牌题可直接指代的事物。"]}


def normalized(value):
    return re.sub(r"[\s·–—-]+","",unicodedata.normalize("NFKC",str(value)).casefold().replace("ё","е")).strip()


def tabular(name):
    for line in (HERE/name).read_text(encoding="utf8").splitlines():
        if line and not line.startswith("#"):
            yield line.split("|")


@lru_cache(maxsize=1)
def inventory():
    records={"tarot":{},"petit_lenormand":{}}
    aliases={"tarot":{},"petit_lenormand":{}}
    def register(method,key,row,names):
        records[method][key]=row
        for name in names:
            normalized_name=normalized(name)
            if normalized_name in aliases[method] and aliases[method][normalized_name]!=key:
                raise ValueError("重名 "+str(name))
            aliases[method][normalized_name]=key
    for key,zh,core,reverse,extended in tabular("tarot_zh.tsv"):
        names=[key,zh];suit=None
        if key.isdigit():
            number=int(key); english=TRUMPS[number]
            names.extend([english,english.removeprefix("The "),f"{key}号大牌"])
        else:
            suit,tail=key[0],key[1:]
            index=int(tail)-1 if tail.isdigit() else "pnqk".index(tail)+10
            zn,en,ru=SUITS[suit];english=RANKS[index]+" of "+en
            names.extend([english,RU_RANKS[index]+" "+ru,zn+str(index+1) if index<10 else zn+ZH_RANKS[index]])
            if index==0:names.extend([zn+"一",zn+"A",zn+"首牌"])
            if index==10:names.extend([zn+"侍者",zn+"侍卫"])
            if index==12:names.append(zn+"皇后")
        register("tarot",key,dict(name_zh=zh,name_en=english,theme=core,reversed_reading=reverse,
                 extended_reading=extended,suit_theme=SUIT_NOTES.get(suit),source_ids=["WAITE","BUNNING","REVERSALS"]),names)
    for key,zh,core,extended in tabular("lenormand_zh.tsv"):
        number=int(key)
        register("petit_lenormand",key,dict(name_zh=zh,name_en=LEN_EN[number-1],number=number,theme=core,
               extended_reading=extended,source_ids=["PETIT","PAIR"]),[zh,key,str(number),LEN_EN[number-1]])
    extras={"tarot":{"魔法师":"1","女教主":"2","女皇":"3","教宗":"5","爱人":"6","情人":"6","隐士":"9","倒悬人":"12","吊人":"12",
            "轮盘":"10","命运轮":"10","Колесо Фортуны":"10","审判牌":"20","Judgment":"20","The Last Judgment":"20","力":"8"},
        "petit_lenormand":{"猫头鹰":"12","鸟群":"12","小鸟":"12","Owls":"12","道路":"22","十字路口":"22","选择":"22","老鼠":"23","百合花":"30",
            "男人":"28","女人":"29","房子":"04","太阳牌":"31","星":"16","信件":"27","小孩":"13","船只":"03","狗狗":"18","鲜花":"09","山峰":"21"}}
    for sys,mapping in extras.items():
        aliases[sys].update({normalized(k):v for k,v in mapping.items()})
    return records,aliases


def orientation(mark,raw=""):
    full=normalized(raw)
    value=normalized(mark).replace("_","") if mark is not None else ""
    if value in {"图标正向","图示正向"}:return "图标正向"
    if value in {"图标倒置","图标逆向","图示逆向"}:return "图标倒置"
    if value in {"notmarkedreversed","未标逆位"}:return "未标逆位"
    if any(fragment in full for fragment in ("逆位","reversed")) and not any(fragment in full for fragment in ("未","not")):return "逆位"
    if "正位" in full or value in {"upright","直立","正位"}:return "正位"
    if value in {"reversed","逆位","倒置"}:return "逆位"
    if value in {"notused","原例不分正逆"}:return "原例不分正逆"
    return "未记正逆"


def resolve_method(method):
    if method in TAROT:return "tarot"
    if method in LEN:return "petit_lenormand"
    if method in MOON:return "moon_oracle"
    raise ValueError("未登记的牌系 "+str(method))


def card_entry(method,name,mark=None,deck=None):
    system=resolve_method(method)
    raw=str(name)
    state=orientation(mark,raw)
    base=dict(source_card=raw,orientation=state)
    if system=="moon_oracle":
        code=next((n for n in MOON_WORDS if n==raw.split("（")[0] or MOON_WORDS[n][0]==raw.lower()),None)
        if not code and raw.split("（")[0] in ("囚牢","监牢"): code="牢房"
        if code:
            ru,literal=MOON_WORDS[code]
            base.update(name_zh=("囚牢" if code=="牢房" else code),name_ru=ru,literal_meaning=literal,scope="据该牌俄文题名作词义说明；具体牌版原书释义未核定。",source_ids=["MOON_RECORD","MOON_TITLE","RU_LEXICON"],resolution="title_only")
        else:base.update(scope="原记录牌名；该原牌的释义未核定。")
        return base
    records,alias=inventory()
    stripped=re.sub(r"\s*[（(].*?[）)]","",raw).strip(" ，,")
    stripped=re.sub(r"(?:[，, ]*逆位|[，, ]*正位| reversed| upright)$","",stripped,flags=re.I)
    if system == "tarot" and marseille.deck_family(deck) == "thoth":
        found = thoth.lookup(stripped)
        base.update(deck_family="thoth", deck_as_recorded=deck, orientation_scope=thoth.DECK_NOTE)
        if found is None:
            return dict(base, resolution="unresolved", scope="未能从托特牌名独立定位该牌。")
        return dict(base, resolution="identified", **found)
    extra_note=None
    if system=="tarot" and "宫廷牌" in stripped:
        return dict(**base,name_zh=stripped,source_ids=["WAITE"],suit_theme=SUIT_NOTES["s"] if "宝剑" in stripped else None,
             scope="原答只写宫廷阶级的首字母；具体阶级未定，保留花色与原注方向。",resolution="court_rank_unspecified")
    if system=="tarot" and stripped in {"长矛九","石之王后"}:
        if deck and ("Роща Фей" in str(deck) or "Celtic Fairies" in str(deck)):
            stripped={"长矛九":"权杖九","石之王后":"星币王后"}[stripped]
            extra_note="按凯尔特仙灵塔罗的花色对应表对读，长矛对应权杖、石对应星币。原画面沿用本牌组。"
        else:
            return dict(**base,scope="保留版本专用花色名称；牌组未定。",resolution="specific_suit_unresolved")
    key=alias[system].get(normalized(stripped))
    rws_numeral=None
    if system=="tarot" and marseille.deck_family(deck)=="rws":
        roman=re.fullmatch(r"[IVX]+",stripped,re.I)
        if roman:
            rws_numeral=marseille.ROMAN.get(stripped.upper())
            if rws_numeral is not None:key=str(rws_numeral)
    if system=="tarot" and marseille.deck_family(deck)=="marseille":
        key=marseille.resolve_number_or_french(stripped,key)
        if key is not None:
            result=dict(**base,key=key,name_zh=records[system][key]["name_zh"],
                name_en=records[system][key]["name_en"],deck_family="marseille",deck_as_recorded=deck,
                source_ids=marseille.SOURCES.copy(),resolution="identified",**marseille.explanation(key))
            if "trump_number" in result:
                result["key"]="mat" if result["trump_number"] is None else str(result["trump_number"])
            result["orientation_scope"]={"图标正向":"以公布的牌图正向读图。实体牌摆向未另记。",
                "图标倒置":"公布的牌图倒置，实体牌摆向未另记。",
                "逆位":"原记倒置。开放图像读法按与周边牌的相对方向理解。",
                "正位":"按原记正位读图。"}.get(state,"朝向依原盘记录，图像读法保留原位和相邻关系。")
            return result
    if key is None:return dict(**base,resolution="unresolved",scope="该名称未能与本牌系核对。")
    ref=records[system][key]
    base.update(key=key,name_zh=ref["name_zh"],name_en=ref["name_en"],core_meaning=ref["theme"],extended_meaning=ref["extended_reading"],
                source_ids=ref["source_ids"],resolution="identified")
    if system=="tarot":
        if rws_numeral is not None:
            base["trump_number"]=rws_numeral
            base["deck_family"]="rws"
        if state=="逆位":base["reading_for_orientation"]=ref["reversed_reading"]
        elif state in ("正位","原例不分正逆"):base["reading_for_orientation"]=ref["theme"]
        else:base["orientation_alternatives"]={"正向参考":ref["theme"],"逆向参考":ref["reversed_reading"]}
        base["suit_theme"]=ref["suit_theme"]
        if extra_note:base["deck_suit_note"]=extra_note;base["source_ids"]=[*base["source_ids"],"CELTIC_FAIRIES"]
    else:
        base["number"]=ref["number"]
        if state=="逆位":base["orientation_scope"]="原盘有倒置记号；本参考体系以相邻牌与原位关系为主，未规定通用反义。"
    return base


def deck_notes(method,deck):
    if method=="moon_oracle":return "按原答牌名说明。此为独立神谕卡体系，出版版次须按原证据确定。"
    if method=="petit_lenormand":return "小雷诺曼36张图符法，鸟类、人物、朝向及扑克牌角标在各版本有差异。只按原记可辨细节使用。"
    if marseille.deck_family(deck)=="marseille":return "依马赛图式和通行牌序。VIII 为正义，XI 为力量；Le Mat 通常无编号。这里未指定某一副历史印本。"
    if marseille.deck_family(deck)=="thoth":return thoth.DECK_NOTE
    if not deck:return "原盘未登记牌组。采用韦特–史密斯通行牌名作参考，图像描述指该参考版。"
    text=str(deck)
    if "Pagan Cats" in text or "黑猫" in text:return "原牌组采用猫的图像；此处象征按对应韦特–史密斯牌作比较，原图的人物、动作、服饰和方向须另核。"
    if "雷诺曼塔罗" in text:return "雷诺曼塔罗是塔罗牌组。按塔罗牌名对读，保留版本独立的画面和题名。"
    if "韦特" in text or "韋特" in text or "Уэйта" in text or "Waite" in text:
        return "参照韦特–史密斯图像与现代教学读法。原记录的牌组名称和可能的简称见 deck_as_recorded。"
    return "牌义以韦特–史密斯同名牌作参照。异版的形象、颜色、构图、指向和牌面细节须依实际版本。"


def position_meaning(role):
    title=str(role or "")
    if "结果" in title or "结果位" in title:return "该位置按原阵用于看所问事项的归结。"
    if "底牌后括注" in title:return "原答在底牌之后加括注，能确定其与底牌相连。"
    if "底牌" in title:return "从牌堆底部取出的另张牌。是否作背景须看本例记法。"
    if "综合" in title or "合成" in title or "归结" in title:return "原答用这张牌综合前文，仅按所报牌名对读。"
    if "跳出" in title or "跳牌" in title:return "洗牌或抽牌过程中自行跳出，独立于主牌序。"
    if "等号" in title or "括注" in title:return "原答另加的附牌，附牌的运算或权重须有原记录才可确定。"
    if "过去" in title:return "此位用于回看较早情况。"
    if "现在" in title:return "此位用于描述当下处境。"
    if "未来" in title:return "此位用于讨论随后发展。"
    if any(word in title for word in ("大小","用途","材料","形状","颜色","物名","名称","元素","数量","目的","单件","意义")):
        return "按原题命名的观察维度解读此组牌。"
    return "仅沿用原记次序或原位，逐张的具体职责以出题记录为准。"


def published_spread(system,chart):
    """按公开图标或同帖文字记录排成组。只读该盘的发题字段。"""
    deck=chart.get("deck")
    family=marseille.deck_family(deck)
    if "positions" in chart:groups=chart["positions"]
    elif isinstance(chart.get("spread"),list):groups=chart["spread"]
    else:groups=chart["groups"]
    distinctions={"unknown":"实际版本未注明。下列花色与牌名以现代通行语义为参照。",
        "golden_dawn_named":"原帖记 Golden Dawn Tarot。保留原记阶级和牌名，未把该名称扩展为某一作者、印次或宫廷制度。",
        "pictorial_key_named":"原帖记 Pictorial Key Tarot。出版社将这一作品列为 Davide Corsi 绘制的独立牌组，牌义按所记名称对读。",
        "rws":"原帖明记韦特或 RW，牌义采用韦特–史密斯参考体系。",
        "marseille":"按马赛系统解释。牌号与图式以历史存本和现代马赛参考图为据，论坛没有指定该副牌的印次。"}
    result=[]
    offset=0
    for group in groups:
        role=group.get("position",group.get("label",group.get("role")))
        if not role or not isinstance(group.get("cards"),list):
            raise ValueError("共用牌组缺原位名称或牌名列表")
        entries=[]
        for i,item in enumerate(group["cards"],1):
            if isinstance(item,dict):
                name=item["name"]
                mark=item.get("orientation") or item.get("orientation_as_reported")
                original_pos=item.get("position",i)
            else:
                name=item
                mark=chart.get("orientation")
                original_pos=i
            entry=card_entry(system,name,mark,deck)
            if entry.get("resolution")!="identified":raise ValueError("共用牌阵存在未识别的牌名 "+str(name))
            key=entry["key"]
            category="大阿尔卡那" if key.isdigit() else ("小阿尔卡那·点数牌" if key[1:].isdigit() else "小阿尔卡那·宫廷牌")
            entry.update(card_category=entry.get("card_category",category),deck_family=family,deck_as_recorded=deck,
                group_position=i,position_as_recorded=original_pos,sequence_in_record=offset+i,role_as_recorded=role)
            if entry["orientation"] in ("图标正向","图标倒置"):
                entry.update(orientation_source="论坛公开图标",physical_orientation="未另记")
                if family not in ("marseille", "thoth"):
                    ref=inventory()[0]["tarot"][key]
                    entry.pop("orientation_alternatives",None)
                    entry["reading_for_shown_icon"]=ref["theme"] if entry["orientation"]=="图标正向" else ref["reversed_reading"]
            else:entry.update(orientation_source="发题文字",physical_orientation=entry["orientation"])
            if family=="pictorial_key_named":entry["source_ids"]=[*entry["source_ids"],"CORSI_DECK"]
            if family=="rws" and key.isdigit():
                entry["trump_number"]=int(key)
            if family in ("unknown","golden_dawn_named","pictorial_key_named","other_named"):
                entry["reference_image_context"]="图像延伸所据为韦特–史密斯同名参考牌；原帖只提供本牌组的牌名。"
            entries.append(entry)
        result.append(dict(role_as_recorded=role,position_meaning=position_meaning(role),deck_as_recorded=deck,
            deck_family=family,deck_note=distinctions.get(family,deck_notes(system,deck)),cards=entries))
        offset+=len(entries)
    return result


def explain_chart(system,chart):
    if system=="tarot" and ("orientation_as_published" in chart or isinstance(chart.get("spread"),list)
            or any(isinstance(g,dict) and "label" in g for g in chart.get("groups",[]))):
        return published_spread(system,chart)
    output=[]
    def add(role,value,deck=None,global_mark=None):
        values=value if isinstance(value,list) else [value]
        entries=[]
        for item in values:
            if isinstance(item,dict):
                label=item.get("name") or item.get("card") or item.get("zh") or item.get("ru")
                if label is None:raise ValueError("牌位缺少可辨牌名")
                entry=card_entry(system,label,item.get("orientation_as_reported", item.get("orientation",global_mark)),deck)
                if item.get("position") is not None:
                    entry["position_as_recorded"]=item["position"]
                    entry["position_meaning"]=position_meaning(item["position"])
                if item.get("listed_position") is not None:entry["listed_position"]=item["listed_position"]
            else:entry=card_entry(system,item,global_mark,deck)
            entries.append(entry)
        if not entries:return
        output.append(dict(role_as_recorded=role,position_meaning=position_meaning(role),deck_as_recorded=deck,deck_note=deck_notes(system,deck),cards=entries))
    def parse(c,inherited_deck=None):
        dk=c.get("deck_as_recorded",c.get("deck",c.get("牌组",c.get("deck_family_zh",inherited_deck))))
        mark=c.get("orientation",c.get("正逆位"))
        if "cards_in_source_order" in c:
            add("原记主牌顺序",c["cards_in_source_order"],dk,mark)
            for other in c.get("additional_cards",[]):
                add(other.get("role_as_recorded","附牌"),other,dk,mark)
            return
        if "按原问顺序" in c:
            for part in c["按原问顺序"]:add(part["位置"],part["牌"],dk,mark)
            return
        if "positions" in c:
            for part in c["positions"]:add(part["position"],part["cards"],dk,mark)
            return
        if "groups" in c:
            groups=c["groups"]
            if groups and "listed_positions" in groups[0]:
                by_pos={row["listed_position"]:row for row in c["cards"]}
                covered=set()
                for part in groups:
                    add(part["role"],[by_pos[i] for i in part["listed_positions"]],dk,mark);covered.update(part["listed_positions"])
                for pos in sorted(by_pos.keys()-covered):add(by_pos[pos].get("position","原盘附牌"),by_pos[pos],dk,mark)
            else:
                combined=[]
                for part in groups:
                    add(part["position"],part["cards"],dk,mark);combined.extend(part["cards"])
                if "cards" in c and combined!=c["cards"]:raise ValueError("原牌序与牌组不一致")
        elif "cards" in c or "cards_in_order" in c:
            add("原记牌序",c.get("cards",c.get("cards_in_order")),dk,mark)
        elif "按原记录的牌序" in c or "所问元素" in c:
            for field in ("按原记录的牌序","所问元素"):
                if field in c:add(field,c[field],dk,mark)
        elif "莱德–韦特塔罗" in c:
            for deck_name in ("莱德–韦特塔罗","雷诺曼塔罗"):
                for label,values in c.get(deck_name,{}).items():add(label,values,deck_name,mark)
        else:raise ValueError("无法识别本盘的牌阵结构 "+str(list(c)))
        for key,title in (("bottom_card","底牌"),("final_card","原记录等号后附牌"),("quintessence_as_reported","原记综合牌")):
            if key in c:add(title,c[key],dk,mark)
    parse(chart)
    return output


def explain_unit(unit):
    system=resolve_method(unit["method"])
    raw_chart=unit["chart"]
    question_ids=[q["id"] for q in unit.get("form",{}).get("questions",[])]
    if "by_question" in raw_chart:
        mapping={key:raw_chart["by_question"][key] for key in question_ids} if question_ids else raw_chart["by_question"]
    elif question_ids and all(qid in raw_chart for qid in question_ids):
        mapping={key:raw_chart[key] for key in question_ids}
    else:
        mapping={qid:raw_chart for qid in (question_ids or ["shared"])}
    per_question = {qid:explain_chart(system,c) for qid,c in mapping.items()}
    # 本卷两问同时出示：共同切牌，后两组依次为两道原问各自的牌。
    labels = raw_chart.get("positions",raw_chart.get("spread"))
    if system=="tarot" and len(question_ids)>1 and isinstance(labels,list) and len(labels)==len(question_ids)+1:
        first_label=labels[0].get("position",labels[0].get("role",""))
        if first_label.startswith("切牌时看到") and all(len(v)==len(labels) for v in per_question.values()):
            per_question={qid:[per_question[qid][0],per_question[qid][i+1]] for i,qid in enumerate(question_ids)}
    return dict(version="card-reference-1.0.0",method=system,position_guide=
        "原记牌位决定解释对象；顺序号只表示先后。没有指定过去、现在、未来等位置时，保留原始顺序。",
        combination_rules=READING[system],by_question=per_question)
