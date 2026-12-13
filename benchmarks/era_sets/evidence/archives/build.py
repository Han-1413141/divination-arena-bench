"""Create chronology records from public archives, with no access to scorer data."""
import argparse
import csv
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
def build(root):
    out = []
    def data(f):
        return json.loads((root/f).read_text("utf-8-sig"))
    def add(case, path, pointer, method, era, kind, pool, basis, time=None, publication=None,
            rebuild=None, evidence=(), subject=None, event=None, command=None, weights=None):
        assert era in {"modern","classical","undated","reference"}
        content = (root/path).read_bytes()
        if pointer:
            value = json.loads(content)
            for key in pointer[1:].split("/"):
                key = key.replace("~1","/").replace("~0","~")
                value = value[int(key)] if isinstance(value,list) else value[key]
        for f in evidence:
            if not f.startswith("https:") and not (root/f).is_file():
                raise ValueError(f"missing evidence {f}")
        if subject:
            assert (root/subject).is_file()
        out.append({"case_id":case,"origin_path":path,"origin_pointer":pointer,
                    "origin_file_sha256":hashlib.sha256(content).hexdigest(),"method":method,
                    "era":era,"record_type":kind,"event_time":time,"publication":publication,
                    "reconstruction":rebuild,"allow_pool":pool,"basis":basis,"evidence":list(evidence),
                    "subject_path":subject,"subject_mode":"one_case" if subject or command else "reference_only",
                    "subject_command":command,"event_group":event,"scoring_scope":weights})
    def archives(folder):
        name="archives/"+folder
        return name,data(name+"/manifest.json")
    name,m=archives("jinkou-and-historical")
    for i,c in enumerate(m["cases"]):
        group=c["group"]; form=name+"/"+c["form"]
        common=dict(evidence=(name+"/manifest.json",name+"/README.md"),subject=form,
                    command=f"python -B {name}/archive.py case --id {c['id']}")
        if group=="JP-DIARY":
            common["evidence"]+=("https://online.bunka.go.jp/heritages/detail/134397",
                 "https://ndlsearch.ndl.go.jp/books/R100000039-I991253",
                 "https://dl.ndl.go.jp/pid/991253/1/90",
                 "https://www.the-fortuneteller.com/hokuto-hei/archive/rikujin_sekihu.pdf#page=23",
                 "https://www.the-fortuneteller.com/hokuto-hei/archive/rikujin_sekihu.pdf#page=22")
            add(c["id"],form,"",c["method"],"classical","同期日记次日录前日署名占文","classical_shape_only",
                "《明月记》正治二年九月八日条收录前一日署名占文，1911年本第169页署正治二年九月七日。2004年讲义第22页用汉字「二」，第23页课图用片假名「ニ」，同指正治二年。原题整物，冻结卷仅计形制。",
                "正治二年九月七日（1200年，旧历；未换算公历日）","1911年国书刊行会本",
                "2004年11月3日讲义重排完整课式；日时及部分课传见同期占文",weights="单案单项形制",**common)
        elif group=="CN-FORUM":
            add(c["id"],form,"",c["method"],"modern","现代论坛实际揭晓","modern_forum",
                "原站元亨利贞国际站有揭晓前首答。采用四位在揭晓后补发；匿名档不含确切民用日期。",
                "现代；匿名公开卷未载日历日",weights="单案单项",**common)
        else:
            add(c["id"],form,"",c["method"],"modern","现代作者回忆自用金口诀练习","modern_recollection",
                "Taiki 的 FC2 记录将原盘、开包与练习经过写在同一篇文章，缺揭晓前可定位答卷。",
                "现代；匿名公开卷未载日历日",weights="单案单项",**common)
    name,m=archives("horary-timing")
    anchors=json.loads((HERE/"borealis_dates.json").read_bytes())
    assert set(anchors["cases"])==set(m["cases"])
    for case,c in m["cases"].items():
        area=c["layer"]; form=f"{name}/{area}/{case}/case.json"
        add(case,form,"","western_horary","modern","现代咨询日志，产生应期后回访的工作记录",
            "modern_consultation_timing_"+area,
            "作者2024年公布客户问占及回访。问事时点见固定上游公开表第"+str(anchors["cases"][case]["upstream_table_row"])+"号原盘链接；中文单案隐藏了日期。原问8个与接单改编1个分列。",
            anchors["cases"][case]["local_datetime"],"2024年作者公开研究", "根据已公开咨询资料预排",
            (name+"/README.md",name+"/manifest.json",anchors["source"],"https://alexeyborealis.com/blog/horary-astrology-study/"),
            subject=form,command=f"python -B {name}/packet.py {case}",weights="该分卷应期精确命中")
    name,m=archives("western-horary-retrospective")
    for c in m["cases"]:
        form=name+"/"+c["path"]; basis=data(form)["chart"]["取盘"]; when=basis["当地问事时间"]
        add(c["id"],form,"",c["method"],"modern","现代刊载的执业、培训或研讨旧案","modern_editorial_retrospective",
            "公开盘载当地问事日期；结局据编者事后记述，未定位到揭晓前独立答卷。",when,
            "AstroWings 专辑，个别出版年月未逐例录入","项目按原案钟点与所在地重排",
            (name+"/README.md",name+"/provenance.json","docs/ASTROLAND_RIGHTS.md"),
            subject=form,command=f"python -B bench.py --root {name} paper --case {c['id']}",weights="独立事后档案")
    for folder,eligible in (("russian-image-identification",True),("russian-missing-object-image",False)):
        name,m=archives(folder)
        for c in m["cases"]:
            form=name+"/"+c["path"]
            add(c["id"],form,"",c["method"],"modern","原站事前出图的现代读牌练习",
                "modern_text_adaptation" if eligible else "missing_asset_no_comparable_paper",
                "原场题主选定图片并揭晓，公开卷仅有文字改写与原牌。"+("文字条件可单列。" if eligible else "原件缺失，原赛条件无法重现。"),
                "现代俄语网络练习；匿名卷未列日期",evidence=(name+"/README.md",name+"/manifest.json"),
                subject=form if eligible else None,
                command=f"python -B {name}/read_case.py --case {c['id']}" if eligible else None,
                weights="仅文字改编" if eligible else None)
    name,m=archives("map-dowsing")
    for i,c in enumerate(m["cases"]):
        add(c["case_id"],name+"/manifest.json",f"/cases/{i}",c["method"],"modern","同一现代赛事的两个地图目标",
            "missing_asset_no_comparable_paper","主办者2011年的赛事，目标物与地图须配对。公开卷缺齐套原图，不能派发同视觉条件的正式题。",
            "2011",evidence=(name+"/README.md",name+"/image_inventory.json"),event=c["shared_event_cluster"])
    name="chinese_special_v13"; f=name+"/collation/jinkou_boards.json"
    for i,row in enumerate(data(f)["rows"]):
        add(row["id"],f,f"/rows/{i}","金口诀","undated","古本盘面校勘例","reference_collation",
            "古本"+row["source_section"]+"有干支、时、地分和四位；未载可识别的占年、当事问事或后续验证。现代项目以同输入重算。",
            evidence=(name+"/README.md",name+"/sources/jinkou_source_check.json"))
    jref="method_support/indic_charts_sources.md"
    f="method_support/indic_fixtures/ephemeris_vectors.json"
    for i,x in enumerate(data(f)):
        timestamp=x["inputs"]["datetime"]
        add("QZ-EPH-"+timestamp[:4],f,f"/{i}","qizheng_siyu","reference","人为选择的星历校验时地","reference_numerical",
            "六组时地用于七政四余与 Moira 交叉核数；选定的星历时刻没有对应问事及反馈。",
            None,rebuild="计算用时刻 "+timestamp,evidence=(jref,))
    for stem,purpose in [("qizheng_recorded","星位、宿界和命度输入"),("qizheng_reference","预期落宿和宫名")]:
        add(stem,"method_support/indic_fixtures/"+stem+".json","","qizheng_siyu","reference",purpose,"reference_numerical",
            "与1995年核对向量配套，两个文件分别提供输入和期望字段。未取得同期问占、预测和反馈。",
            None,rebuild="现代星历程序核对1995年数值",evidence=(jref,))
    name="study_resources/tieban_rule_reference"
    add("iw2-4c91",name+"/observed_case.json","","tieban_shenshu","reference","现代历史人物的出生档案，后来再排",
        "reference_development","真实出生于1940年，不具该人同期铁板问事和反馈；本版软件以年、月二柱排出八刻，六亲资料未登记。2026 cutoff 是资料录入时间。",
        "1940-11-27（原始出生事件，原占时点无人记录）",rebuild="2026-12-11 项目软件复算",
        evidence=(name+"/README.md",name+"/sources.json",name+"/observed_case_chart.json",
                  "https://www.seattle.gov/documents/Departments/Neighborhoods/HistoricPreservation/Landmarks/LandmarksPreservationBoard/MeetingDocuments/2024/LPB080724UniversityWayApts_PP.pdf#page=5"))
    add("LILLY-1644-SHIP","method_support/world_fixtures/lilly_1644_partial.json","","western_horary","classical",
        "古籍原占，仅录一个角点","reference_observation",
        "Lilly《Christian Astrology》页162的商船问盘有该时上升；本库只录上升一项，没有全盘或可独立判分的原案题。",
        "1644","1647年印本",evidence=("method_support/world_charts_sources.md","https://wellcomecollection.org/works/s7z7c46y"))
    add("DALLAS-20240408","method_support/world_fixtures/dallas_2024_inputs.json","","western_mundane","reference",
        "实有天象时刻的现代校验盘","reference_numerical","NASA 日食观测用于选择输入，城市代表点供星历校算。未取得当时占断。",
        "2024-04-08（日食）",evidence=("method_support/world_charts_sources.md","method_support/world_fixtures/dallas_2024_chart.json"))
    add("CHARAK-VARSHAPHALA","method_support/indic_next_fixtures/annual_charak.json","","jyotish_varshaphala","reference",
        "现代教学书所载返照算例","reference_worked_example","《A Textbook of Varshaphala》三、四章的出生、返照时刻可核。书例仅用于比对计算。",
        "1944年出生、1984年返照（算例所用时点）",evidence=("method_support/indic_next_sources.md",))
    f="asia_records_next/fixtures.json"
    for i,x in enumerate(data(f)):
        identity=x["id"]; era="reference"; time=None; kind=x["tier"]
        if identity=="MUSASHI-S49":
            era="modern";time="昭和49年度（1974年度）"
        elif identity=="KIEU-RECALLED-1506":
            era="modern";time="现代回忆；未报告原占公历日，1506为诗行号"
        elif identity=="SANDU-2014-DUAN":
            time="2014-09-25（仪式日历，非特定占断的起盘时点）"
        add(identity,f,f"/{i}",x["method"],era,kind,"reference_observation",
            x["note"],time,evidence=("asia_records_next/README.md","asia_records_next/methods.json"))
    f="method_support/world_records_next/vectors.json"
    for i,x in enumerate(data(f)):
        actual={"HKT-05":("modern","1991年 Francistown"),
                "MIX-01":("modern","现代田野作者本人求问；具体日期未载"),
                "AST-02":("classical","新亚述宫廷存世征兆报告，原案确年未录入")}
        era,time=actual.get(x["id"],("reference",None))
        add(x["id"],f,f"/{i}",x["method"],era,x["kind"],"reference_observation",
            x["locator"]+"。此卷只提供原始观测、材料或规则的核对，没有可独立判分的后果。",
            time,evidence=("method_support/world_records_next/sources.json","method_support/world_records_next/README.md"))
    f="regional_final_observations/fixtures.json"
    for i,x in enumerate(data(f)):
        actual=x["id"]=="GANLUO-OBS-ASYMMETRY"
        add(x["id"],f,f"/{i}",x["method"],"modern" if actual else "reference",x["kind"],
            "reference_observation",x["note"],"现代甘洛田野观摩，未给出单场日历日" if actual else None,
            evidence=("regional_final_observations/README.md","regional_final_observations/methods.json"))
    f="object_records_next/reference_records.json"
    for i,x in enumerate(data(f)):
        actual=x["id"]=="dee-1582-11-21"
        add(x["id"],f,f"/{i}",x["method"],"classical" if actual else "reference",
            "同期手稿记录" if actual else "器物、书目、规则或书中图例",
            "reference_observation",
            x["locator"]+("。记录观察者的自述；无法将观察等同于可核结局。" if actual else "。不含占者对具体结果的同期答卷及验证。"),
            "1582-11-21" if actual else None,evidence=("object_records_next/sources.json","object_records_next/README.md"))
    for folder in ["chinese_records_next","chinese_final_observations"]:
        for path in sorted((root/folder).glob("*_evidence.json")):
            f=path.relative_to(root).as_posix()
            d=data(f)
            for method,entry in d["methods"].items():
                for i,x in enumerate(entry.get("source_vectors",[])):
                    kind=x.get("kind","古籍目录、原条或校读")
                    issue=x["id"]; locator=x.get("source","")
                    classification="reference"
                    if method=="cn.shuzi":
                        classification="undated"
                    add(issue,f,f"/methods/{method}/source_vectors/{i}",method,classification,
                        kind,"reference_observation",
                        str(locator)+"。"+kind+"。本项校验资料或读取规则，未形成可计分的原问和独立后验。",
                        evidence=(folder+"/README.md",))
            for i,x in enumerate(d.get("source_vectors",[])):
                when={"HK20240210":"2024-02-10","INAT352732108":"2026-04-24"}.get(x.get("cluster"))
                add(x["id"],f,f"/source_vectors/{i}",x["method"],"reference",x["kind"],
                    "reference_observation",x["kind"]+"；只有现代观测或历日，未查到当时占问及回访。",
                    when,evidence=(folder+"/README.md",),event=x.get("cluster"))
    for filename,method in [("jinkoujue","金口诀"),("wuyin_xingli","五姓宅法"),("zhanchamulun","占察木轮")]:
        f="chinese_special_v13/examples/"+filename+".json"
        add("EX-"+filename,f,"",method,"reference","单案接口的输入样例","reference_software",
            "公开示例用来演示如何调用该版程序，未附可识别的历史当事人、原问、反馈。",
            evidence=("chinese_special_v13/README.md",))
    for filename,path,method,source in [
        ("SYNTHETIC-CASE","birth_support/examples/synthetic_case.json","birth_support","birth_support/README.md"),
        ("SYNTHETIC-MINIMAL","birth_support/examples/synthetic_minimal.json","birth_support","birth_support/README.md"),
        ("SYNTHETIC-CATALOG","birth_support/examples/synthetic_catalog.json","birth_support","birth_support/README.md"),
        ("GEOMANCY-RULE-EXAMPLE","method_support/world_fixtures/geomancy_rules_example.json","geomancy","method_support/world_charts_sources.md")]:
        add(filename,path,"",method,"reference","人工示例","reference_software",
            "文件用于验证接口输入或计算过程，无可独立核验的原案和事后记录。",evidence=(source,))
    return out


