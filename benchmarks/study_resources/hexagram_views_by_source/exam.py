"""One-case, offline deterministic chart views and an adapter to the original edition scorebook."""
import argparse
import hashlib
import json
from pathlib import Path
from engine import yi_rules as yi

HERE=Path(__file__).resolve().parent
METHODS=('xiaochengtu','yilin','meihua_single','meihua_time','xiaoliuren')
def load(path):
    def unique(pairs):
        ans=dict(pairs)
        if len(ans)!=len(pairs):raise ValueError('JSON中有重复键')
        return ans
    return json.loads(path.read_bytes(),object_pairs_hook=unique)
def hs(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def available(r):
    methods=['xiaochengtu','yilin']
    if all(len(v['calculated']['moving_lines'])==1 for v in r['inputs'].values()):methods.append('meihua_single')
    if r['time_inputs'] is not None:methods.extend(('meihua_time','xiaoliuren'))
    return methods
def build_chart(c,method,time,entries):
    values=c['calculated']
    b=yi.rebuild(values['base_hex'],values['changed_hex'],c['month_branch'])
    if values['moving_lines']!=b['moving_positions']:raise ValueError('原动爻和卦象不符')
    if method=='yilin':
        pair='%02d-%02d'%tuple(b['yilin_pair'])
        e=entries[pair]
        if e['chapter_row']!=b['yilin_location']['chapter_row']:raise ValueError('原文栏位不符')
        keys=('pair_key','base_hex','changed_hex','king_wen','chapter_row','printed_target','reference_passage','original_notes','source_leaf','leaf_end','volume')
        return {k:e[k] for k in keys}
    if method in ('xiaochengtu','meihua_single'):
        if b[method] is None:raise ValueError('梅花单动爻体用不适用于本盘')
        return b[method]
    if method in ('meihua_time','xiaoliuren') and time:
        out=yi.lunar_time(**time)[method]
        if method=='meihua_time':out['structural_chart']['month_qi']=yi.month_qi(c['month_branch'])
        return out
    raise ValueError('无起盘所需的实录时间')
def getunit(cid,root=HERE):
    m=load(root/'manifest.json')
    if cid not in m['cases']:raise ValueError('无此案号')
    p=root/'units'/(cid+'.json')
    if hs(p)!=m['cases'][cid]['unit_sha256']:raise ValueError('题包摘要不匹配')
    return load(p)
def variant(row,name):
    label=('A' if 'A' in row['native_forms'] else 'source') if name=='main' else name
    if label not in row['native_forms']:raise ValueError('该来源未冻结此卷序')
    return label
def paper(cid,method,v='main',*,root=HERE):
    row=getunit(cid,root);chosen=variant(row,v)
    if method not in row['views']:raise ValueError('缺少本法所需的完整原观测')
    out=dict(case_id=cid,method=method,variant=chosen,context=row['context'],questions=row['native_forms'][chosen]['questions'],charts=row['views'][method],
             pre_event_casts={qid:{k:x[k] for k in ('recorded','calculated','recorded_calendar') if k in x} for qid,x in row['inputs'].items()})
    if row['instructions']:out['instructions']=row['instructions']
    if row['time_inputs']:out['recorded_lunar_time']=row['time_inputs']
    if row['calendar_lookup']:out['day_cycle']=row['calendar_lookup']
    if row['companion_inputs']:
        out['unscored_companions']=[dict(context=s['context'],options=s['options'],source_notation=s['source_notation'],chart=view)
                                    for s,view in zip(row['companion_inputs'],row['companion_views'][method])]
    if row['other_source_notation']:out['other_source_notation']=row['other_source_notation']
    return out
def lookup(cid,method,question,section,value=None,*,root=HERE):
    doc=paper(cid,method,root=root)
    if question not in doc['charts']:raise ValueError('查盘范围限于本源案所收的问题')
    board=doc['charts'][question]
    if section=='chart':return board
    if section=='recorded':return doc['pre_event_casts'][question]
    if section=='palace' and method=='xiaochengtu':
        return {'cell':board['cells'][str(value)],'forward_path':board['forward_paths'][str(value)]}
    if section=='passage' and method=='yilin':return {k:board[k] for k in ('printed_target','reference_passage','original_notes','source_leaf')}
    if section=='roles' and method in ('meihua_single','meihua_time'):
        return (board if method=='meihua_single' else board['structural_chart'])['roles']
    if section=='day' and value in doc.get('day_cycle',{}):return doc['day_cycle'][value]
    if section=='companions' and 'unscored_companions' in doc:return doc['unscored_companions']
    if section=='time' and method=='xiaoliuren':return board
    raise ValueError('当前盘没有这一项')
def export_native(submission,*,root=HERE):
    obj=load(submission);cid=obj['case_id'];row=getunit(cid,root);v=obj['variant'];m=obj['method']
    doc=paper(cid,m,v,root=root); chosen=doc['variant']
    if obj['paper_sha256']!=digest(doc):raise ValueError('答卷没有绑定这份盘和选项顺序')
    ans=obj['answers'];questions=doc['questions']
    if not isinstance(ans,dict) or not set(ans)<={q['id'] for q in questions}:raise ValueError('未知答题字段')
    # The native evaluator handles answer equivalences. Never move a letter to a different permutation.
    for q in questions:
        qid=q['id']; value=ans.get(qid)
        if value is None:continue
        if q.get('options'):
            opts=q['options']
            if isinstance(value,str) and len(value)==1 and 'A'<=value.upper()<='Z' and value not in opts:
                i=ord(value.upper())-65
                if i>=len(opts):raise ValueError('选项字母超出原卷')
                ans[qid]=opts[i]
    return dict(manifest_sha256=row['native_forms'][chosen]['native_manifest_sha256'],cases={cid:{'answers':ans}})
def cli():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cmd',required=True)
    sub.add_parser('counts')
    for cmd in ('paper','lookup'):
        p=sub.add_parser(cmd);p.add_argument('--case',required=True);p.add_argument('--method',required=True,choices=METHODS)
        if cmd=='paper':p.add_argument('--variant',choices=['main','source','A','B'],default='main')
        else:
            p.add_argument('--question',required=True);p.add_argument('--section',required=True);p.add_argument('--value')
    e=sub.add_parser('export-native');e.add_argument('submission',type=Path)
    a=parser.parse_args()
    if a.cmd=='counts':out=load(HERE/'counts.json')
    elif a.cmd=='paper':out=paper(a.case,a.method,a.variant)
    elif a.cmd=='lookup':out=lookup(a.case,a.method,a.question,a.section,a.value)
    else:out=export_native(a.submission)
    print(json.dumps(out,ensure_ascii=False,indent=2))
if __name__=='__main__':cli()
