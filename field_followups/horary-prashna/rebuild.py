"""Reproduce from the field-v0.1.0 public western units and the repository's v1.7 Prashna engine."""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
METHOD = 'jyotish_prashna'
TAG_COMMIT = '3d50a33cf068cafd9d5b9fa2323ec790fd342799'
BASE = 'field_editions/horary'
STRATA = ('prospective', 'retrospective', 'archive')
SOURCE_LOCKS = {
    "archive/manifest.json": "331b9d4ab5fd7c91e4c9a09d8dbed4793831b3dac39308cfa650f60dc3d6f3e3",
    "chart_observations.json": "a74b647ae716138baa79570070e313322f4a6e46de53d3ce6fa542fa856f9188",
    "prospective/manifest.json": "4e49bff4e63cf86c044c44f22afb2d272c36775bbdb9f1d5bf1ee0cdcbfef4cc",
    "retrospective/manifest.json": "3e4d35bb963446d50ba800d9dd5f58d62f7fcfeca6c3bc78ac16201a7c18a153"
}
SOURCE_CATALOGUE = {
    'HX7764E3C111':('prospective','city_reference'),
    'HXC1073F6CAD':('prospective','printed_arcminute'),
    'HX4D45C9672D':('retrospective','city_reference'),
    'HX9D4BE60302':('archive','city_reference'),
}
ENGINE_FILES = {
    "horary_prashna_v17/__init__.py": "7eb2817321460346d3cb16e486ef2402354410092c7d26fd44161c8d3a452b09",
    "prashna_pairs/__init__.py": "32509186b54dbc800c605497f0bad5cc47d2751146f854cfc13f28bd8c9d6c7b",
    "method_support/indic_charts.py": "691b2f00d5ed837a04186a9e81115075726cd7635858249b92c0e7d25251d25e",
    "method_support/world_charts.py": "f16df3a13dc1c0f250e8826ec3ff0786e172c681e654739724879db97c17ccda",
    "method_support/world_vendor/astronomy_engine.py": "5f3a17c0b14290d084eeb0d29b00b3139cd1703a8d30fa5eb141398a24719261",
    "bench.py": "a689ec688c375d505877a75d051db180af87045c911719087a9d8c58aa39e91d"
}