def weather(root):
    """Separate already published weather material; share archive facts, never add to the core."""
    base="study_resources/modern_weather_archive"
    rows=[]
    for sub in ("indian_panchang","east_asia"):
        f=f"{base}/{sub}/questions.json"; path=root/f
        items=json.loads(path.read_bytes()); digest=hashlib.sha256(path.read_bytes()).hexdigest()
        for i,x in enumerate(items):
            if sub=="indian_panchang":
                units=[(x["period_cluster"]+f"-S{pos}", "印度历书", x["period_cluster"],"panchang",station)
                       for pos,station in enumerate(x["stations"],1)]
            else:
                units=[(x["id"],x["method"],x["event_cluster"],x["group"],None)]
            for case,method,event,layer,station in units:
                time=x.get("date",x.get("local_window_inclusive"))
                rows.append(dict(case_id=case,origin_path=f,origin_pointer=f"/{i}",origin_file_sha256=digest,
                    method=method,era="modern",record_type=layer,event_time=time,station=station,event_group=event,
                    allow_pool="modern_weather_"+layer,
                    subject_mode="one_case",subject_command=f"python -IB {base}/paper.py paper {case}",
                    subject_path=None,evidence=[base+"/README.md",base+"/GROUPS.json",base+"/SOURCES.json"],
                    basis="1994–2003年历书的原窗口与实测站点。各站共用同期预测。" if sub=="indian_panchang" else
                         ("2023东京同一夏季天气事件的六份中筮记录，经会后选登。" if event.startswith("JP-") else
                          "2022–2023年现代问天气记录；北京夏至另按单站降水派生，题主反馈组三例保留原问。")))
    return rows


