"""整案抽取跨术数同卷。依赖 numpy、scipy。本程序没有网络客户端。"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from public_bank import canonical, connected, data, digest, excluded_ids, need, object_hash, register

HERE=Path(__file__).resolve().parent
DEFAULT_REPO=HERE.parents[2]/'github_release/divination-arena-bench-v1.3'

class Unavailable(ValueError):
    def __init__(self,report):
        self.report=report
        super().__init__(report['reason'])

def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    payload=(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    if path.exists():need(path.read_bytes()==payload,'输出已存在且字节不同，另用新文件名')
    else:
        with path.open('xb') as out:out.write(payload)

def plan_pool(bank,methods,evidence,exclude,views):
    cases=bank['cases']
    all_methods={m for r in cases.values() for m in r['views']}
    all_levels={v['evidence'] for r in cases.values() for v in r['views'].values()}
    need(methods<=all_methods,'未知术数 '+str(sorted(methods-all_methods)))
    need(evidence<=all_levels,'未知证据层 '+str(sorted(evidence-all_levels)))
    valid_ids=set(cases)|{x['event'] for x in cases.values()}
    need(exclude<=valid_ids,'未识别的排除案号 '+str(sorted(exclude-valid_ids)))
    groups=[];dropped_by_exclusion=[];dropped_by_filter=[]
    for group in connected(cases):
        if any(c in exclude or cases[c]['event'] in exclude for c in group):
            dropped_by_exclusion+=group;continue
        eligible={cid:[m for m,v in sorted(cases[cid]['views'].items()) if (not methods or m in methods)
                       and (not evidence or v['evidence'] in evidence) and (views=='both' or (views=='derived')==v['derived'])] for cid in group}
        if not all(eligible.values()):dropped_by_filter+=group;continue
        groups.append(eligible)
    cap=Counter();active_ids=[]
    for g in groups:
        for c,ms in g.items():
            active_ids.append(c)
            for m in ms:cap[m]+=len(cases[c]['qids'])
    sizes=[sum(len(cases[c]['qids']) for c in g) for g in groups]
    reaches=1
    for size in sizes:reaches|=reaches<<size
    reachable=[i for i in range(reaches.bit_length()) if (reaches>>i)&1]
    return groups,{'case_packets':len(active_ids),'event_clusters':len({cases[c]['event'] for c in active_ids}),'sampling_blocks':len(groups),
        'total_slot_capacity':sum(sizes),'possible_total_slots_without_method_quota':reachable,'method_slot_upper_bounds':dict(sorted(cap.items())),
        'excluded_packets_after_group_expansion':sorted(dropped_by_exclusion),'blocked_by_method_or_evidence':sorted(dropped_by_filter),
        'available_methods':sorted(all_methods),'available_evidence_levels':sorted(all_levels)}

def select(bank,total,methods,evidence,exclude,views,quotas,seed):
    import numpy as np
    from scipy import __version__ as scipy_version
    from scipy.optimize import milp,Bounds,LinearConstraint
    from scipy.sparse import coo_matrix
    need(isinstance(total,int) and total>0,'总项数必须为正整数')
    need(all(isinstance(v,int) and v>=0 for v in quotas.values()) and sum(quotas.values())<=total,'配额超出总量或非整数')
    need(not methods or set(quotas)<=methods,'配额含未允许术数')
    groups,cap=plan_pool(bank,methods,evidence,exclude,views)
    caps=cap['method_slot_upper_bounds']
    fail={'requested':{'total':total,'quota':quotas},'capacity':cap,'status':'infeasible','output_paper':None}
    if total not in cap['possible_total_slots_without_method_quota'] or any(q>caps.get(m,0) for m,q in quotas.items()):
        raise Unavailable(dict(fail,reason='在整案、关联组和证据筛选下，所要求的总项数或单法配额超出可选容量。'))
    cases=bank['cases'];n_groups=len(groups);variables=[];constraints=[];lb=[];ub=[]
    universe={m for g in groups for ms in g.values() for m in ms}
    need(all(m in cap['available_methods'] for m in quotas),'未知配额方法')
    weights=[0.0]*n_groups;total_row={};quota_rows={m:{} for m in sorted(quotas)}
    def add(row,minv,maxv):
        constraints.append(row);lb.append(minv);ub.append(maxv)
    for gi,group in enumerate(groups):
        for cid,ms in group.items():
            eq={gi:-1};size=len(cases[cid]['qids'])
            for method in ms:
                j=n_groups+len(variables);variables.append((cid,method))
                eq[j]=1;total_row[j]=size
                if method in quota_rows:quota_rows[method][j]=size
                h=hashlib.sha256(canonical([seed,'selection',cid,method])).digest()
                weights.append(int.from_bytes(h[:4],'big')/2**32-0.5)
            add(eq,0,0)
    add(total_row,total,total)
    for m,row in quota_rows.items():add(row,quotas[m],quotas[m])
    ri=[];ci=[];v=[]
    for i,row in enumerate(constraints):
        for j,val in row.items():ri.append(i);ci.append(j);v.append(float(val))
    matrix=coo_matrix((v,(ri,ci)),shape=(len(constraints),len(weights))).tocsc()
    res=milp(np.array(weights),integrality=np.ones(len(weights),dtype=np.int8),bounds=Bounds(0,1),constraints=LinearConstraint(matrix,lb,ub),options={'mip_rel_gap':0.0})
    if res.status==2:raise Unavailable(dict(fail,reason='容量足够，但整案、关联组、同案视图互斥与这些术数配额联合无整数解。'))
    need(res.success and res.status==0,'求解器未完成，未判定不可行也不生成试卷 '+str(res.message))
    chosen={c:m for x,(c,m) in zip(res.x[n_groups:],variables) if x>0.5}
    for g in groups:need(not (set(g)&chosen.keys()) or set(g)<=chosen.keys(),'关联组没有整组入选')
    ordered=sorted(chosen,key=lambda c:(object_hash([seed,'presentation',c]),c))
    rows=[];by_method=Counter()
    for cid in ordered:
        case=cases[cid];method=chosen[cid];view=case['views'][method]
        rows.append({'case':cid,'event_id':case['event'],'source_blocks':case['source_blocks'],'method':method,
                     'qids':case['qids'],'source_method':case['base_method'],**{k:view[k] for k in ['path','sha256','evidence','derived','manifest','printed_qids','questions_sha256']}})
        by_method[method]+=len(case['qids'])
    need(sum(by_method.values())==total and all(by_method[k]==v for k,v in quotas.items()),'求解结果没有满足所请求数量')
    need(len(ordered)==len(set(ordered)),'一案入选多个视图')
    contract={'bank_version':bank['version'],'public_metadata_sha256':bank['commitments'],'seed':seed,'total':total,'requested_quota':dict(sorted(quotas.items())),
              'allowed_methods':sorted(methods),'allowed_evidence_levels':sorted(evidence),'view_policy':views,'excluded_ids':sorted(exclude),
              'solver':'scipy.optimize.milp','scipy_version':scipy_version,'numpy_version':np.__version__,'sampler_sha256':digest(Path(__file__)),
              'reader_sha256':digest(HERE/'public_bank.py')}
    out={'schema':'research-offline-paper/1','contract':contract,'cases':rows,'count':{'packet_count':len(rows),'independent_event_clusters':len({r['event_id'] for r in rows}),
         'sampling_blocks':sum(bool(set(g)&chosen.keys()) for g in groups),'scored_slots':sum(by_method.values()),'printed_questions':sum(len(r['printed_qids']) for r in rows),'by_method':dict(sorted(by_method.items()))},
         'semantics':'一个题包最多选一个术数视图。计分项以案号和题号共同标识，重复测量按事件组披露；同一来源组不拆开。'}
    out['paper_sha256']=object_hash(out)
    return out

def audit(bank,paper):
    saved=dict(paper);claimed=saved.pop('paper_sha256');need(object_hash(saved)==claimed,'卷摘要改变')
    contract=paper['contract']
    need(contract['public_metadata_sha256']==bank['commitments'] and contract['bank_version']==bank['version'],'上游公开分卷已变化')
    need(contract['reader_sha256']==digest(HERE/'public_bank.py') and contract['sampler_sha256']==digest(Path(__file__)),'冻结程序版本不符')
    regenerated=select(bank,contract['total'],set(contract['allowed_methods']),set(contract['allowed_evidence_levels']),set(contract['excluded_ids']),
                       contract['view_policy'],contract['requested_quota'],contract['seed'])
    need(regenerated==paper,'无法按冻结输入完整复现')
    return {'verified':True,'paper_sha256':claimed,**paper['count']}

def main():
    p=argparse.ArgumentParser(__doc__);p.add_argument('action',choices=['capacity','sample','verify']);p.add_argument('--root',type=Path,default=DEFAULT_REPO)
    p.add_argument('--methods',nargs='+',default=[]);p.add_argument('--evidence',nargs='+',default=[])
    p.add_argument('--views',choices=['original','derived','both'],default='original');p.add_argument('--exclude',type=Path,action='append',default=[])
    p.add_argument('--total',type=int);p.add_argument('--quota',action='append',default=[],help='术数=计分项数，可重复')
    p.add_argument('--seed');p.add_argument('--out',type=Path);p.add_argument('--paper',type=Path)
    args=p.parse_args();bank=register(args.root)
    if args.action=='verify':
        need(args.paper is not None,'请给 --paper');result=audit(bank,data(args.paper))
    else:
        excl=excluded_ids(args.exclude)
        if args.action=='capacity':_,result=plan_pool(bank,set(args.methods),set(args.evidence),excl,args.views)
        else:
            pairs=[s.split('=',1) for s in args.quota];need(all(len(x)==2 for x in pairs),'配额格式为 方法=整数')
            quotas={k:int(v) for k,v in pairs};need(len(quotas)==len(pairs),'同一方法重复指定配额')
            total=sum(quotas.values()) if args.total is None and quotas else args.total
            need(args.seed and args.out,'请指定 --seed 和 --out')
            paper=select(bank,total,set(args.methods),set(args.evidence),excl,args.views,quotas,args.seed)
            write_new(args.out,paper)
            result={'file_sha256':digest(args.out),'paper_sha256':paper['paper_sha256'],**paper['count']}
    print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=='__main__':
    try:main()
    except Unavailable as exc:print(json.dumps(exc.report,ensure_ascii=False,indent=2));sys.exit(2)
    except (ValueError,OSError,KeyError) as exc:print(str(exc),file=sys.stderr);sys.exit(1)
