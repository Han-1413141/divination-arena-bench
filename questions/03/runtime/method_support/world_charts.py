"""从公开的事前材料制盘；不取随机数、不访问网络、不读取评委材料。"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from itertools import combinations
import json
import math
from pathlib import Path
import re

ROLES = {"western_natal":"birth", "western_horary":"question", "western_electional":"candidate_time",
         "western_mundane":"documented_event", "western_sport":"kickoff"}
METHODS = {**dict(zip(ROLES, ("西洋本命占星","西洋卜问占星","西洋择时占星","西洋时事占星","西洋赛事占星"))),
           "geomantic_shield":"欧洲地占盾盘（十五图）", "runes":"长老弗萨克符文（题源实录）",
           "runes_old_english":"古英语符文诗字名对照", "lenormand_grand_tableau":"小雷诺曼三十六张大牌阵"}
SIGNS="白羊 金牛 双子 巨蟹 狮子 处女 天秤 天蝎 射手 摩羯 水瓶 双鱼".split()
RULERS="Mars Venus Mercury Moon Sun Mercury Venus Mars Jupiter Saturn Saturn Jupiter".split()
BODIES="Sun Moon Mercury Venus Mars Jupiter Saturn".split()
ASPECTS={0:"合",60:"六合",90:"四分",120:"三分",180:"冲"}
FIGURES=dict(zip("1111 2222 1222 2221 2122 2212 1211 1121 2121 1212 2112 1221 2111 1112 2211 1122".split(),
  ["Via","Populus","Laetitia","Tristitia","Rubeus","Albus","Puella","Puer","Acquisitio","Amissio",
   "Conjunctio","Carcer","Caput Draconis","Cauda Draconis","Fortuna Major","Fortuna Minor"]))
# 诗节索引与本版自译主题。末列是早期字母常用现代识别名，不把它作为古英语字名。
RUNE_ROWS = [
 ("ᚠ","Feoh","财物与分赠","Fehu","ᚠ"),("ᚢ","Ur","长角的原牛","Uruz","ᚢ"),
 ("ᚦ","Þorn","扎人的刺；古诺尔斯对应诗名 Thurs 指巨人","Thurisaz","ᚦ"),
 ("ᚩ","Os","言语的来源；本版英译作口","Ansuz","ᚨ"),("ᚱ","Rad","乘马远行","Raidho","ᚱ"),
 ("ᚳ","Cen","照明的火把；与古诺尔斯诗 Kaun 的疮疡意象有别","Kenaz","ᚲ"),
 ("ᚷ","Gyfu","赠与及援助","Gebo","ᚷ"),("ᚹ","Wynn","丰足与欢乐","Wunjo","ᚹ"),
 ("ᚻ","Hægl","冰雹落下后化水","Hagalaz","ᚺ"),("ᚾ","Nyd","困顿和需要","Nauthiz","ᚾ"),
 ("ᛁ","Is","寒冰与光滑表面","Isa","ᛁ"),("ᛄ","Ger","一年收成","Jera","ᛃ"),
 ("ᛇ","Eoh","紫杉","Eihwaz","ᛇ"),("ᛈ","Peorð","酒厅中众人游戏欢笑；词本义未定","Perthro","ᛈ"),
 ("ᛉ","Eolh-secg","湿地锐利的草；早期字名重建有争议","Algiz","ᛉ"),
 ("ᛋ","Sigel","航海者盼望的太阳","Sowilo","ᛊ"),("ᛏ","Tir","夜间可靠的天上标志；北欧同源名关联神 Týr","Tiwaz","ᛏ"),
 ("ᛒ","Beorc","枝叶繁盛的桦树","Berkano","ᛒ"),("ᛖ","Eh","马","Ehwaz","ᛖ"),
 ("ᛗ","Man","人及亲族","Mannaz","ᛗ"),("ᛚ","Lagu","摇荡舟船的海","Laguz","ᛚ"),
 ("ᛝ","Ing","人物 Ing 与渡海出行","Ingwaz","ᛜ"),("ᛟ","Eþel","故土与家产","Othala","ᛟ"),
 ("ᛞ","Dæg","白昼与光明","Dagaz","ᛞ"),("ᚪ","Ac","橡树与渡海之船",None,None),
 ("ᚫ","Æsc","高而坚固的梣树",None,None),("ᚣ","Yr","骑者的军具；所指有不同解释",None,None),
 ("ᛡ","Iar","在水与陆地觅食的动物；所指有不同解释",None,None),("ᛠ","Ear","肉身回归土地",None,None)]
ELDER={r[3]:r for r in RUNE_ROWS if r[3]}
OLD={r[1]:r for r in RUNE_ROWS}
ELDER_NOTES={
 "Fehu":"重建名通常释为牲畜或动产，北欧符文诗亦谈财富。","Uruz":"早期字名有异释；古英语诗对应原牛。",
 "Thurisaz":"通常联系巨人，古英语对应诗节用刺。","Ansuz":"通常联系神；古英语对应诗节以言语为中心。",
 "Raidho":"常释为骑行或旅程。","Kenaz":"字名重建有异说；古英语是火把，北欧符文诗是疮疡。",
 "Gebo":"通常释为馈赠。","Wunjo":"通常释为喜乐。","Hagalaz":"通常释为冰雹。",
 "Nauthiz":"通常释为需要或困境。","Isa":"通常释为冰。","Jera":"通常释为年或收成。",
 "Eihwaz":"通常联系紫杉。","Perthro":"本义未定，酒厅游戏只见于对应的古英语诗节。",
 "Algiz":"早期字名和本义未定，常见的麋鹿说不能取代古英语诗节。","Sowilo":"通常释为太阳。",
 "Tiwaz":"通常联系日耳曼神名，古诺尔斯对应 Týr。","Berkano":"通常联系桦树。","Ehwaz":"通常释为马。",
 "Mannaz":"通常释为人。","Laguz":"通常释为水或湖。","Ingwaz":"通常联系名字 Ing。",
 "Othala":"通常释为继承的家庭产业或故土。","Dagaz":"通常释为白日。"}
CARDS="骑士 三叶草 船 房屋 树 云 蛇 棺材 花束 镰刀 鞭子 鸟 孩子 狐狸 熊 星星 鹳 狗 塔 花园 山 岔路 鼠 心 戒指 书 信 男士 女士 百合 太阳 月亮 钥匙 鱼 锚 十字架".split()

def fields(obj, required=(), optional=()):
    if type(obj) is not dict:
        raise ValueError("输入必须是 JSON 对象")
    missing=set(required)-obj.keys()
    extra=obj.keys()-set(required)-set(optional)
    if missing or extra:
        raise ValueError(f"缺失字段 {sorted(missing)}；未知字段 {sorted(extra)}")

def number(x, low, high, label):
    if type(x) not in (int,float) or not math.isfinite(x) or not low<=x<=high:
        raise ValueError(f"{label} 必须在 [{low},{high}] 内")
    return float(x)

def longitude(value):
    angle=number(value,0,360,"黄经")
    if angle==360: raise ValueError("黄经范围为 [0,360)")
    return angle

def rounded(value):
    return round(value,7)

def signed(a):
    return (a+180)%360-180

def placement(value):
    index=int(value//30)
    return {"longitude_deg":rounded(value),"sign":SIGNS[index],"degree_in_sign":rounded(value%30),
            "domicile_ruler":RULERS[index]}

def house_for(value,cusps):
    for i,start in enumerate(cusps):
        if (value-start)%360 < (cusps[(i+1)%12]-start)%360:
            return i+1
    raise ValueError("无法从宫头确定宫位")

def validate_cusps(values):
    if type(values) is not list or len(values)!=12: raise ValueError("须按一至十二宫给全宫头")
    cusps=[longitude(v) for v in values]
    arcs=[(cusps[(i+1)%12]-v)%360 for i,v in enumerate(cusps)]
    if min(arcs)<=0 or not math.isclose(sum(arcs),360,abs_tol=1e-7):
        raise ValueError("十二个宫头须按黄道顺序恰绕一圈")
    return cusps

def ephemeris(args):
    try:
        from .world_vendor import astronomy_engine as astro
    except ImportError:
        from world_vendor import astronomy_engine as astro
    fields(args,["time_role","datetime","latitude","longitude","house_system"],["orb_degrees"])
    if not isinstance(args["datetime"],str) or "T" not in args["datetime"]:
        raise ValueError("datetime须含当地时刻及UTC偏移")
    local=datetime.fromisoformat(args["datetime"])
    if local.utcoffset() is None: raise ValueError("datetime 需要明确 UTC 偏移")
    utc=local.astimezone(timezone.utc)
    if not 1900<=utc.year<=2100: raise ValueError("本版星历适用范围1900—2100公历年")
    lat=math.radians(number(args["latitude"],-65,65,"地理纬度"))
    lon=number(args["longitude"],-180,180,"东经为正的经度")
    t=astro.Time.Make(utc.year,utc.month,utc.day,utc.hour,utc.minute,utc.second+utc.microsecond/1e6)
    theta=math.radians((astro.SiderealTime(t)*15+lon)%360)
    rot=astro.Rotation_EQD_ECT(t).rot
    cos_eps,sin_eps=rot[1][1],rot[2][1]
    # 每个分宫大圆过地平北点和指定的天赤道等分点。两平面交线投影回黄道。
    def regio(house):
        alpha=theta+math.radians((house-10)*30)
        return math.degrees(math.atan2(math.sin(alpha),
            math.cos(alpha)*cos_eps+math.tan(lat)*math.sin(theta-alpha)*sin_eps))%360
    asc,mc=regio(1),regio(10)
    hs=args["house_system"]
    if hs=="Regiomontanus": cusps=[regio(i) for i in range(1,13)]
    elif hs=="whole_sign": cusps=[(math.floor(asc/30)*30+30*i)%360 for i in range(12)]
    else: raise ValueError("时地起盘支持 Regiomontanus 或 whole_sign")
    values={}
    for name in BODIES:
        body=getattr(astro.Body,name)
        def coords(at):
            return astro.Ecliptic(astro.GeoVector(body,at,True))
        pos=coords(t)
        speed=signed(coords(t.AddDays(.01)).elon-coords(t.AddDays(-.01)).elon)/.02
        values[name]={"longitude":pos.elon,"latitude":pos.elat,"speed":speed}
    return values,cusps,{"asc":asc,"mc":mc}, {"mode":"computed_from_time_place","engine":"Astronomy Engine 2.1.19",
       "utc":utc.isoformat(),"latitude":args["latitude"],"longitude":lon,"time_role":args["time_role"],
       "house_system":hs,"zodiac":"tropical_geocentric_true_ecliptic_of_date","speed":"中心差分 ±0.01 日"}

def recorded_astro(args):
    fields(args,["time_role","planets","zodiac"],["cusps","house_system","angles","orb_degrees"])
    if args["zodiac"]!="tropical": raise ValueError("当前录盘版本限 tropical")
    values=args["planets"]
    if type(values) is not dict or (not values and not args.get("angles") and not args.get("cusps")) or set(values)-set(BODIES):
        raise ValueError("planets 须填写已记录的七曜；用 Sun/Moon/Mercury/Venus/Mars/Jupiter/Saturn 标识")
    p={}
    for name,r in values.items():
        fields(r,["longitude"],["speed","latitude"])
        p[name]={"longitude":longitude(r["longitude"])}
        if "speed" in r:p[name]["speed"]=number(r["speed"],-30,30,"黄经日行度")
        if "latitude" in r:p[name]["latitude"]=number(r["latitude"],-90,90,"黄纬")
    if ("cusps" in args)!=("house_system" in args):raise ValueError("宫头与宫制名称须一并记录")
    if "cusps" in args and args["house_system"] not in ("Regiomontanus","whole_sign","Placidus","equal","unspecified_in_source"):
        raise ValueError("未识别的原载宫制")
    angles=args.get("angles",{});fields(angles,[],["asc","mc"])
    cusps=validate_cusps(args["cusps"]) if "cusps" in args else None
    return p,cusps,{k:longitude(v) for k,v in angles.items()}, {
        "mode":"recorded_degrees","time_role":args["time_role"],"zodiac":"tropical",
        "house_system":args.get("house_system"),"missing_bodies":[n for n in BODIES if n not in p]}

def astrology(method,args):
    if args.get("time_role")!=ROLES[method]:
        raise ValueError(f"{method} 需要 time_role={ROLES[method]}")
    planets,cusps,angles,basis=recorded_astro(args) if "planets" in args else ephemeris(args)
    orb=number(args.get("orb_degrees",6),0,15,"统一相位容许度")
    positions={}
    for name in BODIES:
        if name not in planets:continue
        r=planets[name]; value=r["longitude"];speed=r.get("speed")
        positions[name]={**placement(value),"latitude_deg":r.get("latitude"),
          "house_by_longitude":house_for(value,cusps) if cusps else None,"speed_deg_per_day":None if speed is None else rounded(speed),
          "motion":None if speed is None else ("retrograde" if speed<0 else "direct" if speed>0 else "stationary")}
    pairs=[]
    for first,second in combinations(positions,2):
        a,b=planets[first],planets[second];d=signed(b["longitude"]-a["longitude"]); sep=abs(d)
        target=min(ASPECTS,key=lambda k:abs(k-sep)); err=sep-target
        motion=None
        if abs(err)<1e-9: motion="exact"
        elif "speed" in a and "speed" in b:
            derivative=(1 if d>=0 else -1)*(b["speed"]-a["speed"])
            motion="applying" if err*derivative<0 else "separating" if err*derivative>0 else "stationary"
        pairs.append({"bodies":[first,second],"separation_deg":rounded(sep),"nearest_major_aspect":ASPECTS[target],
            "angle_deg":target,"difference_deg":rounded(abs(err)),"within_orb":abs(err)<=orb+1e-10,"motion":motion})
    return {"basis":basis,"positions":positions,"angles":{k:placement(v) for k,v in angles.items()},
         "house_cusps":[{"house":i+1,**placement(v)} for i,v in enumerate(cusps or [])],
         "orb_degrees":orb,"aspect_pairs":pairs}

def geomancy(args):
    if "mothers" in args:
        fields(args,["mothers"]);m=args["mothers"]
        if type(m) is not list or len(m)!=4 or any(type(x) is not str or x not in FIGURES for x in m):
            raise ValueError("须提供四母，顺序为第一至第四母，每母从顶到底四行1/2")
        mothers=list(m);mode="recorded_mothers"
    else:
        fields(args,["line_counts"]); rows=args["line_counts"]
        if type(rows) is not list or len(rows)!=16 or any(type(x) is not int or x<1 for x in rows):
            raise ValueError("须提供事前记录的十六个正整数点数")
        marks=''.join("1" if x%2 else "2" for x in rows)
        mothers=[marks[i:i+4] for i in range(0,16,4)];mode="recorded_16_counts"
    figures=mothers+[''.join(col) for col in zip(*mothers)]
    derivations=[[] for _ in range(4)]+[[1,2,3,4] for _ in range(4)]
    for first,second in [(1,2),(3,4),(5,6),(7,8),(9,10),(11,12),(13,14)]:
        figures.append(''.join("2" if x==y else "1" for x,y in zip(figures[first-1],figures[second-1])))
        derivations.append([first,second])
    titles=["母图"]*4+["子图"]*4+["侄图"]*4+["右证人","左证人","判官"]
    return {"basis":mode,"orientation":"第一至第四母依序输入，每图从顶到底", "figures":[
      {"position":i,"role":titles[i-1],"dot_rows":pattern,"name":FIGURES[pattern],"parents":parents}
      for i,(pattern,parents) in enumerate(zip(figures,derivations),1)]}

def runes(method,args):
    fields(args,["draws"]);draws=args["draws"]
    if type(draws) is not list or not 1<=len(draws)<=256:raise ValueError("须录入原题的投符记录")
    result=[]
    for d in draws:
        fields(d,["name","orientation"],["option"])
        name=d["name"];orientation=d["orientation"]
        if type(name) is not str or orientation not in ("reversed","upright","unmarked","not_used"):
            raise ValueError("须给出符名及明确记录的朝向，未标记用 unmarked")
        lex=ELDER if method=="runes" else OLD
        if name not in lex:raise ValueError("符名不属于本版字表："+name)
        oldglyph,oldname,meaning,elder,elderglyph=lex[name]
        item={"name_as_recorded":name,"glyph":elderglyph if method=="runes" else oldglyph,
             "orientation_as_recorded":orientation,"old_english_name":oldname,"old_english_glyph":oldglyph,
             "poem_stanza":RUNE_ROWS.index(lex[name])+1,"old_english_stanza_motif":meaning}
        if method=="runes":item["elder_name_note"]=ELDER_NOTES[name]
        if "option" in d:
            if type(d["option"]) is not str or not d["option"].strip(): raise ValueError("候选标签须为非空字符串")
            item["option"]=d["option"]
        result.append(item)
    return {"basis":"recorded_draws_and_textual_lookup","tradition":"Elder Futhark — modern names with separately identified Old English parallels" if method=="runes" else "Old English Rune Poem (Dickins 1915)",
        "orientation_note":"unmarked 表示原记录未注明。诗中没有正逆占义，也未规定材料或选项对应关系。",
        "draws":result}

def tableau(args):
    fields(args,["order","bottom_row_start"])
    order=args["order"]; start=args["bottom_row_start"]
    if type(order) is not list or any(type(x) is not int for x in order) or sorted(order)!=list(range(1,37)):
        raise ValueError("order 须是1至36各一次的实录牌序")
    if type(start) is not int or start not in range(1,6):raise ValueError("须记录末四牌在八列中的起始列（1至5）")
    seats=[(1+i//8,1+i%8) for i in range(32)]+[(5,start+i) for i in range(4)]
    grid=dict(zip(seats,order)); out=[]
    for card,(row,col) in zip(order,seats):
        neighbors=[v for (r,c),v in grid.items() if (r,c)!=(row,col) and abs(r-row)<=1 and abs(c-col)<=1]
        out.append({"id":card,"card_name":CARDS[card-1],"row":row,"column":col,"adjacent_ids":neighbors})
    return {"basis":"recorded_deal_computed_positions","rows":[8,8,8,8,4],"bottom_row_start":start,"positions":out}

def build(method:str,inputs:dict)->dict:
    if type(inputs) is not dict:raise ValueError("inputs须为对象")
    if method in ROLES:result=astrology(method,inputs)
    elif method=="geomantic_shield": result=geomancy(inputs)
    elif method in ("runes","runes_old_english"):result=runes(method,inputs)
    elif method=="lenormand_grand_tableau":result=tableau(inputs)
    else:raise ValueError("不支持的术数："+str(method))
    return {"method":method,"edition":"world-charts-1","chart":result}

def explain_unit(unit:dict)->dict:
    """按公开单元生成符文对照或西洋卜问原盘的查阅说明。"""
    if type(unit) is not dict:raise ValueError("unit须为对象")
    if (unit.get("method") == "western_horary" and isinstance(unit.get("chart"), dict)
            and "起盘依据" in unit["chart"]):
        if __package__:
            from .native_horary import explain
        else:
            from native_horary import explain
        return explain(unit)
    if unit.get("method")!="runes":return {}
    records=unit.get("chart")
    if not isinstance(records,dict):raise ValueError("缺少符文分题投符记录")
    by_question={}
    for question in unit["form"]["questions"]:
        qid=question["id"];chart=records[qid]
        draws=[]
        for d in chart["draws"]:
            text=d.get("rune_as_recorded",d.get("rune"))
            if not isinstance(text,str):raise ValueError("缺原载符名")
            m=re.fullmatch(r'([A-Za-z]+)(?:[（(](逆位|正位)[）)])?',text)
            if not m:raise ValueError("未识别的原载符文："+text)
            name=m[1];direction={None:"unmarked","逆位":"reversed","正位":"upright"}[m[2]]
            draws.append({"name":name,"orientation":direction,"option":d["option"]})
        if sorted(d["option"] for d in draws)!=sorted(question["options"]):
            raise ValueError("投符记录与本问候选材料不一致")
        by_question[qid]=runes("runes",{"draws":draws})
    return {"rune_reference_by_question":by_question}

def lookup(packet:dict,section:str,selector=None):
    """对一个已排盘的已公开字段作本地查询。selector 可给星体、两星、宫号、图号、牌号、候选标签。"""
    chart=packet["chart"]
    if packet.get("method") == "western_horary" and "起盘依据" in chart:
        if __package__:
            from .native_horary import lookup as native_lookup
        else:
            from native_horary import lookup as native_lookup
        return native_lookup(packet, section, selector)
    allowed={"positions","angles","house_cusps","aspect_pairs","figures","draws"}
    if section not in allowed or section not in chart:raise ValueError("此盘无该查询项目")
    rows=chart[section]
    if selector is None:return rows
    if isinstance(rows,dict):
        if selector not in rows:raise ValueError("未载该星体或角点")
        return rows[selector]
    if section=="aspect_pairs":
        names=selector.split(",")
        if len(names)!=2 or names[0]==names[1]:raise ValueError("相位查询示例 Sun,Moon")
        return [r for r in rows if set(r["bodies"])==set(names)]
    if section=="draws": return [r for r in rows if r.get("option")==selector or r.get("name_as_recorded")==selector]
    field={"house_cusps":"house","figures":"position","positions":"id"}[section]
    return [r for r in rows if str(r[field])==str(selector)]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("method",choices=[*METHODS,"explain-unit","query","list"])
    ap.add_argument("input_json",nargs="?")
    ap.add_argument("--section");ap.add_argument("--selector")
    a=ap.parse_args()
    if a.method=="list":result=METHODS
    else:
        if not a.input_json:ap.error("需要 UTF-8 输入文件")
        obj=json.loads(Path(a.input_json).read_text(encoding="utf-8-sig"))
        if a.method=="explain-unit":result=explain_unit(obj)
        elif a.method=="query":result=lookup(obj,a.section,a.selector)
        else:result=build(a.method,obj)
    print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))

if __name__=="__main__":main()
