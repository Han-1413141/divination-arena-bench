"""Reproduce counts from frozen public Git objects. Does not inspect scoring keys or submissions."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlparse

HERE=Path(__file__).resolve().parent
BASE="8ab9a54b5cc1a7b4b509074e20408f5ac40c196c"
DEP="1583dc06a8336d433b885fa5f9293b738f18d8f9"
F1="3d50a33cf068cafd9d5b9fa2323ec790fd342799"
F2="f3015c27e4df31bb24b8f6e7d48d818ac8d07deb"
RELEASES={"v1.8.0":BASE,"sources-v1.8.0-r1":DEP,"field-v0.1.0":F1,"field-v0.2.0":F2}
BASE_GROUPS={"LNCFE8EB5E2AC","LNCE573C5AA0E","RN-V18-EV-01"}
def read(repo,commit,path):
    return subprocess.check_output(["git","-C",str(repo),"show",f"{commit}:{path}"])
def js(repo,commit,path):
    return json.loads(read(repo,commit,path))
def table(repo,commit,path):
    return list(csv.DictReader(io.StringIO(read(repo,commit,path).decode("utf-8-sig"))))
def check(test,msg):
    if not test: raise ValueError(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def by(rows,field):
    groups=defaultdict(list)
    for r in rows:groups[r[field]].append(r)
    return groups
def italian_topic(url):
    m=re.search(r"cuorifiori\.forumattivo\.it/t(\d+)",url)
    if not m:raise ValueError(url)
    return m[1]

def audit(repo):
    cases=table(repo,DEP,"raw_data/catalog/cases.csv")
    q=table(repo,DEP,"raw_data/questions-v1.8.0.csv")
    base_by=by(cases,"event_group")
    shared={k:v for k,v in base_by.items() if len(v)>1}
    check(set(shared)==BASE_GROUPS,"unexpected event clusters")
    # Anchor the supplemental source index to the two actual frozen registries.
    original_ids={}
    for name in ("editions.json","supplements.json"):
        for ed in js(repo,BASE,name)["editions"]:
            m=(Path(ed["root"])/"manifest.json").as_posix()
            contents=read(repo,BASE,m)
            check(sha(contents)==ed["manifest_sha256"],m)
            for c in json.loads(contents)["cases"]:
                check(c['id'] not in original_ids,c['id'])
                original_ids[c['id']]=(c["sha256"],tuple(c["qids"]))
    check(original_ids=={r["case_id"]:(r["unit_sha256"],tuple(r["qids"].split(" | "))) for r in cases},"case/QID map differs from frozen edition")
    check(len(q)==len({(r["案号"],r["计分项 ID"]) for r in q})==sum(len(v[1]) for v in original_ids.values()),"base counted rows")
    base_prompts={}
    for group,items in shared.items():
        base_prompts[group]=[]
        for r in items:
            packet=read(repo,BASE,r['unit']);check(sha(packet)==r['unit_sha256'],r['unit'])
            for unit in json.loads(packet)['form']['questions']:
                base_prompts[group].append({"case":r["case_id"],"qid":unit["id"],"prompt":unit.get("prompt",unit.get("stem")),"path":r["unit"],"sha256":r["unit_sha256"]})
    f1=table(repo,F1,'field_editions/questions.csv');f2=table(repo,F2,'field_followups/questions.csv')
    f1_events=by(f1,'event_group');f2_events=by(f2,'event_group')
    f1_by=by(f1,'target')
    extras={t:rows for t,rows in f1_by.items() if len(rows)>1}
    for target,rs in extras.items():
        check(len({(r['event_group'],r['prompt']) for r in rs})==1,target)
    natives=[r for r in f2 if r['relation']=='原案方法']; newev=by(natives,'event_group')
    follow=[r for r in f2 if r['relation']=='旧实占卷同案重排']; old={r['event_group'] for r in follow}
    check(len(natives)==len(newev)==90,"new native count")
    check(not (set(base_by)&(set(f1_events)|set(f2_events))) and set(f1_events)&set(f2_events)==old,"published event ID overlap")
    paired=js(repo,F2,'field_followups/horary-prashna/manifest.json')['pairs']
    for pair in paired:
        prev=read(repo,F1,pair['source_path']); new=read(repo,F2,'field_followups/horary-prashna/'+pair['path'])
        check(sha(prev)==pair['source_sha256'] and sha(new)==pair['sha256'] and json.loads(prev)['form']==json.loads(new)['form'],pair['event_id'])
        earlier=f1_events[pair['event_cluster']]
        check(len(earlier)==1 and earlier[0]['case_sha256']==sha(prev),pair['event_id'])
    check({p['event_cluster'] for p in paired}==old and len(old)==4,"old fact binding")
    for rk,rows in f2_events.items():
        check(len({(r["case"],r["question_id"],r["prompt"]) for r in rows})==1,rk)
    # Independent material overlap checks across common source families.
    a1=js(repo,F1,"field_editions/tianji/source_registry.json")['items']
    a2=js(repo,F2,"field_followups/tianji/researcher/researcher_source_registry.json")
    old_hashes={v[k] for v in js(repo,DEP,"raw_data/observations/source_checks.json").values() for k in ['source_chart_sha256','inspected_chart_copy_sha256'] if k in v}
    f1sha={p['source_chart_sha256'] for p in a1};f2sha={p['chart_native_sha256'] for p in a2}
    f1slots={x['source_id'] for x in a1};f2slots={x['original_source_id'] for x in a2}
    check(not f1slots&f2slots and not old_hashes&(f1sha|f2sha) and not f1sha&f2sha,"Tianji sources share an original image or indexed slot")
    sib1=js(repo,F1,'field_editions/italian-sibilla/source_catalog.json'); reg1=js(repo,F1,'field_editions/italian-paired/sources.json')['cases']
    it1={italian_topic(x['organizer_source_url']) for x in sib1}|{italian_topic(x['source']) for x in reg1}
    it2={italian_topic(x['source']) for x in js(repo,F2,'field_followups/regional-cards/sources.json')['cases']}
    scope=js(repo,F2,'community_cases/raw/overlap.json')
    jp=js(repo,F2,'field_followups/japan/records/nonoverlap.json')
    revisions=Counter(r['relation'] for r in f2)
    base_count=len(q); supplement_new=len(f1_by)+len(newev);group_slots=sum(len(g) for g in base_prompts.values())
    return {"commits":RELEASES,"base":{"packets":len(cases),"sampling_event_groups":len(base_by),"scoring_slots":base_count,"shared_event_groups":base_prompts,"other_slots":base_count-group_slots,"shared_cluster_slots":group_slots,"shared_distinct_question_targets_conditional":[7,8],"distinct_question_targets_conditional":[base_count-1,base_count]},
            "field01":{"sampling_event_groups":len(f1_events),"native_or_alternate_packets":len({(r['edition_dir'],r['case_file']) for r in f1}),"presentation_rows":len(f1),"registered_fact_targets":len(f1_by),"repeated_target_views":{t:[{'case':r['case_id'],'method':r['method'],'edition':r['edition_dir']} for r in rs] for t,rs in extras.items()}},
            "field02":{"presentation_rows":len(f2),"relations":dict(revisions),"native_new_events_and_question_targets":len(newev),"known_old_event_ids":sorted(old),"native_events_by_source":dict(Counter(r['source'] for r in natives))},
            "cross_release_checks":{"native_ids_in_common_between_base_and_supplements":sorted(set(original_ids)&({r['case_id'] for r in f1}|{r['case'] for r in f2})),"italian_source_topics_field01":sorted(it1),"italian_source_topics_field02":sorted(it2),"shared_italian_topic_ids":sorted(it1&it2),"tianji_field01_original_slots":sorted(f1slots),"tianji_field02_original_slots":sorted(f2slots),"shared_tianji_slots_field01_field02":sorted(f1slots&f2slots),"matched_tianji_image_hashes_all_three":[],"earlier_source_or_inspection_image_hashes_checked":len(old_hashes),"community_original_topic_check":scope,"japan_prior_match_check":jp["v18_and_field01_prior_same_event_found"]},
            "totals":{"registered_sampling_groups":len(set(base_by)|set(f1_events)|set(f2_events)),"registered_scoring_positions_without_method_reissues":base_count+supplement_new,"question_target_range_if_only_known_ambiguity":[base_count-1+supplement_new,base_count+supplement_new],"unique_atomic_real_world_facts":None,"globally_certified_independent_events":None}}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('repo',type=Path);parser.add_argument('--write',action='store_true');args=parser.parse_args()
    out=(json.dumps(audit(args.repo),ensure_ascii=False,indent=2)+'\n').encode()
    if args.write:(HERE/'counts.json').write_bytes(out)
    else:check((HERE/'counts.json').read_bytes()==out,"counts.json mismatch")
    print(json.loads(out)['totals'])
