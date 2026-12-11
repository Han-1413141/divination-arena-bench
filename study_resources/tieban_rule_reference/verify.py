"""Public, offline checks. Synthetic numerical fixtures test software; no forecast is graded."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from calculate import build,calculate
from audit_labels import census,check_sample
from itertools import product
from calculate import CYCLE,month_compatible

def read(path):
    return json.loads(path.read_bytes())

def check(ok,reason):
    if not ok: raise ValueError(reason)

def reject(packet):
    try: build(packet)
    except ValueError: return
    raise ValueError("不合约的输入未被拒绝")

def verify(sample=None):
    inv=read(HERE/"PUBLIC_FILES.json")
    for name, expected in inv.items():
        path=HERE/name
        check(path.resolve().is_relative_to(HERE) and hashlib.sha256(path.read_bytes()).hexdigest()==expected,name)
    source=read(HERE/"observed_case.json")
    actual=build(source)
    check(actual==read(HERE/"observed_case_chart.json"),"真实来源的仅候选盘复验失败")
    a=actual["chart"]
    check(a["selected_section_ids"] is None and len(a["required_kin_missing"])==4 and len(a["conditional_section_ids"])==8,
          "资料不全时不得指定一刻")
    controls=calculate("丙寅","癸未",dict(father_zodiac="猴",mother_zodiac="兔",brothers=2,spouse_zodiac="马"))
    check(controls["base"]==1574 and controls["selected_section_ids"]==[8209,9536,10863,1574,2901,4228],
          "上游公开数值示例 A 与计算不同")
    old=copy.deepcopy(source)
    old["observations"][0]["available_at"]="2099-01-01T00:00:00Z"
    reject(old)
    wrong=copy.deepcopy(source)
    wrong["observations"][0]["value"][1]="甲子"
    reject(wrong)
    reject(dict(source,answer="已知亲属事实"))
    scores=read(HERE/"rule_check.json")
    check(census(product(CYCLE,repeat=2))==scores["uniform_jiazi_pair_domain"],"六十甲子全集")
    check(census((y,m) for y,m in product(CYCLE,repeat=2) if month_compatible(y,m))==scores["calendar_compatible_pair_domain"],"有效年月域")
    if sample:
        check(check_sample(sample)==scores["public_sample_numeric_replay"],"1,000 行原样本重验")
    return {"status":"ok","public_source_input_cases":1,"selectable_complete_real_cases":0,
            "formal_real_items":0,"formal_accuracy":None,"champion_accuracy":None,
            "upstream_sample_rechecked_this_call":sample is not None}

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample",type=Path)
    print(json.dumps(verify(ap.parse_args().sample),ensure_ascii=False,indent=2))

