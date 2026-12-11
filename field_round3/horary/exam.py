"""五个读者竞猜事件的离线出卷、查盘和按内容判分。"""
import argparse,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
GROUPS=('prospective','retrospective','indian_native')
def check(ok,why):
    if not ok:raise ValueError(why)
def clean_pairs(pairs):
    result={}
    for k,v in pairs:
        check(k not in result,'重复 JSON 键')
        result[k]=v
    return result
def read(p):return json.loads(p.read_bytes(),object_pairs_hook=clean_pairs)
def hashfile(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest(group):
    check(group in GROUPS,'未知分卷')
    ed=read(HERE/'editions.json')['groups'][group]
    path=HERE/group/'manifest.json';check(hashfile(path)==ed['manifest_sha256'],'分卷摘要不符')
    return read(path),ed
def material(group,cid):
    m,_=manifest(group);matches=[r for r in m['cases'] if r['id']==cid];check(len(matches)==1,'不属于本卷的案号')
    r=matches[0];check(r['path']==f"data/{r['method']}/{cid}.json" and r['event_cluster']==cid,'案例路径与案号不符')
    p=HERE/group/r['path']; check(hashfile(p)==r['sha256'],'题包摘要不符')
    doc=read(p);check(doc['case_id']==cid and doc['method']==r['method'],'题包身份不符')
    return doc
def lookup(doc,field):
    chart=doc['chart']
    if field=='index':return sorted(chart)
    if field=='all':return chart
    obj=chart
    for k in field.split('/'):
        if isinstance(obj,dict) and k in obj:obj=obj[k]
        elif isinstance(obj,list) and k.isascii() and k.isdigit() and int(k)<len(obj):obj=obj[int(k)]
        else:raise ValueError('该题未记载此字段')
    return obj
def score(group,sub,key):
    m,ed=manifest(group);h=ed['manifest_sha256']
    check(sub['manifest_sha256']==key['manifest_sha256']==h,'答卷或评分册未绑定本版本')
    ids={r['id'] for r in m['cases']}
    check(set(key['cases'])==ids and set(sub['cases'])<=ids,'存在额外或缺失的案号')
    states={s:0 for s in ('correct','incorrect','missing','unknown','invalid','abstained')}
    details={}
    for cid in sorted(ids):
        rule=key['cases'][cid]['Q1']; record=sub['cases'].get(cid)
        if cid not in sub['cases']:state='missing'
        elif not isinstance(record,dict):state='invalid'
        elif record.get('status') in ('unknown','invalid','abstained'):state=record['status']
        elif record.get('status')!='completed' or not isinstance(record.get('answers'),dict):state='invalid'
        elif set(record['answers'])!={'Q1'}:state='invalid'
        else:
            value=record['answers']['Q1']
            if value in (None,''):state='abstained'
            elif type(value)!=str or value.strip() not in ('是','否'):state='invalid'
            else:state='correct' if value.strip()==rule['expected'] else 'incorrect'
        states[state]+=1;details[cid]=state
    n=len(ids);answered=states['correct']+states['incorrect']
    return {'group':group,'correct':states['correct'],'total':n,'accuracy_all':states['correct']/n,'answered':answered,'coverage':answered/n,'states':states,'details':details}
def symbols(obj):
    if isinstance(obj,dict):
        for k,v in obj.items():yield k;yield from symbols(v)
    elif isinstance(obj,list):
        for v in obj:yield from symbols(v)
    elif isinstance(obj,str):yield obj
def verify():
    inv=read(HERE/'PUBLIC_FILES.json')
    for name,d in inv.items():
        p=(HERE/name).resolve();check(p.is_relative_to(HERE) and p.is_file() and hashfile(p)==d,'公开文件摘要不符')
    seen=set();n=0;ids={};forms={};bad={'answer','answers','ground_truth','feedback_url','truth','expected','source_url','champion_answer'}
    for group in GROUPS:
        m,e=manifest(group);rows=m['cases'];ids[group]=set()
        for r in rows:
            cid=r['id'];check(cid not in ids[group],'卷内重复案号');ids[group].add(cid);n+=1
            doc=material(group,cid);check(not any(x in bad or '://' in x for x in symbols(doc)),'受试材料包含答案或外部导航')
            q=doc['form']['questions'];check(len(q)==1 and q[0]['id']=='Q1' and sorted(q[0]['options'])==['否','是'],'事实项或选项错误')
            if cid in forms:check(doc['form']==forms[cid],'同案两种术数的题面不同')
            forms[cid]=doc['form'];seen.add(cid)
            check(lookup(doc,'index') and len(lookup(doc,'天体') if group!='indian_native' else lookup(doc,'grahas'))>=9,'缺少可查星体')
        h=e['manifest_sha256']
        control={'manifest_sha256':h,'cases':{i:{'Q1':{'expected':'是'}} for i in ids[group]}}
        for val,state in [('是','correct'),('否','incorrect'),('A','invalid'),('','abstained')]:
            sub={'manifest_sha256':h,'cases':{i:{'status':'completed','answers':{'Q1':val}} for i in ids[group]}}
            check(score(group,sub,control)['states'][state]==len(ids[group]),'公开构造的评分检查失败')
    check(n==6 and len(seen)==5 and ids['indian_native']<=ids['prospective'] and not ids['prospective']&ids['retrospective'],'分卷计数不符')
    return {'ok':True,'case_packets':n,'independent_events':len(seen),'method_views':{k:len(v) for k,v in ids.items()},'formal_model_attempts':0}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest='cmd',required=True);sub.add_parser('check')
    for cmd in ('list','paper','lookup','order-check','score'):
        p=sub.add_parser(cmd);p.add_argument('group',choices=GROUPS)
        if cmd in ('paper','lookup','order-check'):p.add_argument('case')
        if cmd=='lookup':p.add_argument('field')
        if cmd=='score':
            p.add_argument('--submissions',type=Path,required=True);p.add_argument('--key',type=Path,required=True)
    a=ap.parse_args()
    if a.cmd=='check':ret=verify()
    elif a.cmd=='list':ret=manifest(a.group)[0]['cases']
    elif a.cmd=='score':ret=score(a.group,read(a.submissions),read(a.key))
    else:
        ret=material(a.group,a.case)
        if a.cmd=='lookup':ret=lookup(ret,a.field)
        if a.cmd=='order-check':ret['form']['questions'][0]['options'].reverse()
    print(json.dumps(ret,ensure_ascii=False,indent=2,allow_nan=False))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf8')
    main()

