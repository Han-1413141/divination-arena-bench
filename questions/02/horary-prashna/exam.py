"""离线访问单案的印度问盘、题面与盘内字段。"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
METHOD='jyotish_prashna'
TOPICS={'时地':'basis','九曜':'grahas','上升':'lagna','整宫':'D1_house_signs','九分盘':'D9_house_signs','五支':'panchanga','宫主':'prashna/house_lords','时地敏感性':'site_time_sensitivity'}
FORBIDDEN={'answer','answers','expected','correct_answer','gold','official_key','feedback','outcome','source_url','feedback_url','ground_truth','champion_answer'}
def check(c,m):
    if not c:raise ValueError(m)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def canon(x):
    return digest(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def clean(v):
    if isinstance(v,dict):
        check(not (set(v)&FORBIDDEN),'题包出现评委或题源字段')
        for part in v.values():clean(part)
    elif isinstance(v,list):
        for part in v:clean(part)
    elif isinstance(v,str):check('://' not in v,'题包出现外部链接')
def read(path):return json.loads(path.read_bytes())
def record(cid):
    rows=[r for r in read(HERE/'manifest.json')['pairs'] if r['event_id']==cid]
    check(len(rows)==1,'不属于本次迁移的案号')
    return rows[0]
def case_material(cid):
    r=record(cid)
    check(r['path']==f'data/{cid}.json' and r['event_cluster']==cid,'案例映射错误')
    raw=(HERE/r['path']).read_bytes()
    check(digest(raw)==r['sha256'],'题包字节摘要错误')
    doc=json.loads(raw)
    check(set(doc)=={'method','case_id','form','chart'} and doc['method']==METHOD and doc['case_id']==cid,'题包与索引不符')
    check(canon(doc['form'])==r['form_sha256'] and [q['id'] for q in doc['form']['questions']]==r['qids'],'原问摘要或事实编号改变')
    clean(doc)
    return doc
def lookup(doc,path):
    if path=='index':return {'topics':TOPICS,'chart_fields':list(doc['chart'])}
    query=path.split('/')
    check(len(query)>0 and all(query),'查询路径不能为空')
    if query[0] in TOPICS:query=TOPICS[query[0]].split('/')+query[1:]
    if query[0] in ('chart','form'):
        value=doc
    else:
        value=doc['chart']
    for key in query:
        if isinstance(value,dict) and key in value:value=value[key]
        elif isinstance(value,list) and key.isascii() and key.isdigit() and int(key)<len(value):value=value[int(key)]
        else:raise ValueError('本案未记录所查字段')
    return value
def verify(source_root=None):
    manifest=read(HERE/'manifest.json')
    needed={'prospective':2,'retrospective':1,'archive':1}
    seen=set()
    groups=Counter()
    validate=read(HERE/'validation.json')
    require_files=read(HERE/'PUBLIC_FILES.json')
    for name,s in require_files.items():
        p=(HERE/name).resolve()
        check(p.is_relative_to(HERE) and p.is_file() and digest(p.read_bytes())==s,'发行文件摘要不符')
    for row in manifest['pairs']:
        cid=row['event_id']
        check(cid not in seen,'重复案号');seen.add(cid)
        groups[row['source_layer']]+=1
        doc=case_material(cid);c=doc['chart'];grid=c['site_time_sensitivity']
        check(row['source_scoring_identity']==dict(manifest_sha256=row['source_manifest_sha256'],case_id=cid,qid='Q1'),'评分映射不符')
        check(len(c['grahas'])==9 and len(c['D1_house_signs'])==12 and len(c['D9_house_signs'])==12 and not c['missing_grahas'],'九曜或十二宫不全')
        check(len({tuple(point) for item in grid['configurations'] for point in item['grid_points']})==27,'格点数不足')
        check(lookup(doc,'宫主')==c['prashna']['house_lords'] and lookup(doc,'九曜/Moon')==c['grahas']['Moon'],'查询错误')
        check(validate['details'][cid]['grid_matches']==27,'独立对照格点不足')
        if source_root:
            root=source_root.resolve()
            p=(root/row['source_path']).resolve()
            check(p.is_relative_to(root) and digest(p.read_bytes())==row['source_sha256'],'原西洋题包不符')
            check(read(p)['form']==doc['form'],'原题、问题或备选内容不符')
            source_manifest=root/'field_editions/horary'/row['source_layer']/'manifest.json'
            check(digest(source_manifest.read_bytes())==row['source_manifest_sha256'],'原评分清单不符')
    check(groups==needed and manifest['case_count']==4 and manifest['scored_facts']==4 and manifest['new_event_count']==0,'汇总不符')
    check(len(manifest['not_transferred'])==3 and not (seen & {r['event_id'] for r in manifest['not_transferred']}),'漏记未迁移事件')
    return {'ok':True,'compared_to_source_checkout':bool(source_root),'method':METHOD,'case_count':4,'same_event_facts':4,'new_events':0,'layers':dict(groups),'grid_points':108,'omitted':3,'formal_model_calls':0}
def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='action',required=True)
    checker=sub.add_parser('check');checker.add_argument('--source-root',type=Path)
    sub.add_parser('list')
    paper=sub.add_parser('paper');paper.add_argument('case')
    ask=sub.add_parser('lookup');ask.add_argument('case');ask.add_argument('path')
    args=parser.parse_args()
    if args.action=='check':value=verify(args.source_root)
    elif args.action=='list':
        manifest=read(HERE/'manifest.json')
        value=[{k:r[k] for k in ('event_id','source_layer','qids','questioner_block')} for r in manifest['pairs']]
    elif args.action=='paper':value=case_material(args.case)
    else:value=lookup(case_material(args.case),args.path)
    print(json.dumps(value,ensure_ascii=False,allow_nan=False,indent=2))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

