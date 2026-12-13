"""汇总一份经授权发布、已经由原卷评分器判完的结果；不读答案、不接模型。"""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

PACKET = ("release", "origin_path", "edition_id", "case_id", "method", "variant", "packet_id", "paper_sha256", "evidence_tier")
KEY = PACKET + ("question_id",)
SELECTOR = ("release", "edition_id", "variant")
STATES = ("correct", "incorrect", "abstained", "invalid", "not_received", "not_dispatched", "technical_failure", "unopened")
DECIDED = STATES[:4]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def read_json(raw):
    def unique(pairs):
        data = {}
        for k, v in pairs:
            require(k not in data, "JSON 字段重复")
            data[k] = v
        return data
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)

def identity(row, fields):
    for name in fields:
        require(isinstance(row.get(name), str) and row[name].strip(), f"缺少或无效字段 {name}")
    return tuple(row[field] for field in fields)

def counts(states):
    c = collections.Counter(states)
    n = len(states)
    valid = c["correct"] + c["incorrect"]
    graded = sum(c[k] for k in DECIDED)
    if not graded:
        status = "unopened" if c["unopened"] else "no_scored_item"
    elif graded < n:
        status = "partial"
    elif not valid:
        status = "only_abstained_or_invalid"
    else:
        status = "complete"
    return {"status":status, "planned":n, "states":{k:c[k] for k in STATES},
            "valid_coverage":{"numerator":valid,"denominator":n},
            "scored_coverage":{"numerator":graded,"denominator":n},
            "accuracy_fixed":({"numerator":c["correct"],"denominator":n} if graded==n and n else None),
            "accuracy_valid":({"numerator":c["correct"],"denominator":valid} if valid else None)}

def aggregate(manifest_raw, expected_manifest, payload_raw, release_record_raw, expected_release_record):
    require(digest(manifest_raw)==expected_manifest, "时代索引指纹不符")
    require(digest(release_record_raw)==expected_release_record, "发布回执指纹不符")
    record = read_json(release_record_raw)
    require(record.get("release_decision")=="approved" and record.get("score_file_sha256")==digest(payload_raw),"未获准公开该成绩文件")
    payload = read_json(payload_raw)
    envelope = {"schema","scope_id","run_id","model_id","reasoning_effort","selector","items"}
    require(set(payload)==envelope and payload["schema"]=="era.scored.v1", "计分文件格式不符，不能手填时代")
    for f in ("scope_id","run_id","model_id","reasoning_effort"):
        require(isinstance(payload[f],str) and payload[f].strip() and record.get(f)==payload[f], f"发布回执与计分文件的 {f} 不符")
    require(record.get("era_index_sha256")==expected_manifest, "回执绑定了不同的时代索引")
    require(isinstance(payload['selector'],dict) and set(payload["selector"])==set(SELECTOR),"原卷选择格式不符")
    chosen = identity(payload["selector"],SELECTOR)
    selector = payload['selector']
    require(record.get("selector")==selector, "发布回执绑定了不同的原卷")
    rows = [read_json(line) for line in manifest_raw.splitlines() if line.strip()]
    require(rows, "空时代卷")
    eras = set(); planned = {}; unique_units=set()
    for row in rows:
        era = row.get("era_class")
        require(isinstance(era,str) and era.strip(),"时代索引未分类")
        eras.add(era)
        row_selection = identity(row,SELECTOR)
        if row_selection!=chosen:
            continue
        if 'scope_id' in row:
            require(row['scope_id']==payload['scope_id'],"索引中的 scope_id 不符")
        identity(row,PACKET)
        require(re.fullmatch("[a-f0-9]{64}",row["paper_sha256"]),"原卷指纹无效")
        require(isinstance(row.get("question_ids"),list) and row["question_ids"],"原卷题号为空")
        for qid in row["question_ids"]:
            item = {**row,"question_id":qid}; key = identity(item,KEY)
            unit = (row['case_id'],row['method'],qid)
            require(key not in planned and unit not in unique_units,"时代索引重复计分项")
            planned[key]=item;unique_units.add(unit)
    require(len(eras)==1 and (era:=next(iter(eras)))==record.get('era_class'),"跨时代或发布回执时代不符")
    require(era in {"modern","classical"}, "未定年代与参考资料不进入事实成绩")
    require(payload["scope_id"]==f"{era}/{expected_manifest}", "scope_id 必须绑定时代和冻结索引指纹")
    require(planned,"原卷、版本或题面顺序不在时代卷内")
    require(isinstance(payload['items'],list),"计分项须为列表")
    states = {}
    by_method = collections.defaultdict(list); by_evidence = collections.defaultdict(list)
    for item in payload["items"]:
        require(isinstance(item,dict) and set(item)==set(KEY)|{"state"},"计分项格式不符，禁止写入时代或原文")
        key=identity(item,KEY)
        require(key in planned,"跨卷、术数、题号、题面指纹或证据层不匹配")
        require(key not in states,"重复计分项")
        value=item["state"];require(value in STATES,"未知判分状态")
        states[key]=value
        by_method[item["method"]].append(value)
        by_evidence[(item['method'],item['evidence_tier'])].append(value)
    require(set(states)==set(planned),"缺少状态行；未收、未开盲等都须显式标记")
    return {"schema":"era.score_summary.v1","scope_id":payload["scope_id"],"era_class":era,
            "run_id":payload["run_id"],"model_id":payload["model_id"],"reasoning_effort":payload["reasoning_effort"],
            "selector":selector,"era_index_sha256":expected_manifest,"source_scores_sha256":digest(payload_raw),
            "release_receipt_sha256":expected_release_record,"total":counts(list(states.values())),
            "by_method":{k:counts(v) for k,v in sorted(by_method.items())},
            "by_method_and_evidence":[{"method":m,"evidence_tier":e,**counts(v)} for (m,e),v in sorted(by_evidence.items())]}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for f in ("index","scores","release-record"):
        parser.add_argument("--"+f,type=Path,required=True)
    for f in ("index-sha256","release-record-sha256"):
        parser.add_argument("--"+f,required=True)
    a=parser.parse_args()
    try:
        out=aggregate(a.index.read_bytes(),a.index_sha256,a.scores.read_bytes(),a.release_record.read_bytes(),a.release_record_sha256)
    except (ValueError,KeyError,TypeError,OSError) as exc:
        parser.exit(2,f"未生成成绩：{exc}\n")
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=="__main__":
    main()
