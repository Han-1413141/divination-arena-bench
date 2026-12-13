from pathlib import Path
import json,sys
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from shared_pillars import STEMS,ten_god,by_id,cases
rows=[json.loads(s) for s in (root/'components/ten_gods.jsonl').read_text(encoding='utf8').splitlines()]
assert len(rows)==len(set(x['event_id'] for x in rows))==len(json.loads((root/'components/coverage.json').read_bytes())['included_event_ids'])
c=json.loads((root/'components/coverage.json').read_bytes())
assert {r['id'] for _,r in cases()}==set(c['included_event_ids'])|set(c['unavailable_event_ids'])
assert all(x==by_id(x['event_id']) for x in rows)
assert all(len(set(ten_god(a,b) for b in STEMS))==10 for a in STEMS)
assert by_id('LC10')['chart']['basis']=='event_time' and by_id('LC12')['chart']['basis']=='reference_chart_time'
from assist import CaseSession
ranked = json.loads((root / 'paired/v16_applicability.json').read_bytes())['records']
for record in ranked:
    case_id = record['event_id']
    native = CaseSession(case_id, 'liuyao').lookup(['ten_gods'])
    transferred = CaseSession(case_id, 'yizhan').lookup(['ten_gods'])
    assert [pillar['ganzhi'] for pillar in native['pillars']] == record['source_four_pillars']
    assert native == transferred and native['basis'] == 'divination_time'
print(len(rows),'original time records verified')
