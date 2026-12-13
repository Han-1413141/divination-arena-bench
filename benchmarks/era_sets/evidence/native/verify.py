"""检查年代材料完整性、分组覆盖与待定边界，不接触独立答案和模型回执。"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())
def rows(name):
    return [json.loads(l) for l in (HERE/name).read_text('utf-8-sig').splitlines()]
def check(condition,message):
    if not condition:
        raise SystemExit(message)
for name,expected in read('SHA256SUMS.json')['files'].items():
    check(sha256((HERE/name).read_bytes()).hexdigest()==expected,'文件摘要不符 '+name)
e=rows('events.jsonl')
legacy=rows('legacy_pilot.jsonl')
g=read('source_groups.json')
counts=read('counts.json')
keys={(x['release'],x['event_group']) for x in e}
check(len(keys)==len(e)==411,'原生事件主键有重或有缺')
check(dict(Counter(x['era_class'] for x in e))==counts['native_totals']=={'modern':366,'undated':45},'年代计数不符')
check(len({x['case'] for x in legacy})==len(legacy)==100,'早期百题有重或有缺')
check(Counter(x['era_class'] for x in legacy)=={'reference':6,'modern':94},'早期分卷变动')
for row in g['current_groups']:
    members={x['event_group'] for x in e if row['source_group_id'] in x['source_group_ids']}
    check(members==set(row['event_ids']) and len(members)==row['event_groups'],'来源组不符 '+row['source_group_id'])
for x in e:
    if x['era_evidence_level']=='cast_date':
        check(isinstance(x['original_cast_year'],int),'原盘年缺失 '+x['event_group'])
    elif x['era_class']=='undated':
        check(x['original_cast_year'] is None and x['original_cast_from_classical_source'] is None,'待定不应补年 '+x['event_group'])
check(len(read('original_chart_evidence.json'))==143,'天机原图追踪表缺项')
check(len(read('original_question_evidence.json'))==140,'天机原问追踪表缺项')
print('通过：411 个原生组、57 个来源组和独立的早期 100 题，全部冻结文件摘要吻合。')
