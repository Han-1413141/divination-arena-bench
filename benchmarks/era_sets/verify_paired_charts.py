"""Offline validation for the era-aware paired chart entry point; emits only counts and status."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from paired_charts import EraCharts, ERAS, METHODS, content_sha, parse

def cli(entry, args, ok):
    p=subprocess.run([sys.executable,'-B','-X','utf8',str(entry),*args],capture_output=True)
    if (p.returncode==0)!=ok or (not ok and p.stdout.strip()):
        raise ValueError('命令的准入或拒绝结果异常')
    return parse(p.stdout) if ok else None

def validate(entry):
    era_root=entry.parent
    api=EraCharts(era_root.parent,era_root)
    rows={e:api.rows(e) for e in ERAS}
    counts={e:cli(entry,['--era',e,'counts'],True) for e in ERAS}
    assert sum(r['source_questions'] for r in counts.values())==29
    assert sum(r['source_events'] for r in counts.values())==26
    frozen=api.forms;case_views=0;question_views=0;lookups=0
    for era,group in rows.items():
        assert cli(entry,['--era',era,'list'],True)==group
        for row in group:
            case=row['case_id']
            if row['status']!='available':
                continue
            for method in row['method_views']:
                for v in row['permitted_variants']:
                    doc=api.issue(era,case,method,v)
                    assert content_sha(doc)==frozen[case][method][v]
                    assert [q['id'] for q in doc['questions']]==row['source_question_ids']
                    case_views+=1
                for q in row['source_question_ids']:
                    # All boards from this entrance agree with the frozen paper and carry no answer metadata.
                    assert api.issue(era,case,method,section='chart',question=q)==doc['charts'][q]
                    question_views+=1;lookups+=1
    listed=next(r for group in rows.values() for r in group if r['status']=='available')
    cid=listed['case_id'];era=listed['era'];m=listed['method_views'][0];q=listed['source_question_ids'][0]
    denied=[
       ['counts'],['--era','all','counts'],['--era',era,'--era',era,'list'],
       ['--era','undated','paper','--case',cid,'--method',m],
       ['--era','reference','lookup','--case',cid,'--method',m,'--question',q,'--section','chart'],
       ['--era','classical' if era=='modern' else 'modern','paper','--case',cid,'--method',m],
       ['--era',era,'lookup','--case',cid,'--method',m,'--question','bad-question','--section','chart'],
       ['--era',era,'lookup','--case',cid,'--method',m,'--question',q,'--section','answers'],
       ['--era',era,'export-native'],['--era',era,'paper','--case','../case','--method',m]]
    for held in rows['undated']+rows['reference']:
        denied.append(['--era',held['era'],'lookup','--case',held['case_id'],'--method',held['method_views'][0],
                       '--question',held['source_question_ids'][0],'--section','chart'])
        denied.append(['--era',era,'paper','--case',held['case_id'],'--method',held['method_views'][0]])
    for args in denied:cli(entry,args,False)
    assert question_views==sum(v['admissible_method_questions'] for v in counts.values())
    return dict(era_event_index_sha256=api.scope['event_classification_sha256'],era_scope_index_sha256=hashlib.sha256((era_root/'scope_index.json').read_bytes()).hexdigest(),
                by_era=counts,eligible_source_questions=sum(c['admissible_questions'] for c in counts.values()),
                eligible_method_questions=question_views,frozen_case_forms_checked=case_views,chart_queries_checked=lookups,
                denied_calls_checked=len(denied),no_answer_cli=True,model_attempts=0)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--entry',type=Path,default=Path(__file__).resolve().with_name('paired_charts.py'))
    print(json.dumps(validate(p.parse_args().entry.resolve()),ensure_ascii=False,indent=2))
