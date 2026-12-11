"""Check input preservation, methods, source sections, paper hashes, edition hashes and optional source-volume bytes."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from exam import HERE,available,paper,lookup,getunit,build_chart,export_native,load,digest,hs
from engine.yilin_witness import scan_volume,LABEL,NAMES
from engine import yi_rules as yi

def verify(study_root=None,volumes=None,*,repo=None,data_root=HERE):
    roster=load(data_root/'manifest.json')
    src={r['case_id']:r for r in load(data_root/'researcher/source_index.json')}
    assert set(src)==set(roster['cases'])
    assert hs(data_root/'references/yilin_selected.json')==roster['selected_yilin_sha256'] and hs(HERE/'engine/yi_rules.py')==roster['rule_sha256']
    entries=load(data_root/'references/yilin_selected.json')
    counts=load(data_root/'counts.json')
    expected=load(data_root/'paper_hashes.json') if (data_root/'paper_hashes.json').is_file() else None
    raw=None;witness=None
    if repo is not None:
        volumes=repo/"raw_data/field_sources/reference_texts/yilin"
    if study_root or repo:
        from rebuild import extract
        raw=extract(study_root,repo=repo)
    if volumes:
        witness={}
        for i in range(1,5):witness.update(scan_volume(volumes/f'KR3g0029_{i:03}.txt',i))
    for k,entry in entries.items():
        a,b=entry['king_wen'];assert LABEL[entry['printed_target']]==NAMES[b-1] and entry['reference_passage']
        if witness is not None:
            e=witness[(a,entry['chapter_row'])]
            assert (entry['source_leaf'],entry['raw_witness'],entry['printed_target'])==(e['source_leaf'],e['raw_witness'],e['printed_target'])
    hashes={}; exports=0;compare=Counter()
    with TemporaryDirectory() as temp:
        p=Path(temp)/'empty.json'
        for cid,meta in roster['cases'].items():
            row=getunit(cid,data_root);methods=available(row);assert methods==meta['method_views']==list(row['views'])
            if raw is not None:
                cmp=raw[cid]
                for k in ('context','instructions','native_forms','inputs','time_inputs','companion_inputs','other_source_notation','calendar_lookup'):
                    assert row[k]==cmp[k],(cid,k)
            if row['group'].startswith('jp'):
                assert row['time_inputs'] is None and all(c['month_branch'] is None for c in row['inputs'].values())
            for method in methods:
                for qid,c in row['inputs'].items():
                    board=build_chart(c,method,row['time_inputs'],entries)
                    assert row['views'][method][qid]==board==lookup(cid,method,qid,'chart',root=data_root)
                    if method=='xiaochengtu':
                        for cell in board['cells']:assert lookup(cid,method,qid,'palace',cell,root=data_root)['cell']==board['cells'][cell]
                    elif method=='yilin':
                        assert lookup(cid,method,qid,'passage',root=data_root)['reference_passage']==entries[board['pair_key']]['reference_passage']
                    elif method in ('meihua_single','meihua_time'):
                        assert 'body' in lookup(cid,method,qid,'roles',root=data_root)
                    elif method=='xiaoliuren':
                        assert lookup(cid,method,qid,'time',root=data_root)['hour_palace'] in board['palaces']
                    compare[method]+=1
                for var,native in row['native_forms'].items():
                    o=paper(cid,method,var,root=data_root)
                    assert o['questions']==native['questions'] and src[cid]['variants'][var]['native_unit_sha256']==native['native_unit_sha256']
                    if var!='source':
                        for q, orig in zip(o['questions'],row['native_forms']['source']['questions'],strict=True):
                            assert q['id']==orig['id'] and q['prompt']==orig['prompt'] and sorted(q['options'])==sorted(orig['options'])
                    tags=set(o)-{'case_id','method','variant','context','questions','charts','pre_event_casts','instructions','recorded_lunar_time','day_cycle','unscored_companions','other_source_notation'}
                    assert not tags
                    hashed=digest(o)
                    hashes.setdefault(cid,{}).setdefault(method,{})[var]=hashed
                    options=all(q.get('options') for q in o['questions'])
                    response={q['id']:'A' for q in o['questions']} if options else {}
                    p.write_text(json.dumps(dict(case_id=cid,variant=var,method=method,paper_sha256=hashed,answers=response)),'utf8')
                    mapped=export_native(p,root=data_root)
                    assert mapped['manifest_sha256']==native['native_manifest_sha256']
                    assert mapped['cases'][cid]['answers']==({q['id']:q['options'][0] for q in o['questions']} if options else {})
                    exports+=1
    assert counts['source_events']==len(hashes)==26 and len({r['event_key'] for r in src.values()})==26
    assert counts['source_questions']==sum(len(r['qids']) for r in roster['cases'].values())==29
    assert {m:c['questions'] for m,c in counts['methods'].items()}==dict(compare)
    if expected is not None:assert hashes==expected,'冻结卷题面摘要不符'
    if (data_root/'PUBLIC_FILES.json').exists():
        files=load(data_root/'PUBLIC_FILES.json')
        for relative,d in files.items():
            f=(data_root/relative).resolve();assert f.is_relative_to(data_root) and hs(f)==d
    return hashes,dict(source_cases=len(hashes),source_questions=counts['source_questions'],method_question_views=sum(compare.values()),
             method_question_counts=dict(compare),issued_case_variant_forms=exports,answer_adapter_roundtrips=exports,source_form_content_and_order='保留原题ID、问题与选项顺序',
             added_independent_questions=0,transferred_champion_results=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();source=p.add_mutually_exclusive_group();source.add_argument('--study-root',type=Path);source.add_argument('--repo',type=Path);p.add_argument('--source-dir',type=Path)
    args=p.parse_args();hsums,report=verify(args.study_root.resolve() if args.study_root else None,args.source_dir,repo=args.repo.resolve() if args.repo else None)
    record=HERE/'validation.json'
    if record.exists():assert report==load(record)
    print(json.dumps(report,ensure_ascii=False,indent=2))
