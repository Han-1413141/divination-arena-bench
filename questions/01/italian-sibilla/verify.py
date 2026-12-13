"""Check the public papers against their recorded card order, reference edition and group IDs."""
import csv
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]))
sys.path.insert(0,str(HERE/'reference'))
from bench import Edition, lookup
from order_check import rotated_question
from sibilla import spread
def read(p):
    return json.loads(p.read_bytes())
def verify():
    ed=Edition(HERE)
    result=ed.verify()
    ids=set(ed.index)
    records={r['case_id']:r for r in map(json.loads,(HERE/'observations.jsonl').read_bytes().splitlines())}
    sources={r['case_id']:r for r in read(HERE/'source_catalog.json')}
    assert ids==set(records)==set(sources) and len(ids)==17
    assert {p.relative_to(HERE).as_posix() for p in (HERE/'data').rglob('*.json')}=={r['path'] for r in ed.index.values()}
    group_count=len({r['subject_split_group'] for r in records.values()})
    for cid in ids:
        row=records[cid]; unit=ed.unit(cid); chart=unit['chart']; original=chart['recorded_draw']
        assert row['reported_draw']==original and row['unit_sha256']==ed.index[cid]['sha256'] and row['event_group']==cid
        assert len(original)==len(chart['reference_cards']['observations']) and len(original)>=3
        expected=spread([{'card':c['name_as_reported'],'orientation':c['orientation_reported'],'position':c['role']} for c in original])
        assert expected==chart['reference_cards']
        assert all(lookup(unit,'card',str(i+1))==c for i,c in enumerate(expected['observations']))
        p=ed.paper(cid); alternate=rotated_question(ed,cid,'Q1')['paper']; values=p['form']['questions'][0]['options']
        assert values==list(reversed(alternate['form']['questions'][0]['options']))
        assert chart==alternate['chart'] and 'https://' not in json.dumps(p)
        assert 'organizer_source_url' in sources[cid] and sources[cid]['source_page_sha256']
    human=read(HERE/'human_reference.json'); assert human['correct_on_covered']==sum(v['hits'] for v in human['reference_classes'].values())
    assert human['covered']==sum(v['n'] for v in human['reference_classes'].values()) and human['champion_reference'] is None
    screen=read(HERE/'screening.json'); assert len(screen['topics'])==screen['original_topics_archived']==51
    assert {r['case_id'] for r in screen['topics'] if r['disposition']=='included'}==ids
    assert read(HERE/'commitment.json')['manifest_sha256']==ed.sha256
    return {'verified_cases':len(ids),'score_items':result['counts']['questions'],'events':len(ids),'subject_groups':group_count,'reference_edition':'Masenghini-0027','offline':True,'loaded_private_answers':False}
if __name__=='__main__':print(json.dumps(verify(),indent=2))
