"""仅从已正式公开的原 Astra 汇总表抽取现代断事94题；从不读逐题分数。"""
import csv
import hashlib
import io
import json
from pathlib import Path
from argparse import ArgumentParser

CSV_SHA256="bc390f5d8b4f4a3335850df546f8b8bd8a6c20c50433a07a43d1cf97ca0169e3"
PERMALINK="https://github.com/Han-1413141/divination-arena-bench/blob/e53a9bc160305f1d66cd50e32d85382d0a5dbec7/raw_data/field_sources/legacy_pilot/README.md"
METHODS=("纳甲六爻","易占","梅花易数")
TIERS=("独立结果档案 · 有事前发布依据","当事人反馈 · 有事前发布依据","独立结果档案 · 现存版本事前发布未确证","事后回顾 · 现存版本事前发布未确证")
def extract(raw):
    if hashlib.sha256(raw).hexdigest()!=CSV_SHA256:
        raise ValueError("正式汇总表的字节指纹不符")
    table=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    def take(group,name):
        row,=[r for r in table if r["统计维度"]==group and r["分组"]==name and r["模型"]=="gpt-6.2-astra"]
        n,h,w,a,i,f,u=[int(row[x]) for x in ("计划题数","正确","错误","弃答","无效","技术失败","未派发")]
        assert n==h+w+a+i+f+u and i==f==u==0
        return {"name":name,"planned":n,"correct":h,"incorrect":w,"abstained":a,"invalid":i,"technical_failure":f,"not_dispatched":u,
                "returned":n,"valid":h+w,"accuracy_fixed":[h,n],"valid_coverage":[h+w,n],"received_coverage":[n,n]}
    result={"era_class":"modern","edition_id":"v1.1.0 / 原主卷现代断事子集","model_id":"gpt-6.2-astra","reasoning_effort":"max",
            "public_report":PERMALINK,"formal_aggregate_file":"reports/v1.1.0/astra-direct/分组统计.csv","formal_aggregate_sha256":CSV_SHA256,
            "total":take("主分组","现代断事"),"by_method":[take("实占方法",m) for m in METHODS],
            "by_evidence_and_time":[take("结局证据与时序",t) for t in TIERS],
            "method_by_evidence_cross_tab":None,"method_by_evidence_reason":"原已发布聚合表没有术数与证据层交叉表，未调用私有逐题分数反推。",
            "qualifications":"旧卷含少数广为传播的体育事件和事后回顾，现代子集可作历史基线。其余六道混合诊断不列入。"}
    for partition in (result["by_method"],result["by_evidence_and_time"]):
        for col in ("planned","correct","incorrect","abstained","valid"):
            assert sum(row[col] for row in partition)==result["total"][col]
    return result

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("published_csv",type=Path)
    print(json.dumps(extract(parser.parse_args().published_csv.read_bytes()),indent=2,ensure_ascii=False))