def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def content_digest(obj):
    return sha(json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def serialized(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
def check(condition,message):
    if not condition:
        raise ValueError(message)
def read_public(path,lock):
    raw=path.read_bytes()
    check(sha(raw)==lock,'Public source hash mismatch: '+path.name)
    return json.loads(raw)

def reconstruct(repo):
    repo=Path(repo).resolve()
    for name,h in ENGINE_FILES.items():
        check(sha((repo/name).read_bytes().replace(b'\r\n',b'\n'))==h,'Engine differs from field-v0.1.0: '+name)
    sys.path.insert(0,str(repo))
    from horary_prashna_v17 import solve
    from bench import public_only
    root=repo/BASE
    observation=read_public(root/'chart_observations.json',SOURCE_LOCKS['chart_observations.json'])
    rows=[]
    packets={}
    omitted=[]
    for group in STRATA:
        relative=f'{group}/manifest.json'
        west_manifest=read_public(root/relative,SOURCE_LOCKS[relative])
        for w in west_manifest['cases']:
            cid=w['id']
            record=observation[cid]
            if cid not in SOURCE_CATALOGUE:
                check(record['input_kind']=='published_question_wheel' and record['published_location'] is None,'Unregistered complete observation')
                omitted.append({'event_id':cid,'layer':group,'questioner_block':record['same_querent_block'],'reason':'原盘未披露起问地点，不能独立计算印度时地问盘。','published_time_note':record['observed_time_note']})
                continue
            expected_group, precision=SOURCE_CATALOGUE[cid]
            check(group==expected_group and record['input_kind']=='original_question_datetime_and_place','Source stratum or observation type changed')
            source_name=f"{group}/{w['path']}"
            source=read_public(root/source_name,w['sha256'])
            public_only(source)
            check(source['case_id']==cid and record['event_cluster']==cid and source['method']=='western_horary' and w['qids']==['Q1'],'Wrong source identity')
            orig=source['chart']['取盘']
            local=datetime.fromisoformat(record['used_civil_datetime'])
            check(local.isoformat()==orig['当地问事时间'] and local.astimezone(timezone.utc)==datetime.fromisoformat(orig['世界时']),'UTC disagrees')
            for key,cn in [('used_latitude','纬度'),('used_longitude','经度'),('used_iana_timezone','时区'),('published_location','地名')]:
                check(orig[cn]==record[key],'Source observation and prechart differ')
            basis={'time_role':'question','calendar':'Gregorian','local_datetime':local.isoformat(),'utc':orig['世界时'],'latitude':orig['纬度'],'longitude':orig['经度'],'site_timezone':orig['时区']}
            geo=dict(orig)
            # v1.7 selects its city grid from this marker. Preserve the original wording in the generated record.
            if precision=='city_reference':
                geo['坐标依据']='市中心精度分组（采用已披露的城市代表点）。'+record['coordinate_basis']
            working={'case_id':cid,'form':source['form'],'chart':{'取盘':geo,'起盘依据':basis}}
            packet=solve(working)
            c=packet['chart']
            c['basis']['location_precision']=record['coordinate_basis']
            c['basis']['site_timezone']=orig['时区']
            # Computation is tied to civil time plus the published offset. No new witness time is inferred.
            c['basis']['time_definition']='采用原问记录的当地时地。未记录印度占者受理时间或现场征兆。'
            c['site_time_sensitivity']['precision_class']=precision
            check(c['site_time_sensitivity']['latitude_step_deg']==(.18 if precision=='city_reference' else round(1/120,7)),'Wrong latitude grid')
            check(c['site_time_sensitivity']['scenario_count']==27 and c['site_time_sensitivity']['time_step_seconds']==30,'Wrong time grid')
            public_only(packet)
            check(source['form']==packet['form'],'Changed wording/options')
            packets[cid]=packet
            rows.append({'event_id':cid,'event_cluster':record['event_cluster'],'questioner_block':record['same_querent_block'],'source_layer':group,'method':METHOD,'qids':w['qids'],
                         'source_manifest_sha256':SOURCE_LOCKS[relative],'source_path':BASE+'/'+source_name,'source_sha256':w['sha256'],
                         'source_observation_sha256':content_digest(record),'form_sha256':content_digest(source['form']),
                         'path':'data/'+cid+'.json','sha256':sha(serialized(packet)),
                         'origin':record['origin'],'precision_class':precision,'source_scoring_identity':{'manifest_sha256':SOURCE_LOCKS[relative],'case_id':cid,'qid':'Q1'}})
    check(len(rows)==4 and len(omitted)==3,'Wrong number of events')
    manifest={'edition':'prashna-field02-1','source_tag':'field-v0.1.0','source_commit':TAG_COMMIT,'method':METHOD,'registry_method':'in.prasna','case_count':4,'scored_facts':4,'new_event_count':0,'source_events_evaluated':7,
              'layers':{k:sum(r['source_layer']==k for r in rows) for k in STRATA},'human_reference':None,'champion_accuracy':None,'model_attempts':0,'pairs':rows,'not_transferred':omitted}
    return packets,manifest
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository',type=Path,required=True)
    parser.add_argument('--output',type=Path,help='Optional new directory. Without it, verify the included data.')
    args=parser.parse_args()
    packets,manifest=reconstruct(args.repository)
    bundle={'data/'+cid+'.json':serialized(packet) for cid,packet in packets.items()}
    bundle['manifest.json']=serialized(manifest)
    if args.output:
        args.output.mkdir(parents=True,exist_ok=False)
        for name,raw in bundle.items():
            p=args.output/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
    else:
        for name,raw in bundle.items():
            check((HERE/name).read_bytes()==raw,'Different packet: '+name)
    print(json.dumps({'verified_cases':len(packets),'new_events':0,'layers':manifest['layers']},ensure_ascii=False))
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()

