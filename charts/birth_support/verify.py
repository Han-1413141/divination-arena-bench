"""独立离线验算。例盘不会进入任何成绩。"""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from birth_support import adapter as a

def fixture():
    return json.loads((HERE/"examples/synthetic_case.json").read_bytes())
def one(method,**fields):
    rows=[dict(case_id="EX",field=k,role=a.FIELD_ROLES[k],source_id="RULE-FIXTURE",
               available_at="2020-01-01T12:00+08:00",allowed_methods=[method],value=v) for k,v in fields.items()]
    return {"case_id":"EX","information_cutoff":"2020-01-03T12:00+08:00","observations":rows}
def chart(m,**f):return a.chart(one(m,**f),m)["chart"]
def rejected(f):
    try:f()
    except (ValueError,TypeError):return True
    return False
def main():
    checks={}
    def test(name,actual,expected=True):
        if actual!=expected:raise AssertionError(f"{name}，得到 {actual!r}，预期 {expected!r}")
        checks[name]=actual
    c=fixture()
    for m in a.CATALOG:test("分项入口 "+m,a.chart(c,m)["status"],"ok")
    test("辅助四柱日主",a.chart(c,"birth_pillars")["chart"]["day_stem"],"甲")
    row=a.chart(c,"birth_pillars")["chart"]["pillars"][1]
    test("月柱、十神、藏干、旬空",[row["ganzhi"],row["stem_relation"],[x["stem"] for x in row["hidden_stems"]],row["xunkong"]],
         ["丙寅","食神",["甲","丙","戊"],"戌亥"])
    test("建武十年",chart("huangji_yunshi",era_year={"year":34,"era":"CE"})["shi_in_yuan"],2236)
    lunar=dict(lunar_year_ganzhi="庚子",lunar_month=3,lunar_day=18,is_leap_month=False,hour_branch="卯")
    test("一掌经原例", "".join(x["branch"] for x in chart("yizhangjing",lunar_birth=lunar,sex="male")["positions"]),"子寅未戌")
    test("公历称骨手算",a.chart(c,"chenggu")["chart"]["total_qian"],8+6+5+9)
    g=chart("name_wuge",name_basis={"stroke_convention":"kumasaki_examples","surname":"吉田","given_name":"茂"})
    test("旧笔画原例",list(g["grids"].values()),[11,16,12,7,22])
    test("现代字形计画另表",chart("name_wuge",name_basis={"stroke_convention":"unihan17","surname":"吉田","given_name":"茂"})["given_strokes"],[8])
    test("大定生辰原算例",chart("dading_birth",birth_pillars=["甲子","丙寅","戊寅","壬子"])["prenatal_number"],970)
    test("铁版田园派首数",chart("tieban_tianyuan",birth_pillars=["甲午","丁丑","戊寅","辛酉"])["first_article"],6729)
    hl=chart("heluo_lishu",birth_pillars=["甲子","丁卯","庚申","庚辰"],sex="male",heluo_query={"query_age":20,"query_month":5})
    test("河洛原例与分层日月查询",[hl["prenatal"]["name"],hl["yuantang"],hl["postnatal"]["name"],len(hl["selected_year_months"]),len(hl["selected_month_day_groups"])],["姤",6,"中孚",12,5])
    sz=chart("shaozi_chentuan",birth_civil_time="1953-06-23T10:00:00+08:00",sex="male",father_age=27,mother_age=26,target_domain="chart_fixture")
    test("邵子讲义原例",[sz["heaven_code"],sz["earth_code"],sz["person_code"],sz["moving_line"]],[3522,2562,3534,3])
    test("邵子父母年龄题不可见",rejected(lambda:chart("shaozi_chentuan",birth_civil_time="1953-06-23T10:00:00+08:00",sex="male",father_age=27,mother_age=26,target_domain="parents_age")))
    test("相同条号不同版本不借文",a.lookup_article("other-edition",6729)["status"],"not_in_catalog")
    test("原书定位但未收句",a.lookup_article(a.iron_numbers.EDITION_TIANYUAN,6825)["status"],"index_only")
    test("原书已核短条文",a.lookup_article(a.iron_numbers.EDITION_TIANYUAN,6729)["text"],"勤儉持家，衣祿無虧")
    ext=json.loads((HERE/"examples/synthetic_catalog.json").read_bytes())
    test("本案额外公开原条",a.chart(c,"tieban_original_record",ext)["chart"]["articles"][0]["status"],"text_available")
    bad=copy.deepcopy(ext);bad["entries"][0]["text"]+="x";test("不回读已改变的条文",rejected(lambda:a.read_catalog(bad)))
    bad=copy.deepcopy(ext);bad.pop("rights_reference");test("外加条文许可位置必填",rejected(lambda:a.read_catalog(bad)))
    bad=fixture();next(v for v in bad["observations"] if v["field"]=="original_ke")["value"]["edition"]="other";test("八刻及原选刻须同版",rejected(lambda:a.chart(bad,"tieban_kefen_record")))
    bad=fixture();bad["observations"]=[v for v in bad["observations"] if v["field"]!="original_ke"];test("刻分未记不作推定",a.chart(bad,"tieban_kefen_record")["chart"]["selected_ke"],None)
    test("无生辰不能以事件时刻代替",a.chart({"case_id":"DEMO-ONLY","information_cutoff":c["information_cutoff"],
        "observations":[v for v in c["observations"] if v["field"]=="event_civil_time"]},"dading_birth")["status"],"missing_input")
    bad=fixture();bad["observations"][0]["available_at"]="2030-01-01T00:00+08:00";test("截点以后不入盘",a.chart(bad,"birth_pillars")["status"],"missing_input")
    bad=fixture();bad["observations"][0]["case_id"]="ANOTHER";test("跨案拒绝",rejected(lambda:a.chart(bad,"birth_pillars")))
    bad=fixture();bad["observations"][0]["role"]="divination_time";test("起占与出生角色互换拒绝",rejected(lambda:a.chart(bad,"birth_pillars")))
    bad=fixture();bad["observations"][0]["allowed_methods"]=["chenggu"];test("未经对应术数授权不使用",a.chart(bad,"birth_pillars")["status"],"missing_input")
    bad=fixture();bad["observations"][0]["answer"]="foo";test("观测中答案字段拒绝",rejected(lambda:a.chart(bad,"birth_pillars")))
    # 独立进程不加载用户安装包，并通过 -I 排除用户 PYTHONPATH。
    cmd=[sys.executable,"-I","-S","-X","utf8","-B",str(HERE/"__main__.py"),"chart","--method","dading_birth",
         "--case",str(HERE/"examples/synthetic_case.json"),"--with-pillars"]
    ret=subprocess.run(cmd,check=True,stdout=subprocess.PIPE)
    test("隔离Python与十神配盘",json.loads(ret.stdout)["supplemental_birth_pillars"]["chart"]["day_stem"],"甲")
    print(json.dumps({"ok":True,"checks":len(checks),"generated_outcome_cases":0,"model_calls":0,"details":checks},indent=2,ensure_ascii=False))
if __name__=="__main__":
    main()
