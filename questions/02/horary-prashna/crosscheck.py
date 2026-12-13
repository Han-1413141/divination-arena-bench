"""Optional independent numerical check using the local research installation's Swiss Ephemeris/Moshier."""
from __future__ import annotations
import argparse
import itertools
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE=Path(__file__).resolve().parent
FIELDS=('house','rashi','nakshatra','pada','navamsa_house','navamsa_rashi')
CALENDAR=('vara','nakshatra','tithi','yoga','karana')

def diff(a,b):
    return abs((a-b+180)%360-180)
def require(c,m):
    if not c:raise ValueError(m)
def run(study_root):
    sys.path.insert(0,str(study_root.resolve()))
    from chart_plugins.star_calendars import build
    from chart_plugins.star_calendars import western_engine
    ref_version=getattr(western_engine().swe,'version',None)
    if callable(ref_version):ref_version=ref_version()
    manifest=json.loads((HERE/'manifest.json').read_bytes())
    all_results={}
    for row in manifest['pairs']:
        unit=json.loads((HERE/row['path']).read_bytes())
        c=unit['chart'];basis=c['basis'];grid=c['site_time_sensitivity'];local=datetime.fromisoformat(basis['local_datetime'])
        require(local.astimezone(ZoneInfo(basis['source_timezone'])).replace(tzinfo=None)==local.replace(tzinfo=None),'IANA local disagrees')
        configs={tuple(point):entry['configuration'] for entry in grid['configurations'] for point in entry['grid_points']}
        require(len(configs)==27,'Incomplete scenario set')
        center_errors={};delta_lagna=None
        nonmatching=[]
        for point in itertools.product((-1,0,1),repeat=3):
            ilat,ilon,it=point
            dlat=.18 if row['precision_class']=='city_reference' else 1/120
            dlon=.32 if row['precision_class']=='city_reference' else 1/120
            ref=build('jyotish_prashna',dict(time_role='question',datetime=(local+timedelta(seconds=it*30)).isoformat(),
                latitude=basis['latitude']+ilat*dlat,longitude=basis['longitude']+ilon*dlon,site_timezone=basis['source_timezone']))['chart']
            candidate=configs[point]
            equal = ((ref['lagna']['rashi'],ref['lagna']['navamsa_rashi'],ref['lagna']['nakshatra'],ref['lagna']['pada'])==
                     (candidate['d1_lagna'],candidate['d9_lagna'],candidate['lagna_nakshatra'],candidate['lagna_pada']))
            for body,v in candidate['graha_placements'].items():
                equal = equal and all(v[f]==ref['grahas'][body][f] for f in FIELDS)
            equal=equal and all(ref['panchanga'][f]==candidate['panchanga'][f] for f in CALENDAR)
            if not equal: nonmatching.append(point)
            if point==(0,0,0):
                center_errors={n:round(diff(v['longitude_deg'],ref['grahas'][n]['longitude_deg']),7) for n,v in c['grahas'].items()}
                delta_lagna=round(diff(c['lagna']['longitude_deg'],ref['lagna']['longitude_deg']),7)
        require(max(center_errors.values())<.01 and delta_lagna<.001,'Central ephemeris disagreement')
        require(not nonmatching,('Grid classification mismatch',row['event_id'],nonmatching))
        all_results[row['event_id']]={'central_graha_errors_deg':center_errors,'central_lagna_error_deg':delta_lagna,
            'grid_matches':27,'graha_categorical_fields_per_grid':54,'lagna_fields_per_grid':4,'panchanga_fields_per_grid':5,
            'center_D1':c['lagna']['rashi'],'center_D9':c['lagna']['navamsa_rashi'],'D1_scenarios':grid['d1_lagna_signs'],'D9_scenarios':grid['d9_lagna_signs']}
    return {'source_commit':manifest['source_commit'],'engine':'Astronomy Engine 2.1.19 vs Swiss Ephemeris/Moshier','swiss_runtime_version':str(ref_version),'comparison_scope':'九曜黄经和上升的角距误差核对各中心盘。在每个格点另核九曜落宫、星座、月宿、足、D9落宫与星座，上升四个离散字段和五支。','source_time_zone_verified':True,'case_count':4,'grid_points':108,'distinct_source_events_added':0,
            'max_center_graha_error_deg':max(max(v['central_graha_errors_deg'].values()) for v in all_results.values()),
            'max_center_lagna_error_deg':max(v['central_lagna_error_deg'] for v in all_results.values()),'grid_graha_field_matches':108*54,'grid_lagna_field_matches':108*4,'grid_panchanga_matches':108*5,'details':all_results}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--study-root',type=Path,required=True)
    ap.add_argument('--output',type=Path)
    args=ap.parse_args();result=run(args.study_root);raw=(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode()
    if args.output:args.output.write_bytes(raw)
    else:sys.stdout.buffer.write(raw)

