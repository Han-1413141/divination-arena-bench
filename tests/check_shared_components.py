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
print(len(rows),'original time records verified')