def canonical(rows):
    return ("".join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for x in rows)).encode("utf-8")


def main():
    cli=argparse.ArgumentParser()
    cli.add_argument("--root",type=Path,required=True,help="public repository root")
    cli.add_argument("--write",action="store_true",help="write beside this script; otherwise compare exports")
    a=cli.parse_args(); rows=build(a.root); additional=weather(a.root)
    for group in (rows,additional):
        assert len({(r["origin_path"],r["origin_pointer"],r["case_id"],r["method"]) for r in group})==len(group)
    csvfile=io.StringIO(newline="")
    fields=["case_id","era","method","allow_pool","record_type","event_time","publication","reconstruction",
            "origin_path","origin_pointer","basis","subject_path","subject_command"]
    writer=csv.DictWriter(csvfile,fieldnames=fields,extrasaction="ignore",lineterminator="\n")
    writer.writeheader();writer.writerows(rows)
    stats={"catalog_rows":len(rows),"era_catalog_rows":dict(Counter(x["era"] for x in rows)),
           "allow_pool_catalog_rows":dict(Counter(x["allow_pool"] for x in rows)),
           "single_case_archive_papers_by_pool":dict(Counter(x["allow_pool"] for x in rows if x["subject_mode"]=="one_case")),
           "weather_separate_question_views":len(additional),
           "weather_separate_event_windows":len({x["event_group"] for x in additional}),
           "weather_separate_by_stratum":dict(Counter(x["record_type"] for x in additional))}
    product={"cases.jsonl":canonical(rows),"cases.csv":csvfile.getvalue().encode("utf-8"),
             "weather_existing.jsonl":canonical(additional),"counts.json":(json.dumps(stats,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")}
    for filename,content in product.items():
        target=HERE/filename
        if a.write:
            target.write_bytes(content)
        elif target.read_bytes()!=content:
            raise ValueError("export mismatch: "+filename)
    print(json.dumps(stats,ensure_ascii=False,sort_keys=True))


if __name__=="__main__":
    main()
