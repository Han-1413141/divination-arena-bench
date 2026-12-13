"""Prepare paired source records. Requires public editions and the locally audited four-volume witness."""
import argparse
import json
import hashlib
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from collections import Counter
from engine import yi_rules as yi
from engine.yilin_witness import make_lookup

HERE=Path(__file__).resolve().parent
METHODS=('xiaochengtu','yilin','meihua_single','meihua_time','xiaoliuren')

def load(p):
    return json.loads(p.read_bytes())
def hs(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True)
    data = (json.dumps(obj,ensure_ascii=False,indent=2)+'\n').replace('\n','\r\n').encode('utf8')
    path.write_bytes(data)
def get_recorded(raw_base,raw_changed,moving,built):
    values=built['input']
    b,a=values['base_hex'],values['changed_hex']
    bbits,abits=yi.hex_bits(b),yi.hex_bits(a)
    assert raw_base in (b,yi.hexagram(bbits)['full_name'])
    if raw_changed is not None: assert raw_changed in (a,yi.hexagram(abits)['full_name'])
    if moving is not None: assert yi.from_positions(b,moving)==(bbits,abits)
    assert raw_changed is not None or moving is not None
    calc=yi.rebuild(b,a)
    assert calc['moving_positions']==values['moving_lines']
    return dict(recorded={'base_hex':raw_base,'changed_hex':raw_changed,'moving_lines':moving},
                calculated={'base_hex':b,'changed_hex':a,'moving_lines':calc['moving_positions']},month_branch=None)
def edition_roster(folder):
    manifest=folder/'manifest.json'
    return load(manifest),hs(manifest)
def read_source(folder,c):
    path=folder/c['path'];assert hs(path)==c['sha256']
    return load(path)
def extract(root=None, *, repo=None):
    if (root is None)==(repo is None):
        raise ValueError('须指定一个公开仓库或一个原研究目录')
    if repo is not None:
        three=repo/'field_round3/japan'
        two=repo/'field_followups/japan'
        tg=repo/'field_round3/tianji'
    else:
        pub=root/'sources/github_publication'
        pkg=root/'github_release/divination-arena-bench-source-data'
        three=pub/'jp_tournament_field03'
        two=pkg/'field_followups/japan'
        tg=pub/'chinese_contests_field03/release'
    src={}
    js={(r['cluster'],r['question_id']):r for r in load(three/'raw_chart_facts.json')}
    actors={r['cluster']:r for r in load(three/'source_rounds.json')}
    jo={r['case_id']:r for r in load(two/'records/observations.json') if r['selected_for_model']}
    e2={r['case_id']:r for r in load(two/'records/events.json')}
    tobs={r['case_id']:r for r in load(tg/'researcher/initial_observations.json')}
    tr={r['case_id']:r for r in load(tg/'researcher/source_registry.json')}
    forms={'jp03_daily':three/'daily','jp03_random':three/'random_draw','jp02':two,'tianji03':tg}
    for group,folder in forms.items():
        m,msha=edition_roster(folder/'edition');frozen={x['id']:{} for x in m['cases']}
        variations={'source':folder/'edition'}
        if group in ('jp03_daily','jp03_random'):
            variations.update({'A':folder/'paper_A','B':folder/'paper_B'})
        for var,ed in variations.items():
            vm,vh=edition_roster(ed)
            for c in vm['cases']:
                doc=read_source(ed,c); frozen[c['id']][var]=dict(native_manifest_sha256=vh,native_unit_sha256=c['sha256'],source_relative_path=c['path'],
                          questions=doc['form']['questions'],original_form_sha256=digest(doc['form']))
        for c in m['cases']:
            cid=c['id'];d=read_source(folder/'edition',c);f=d['form'];qid=c['qids'][0];inputs={};companions=[];day=None;dates=None
            meta={};other=None
            if group.startswith('jp03'):
                actor=actors[cid];host=actor['hosting_identity']
                if '未确认' in host: host=None
                elif host.startswith('とういん'):host='とういん'
                elif host.startswith('未署名A'):host='未署名A'
                meta=dict(event_key=cid,series=actor['thread_id'],host_group=('jp03-'+digest(host)[:12]) if host else None,opening=actor['opening'],pre_reveal_casts={})
                for q in c['qids']:
                    r=js[cid,q];orig=d['chart']['by_question'][q]
                    assert [r[k] for k in ('base','source_changed','source_moving_lines')]==[orig[k] for k in ('source_base','source_changed','source_moving_positions')]
                    inputs[q]=get_recorded(r['base'],r['source_changed'],r['source_moving_lines'],orig['calculated_chart'])
                    assert inputs[q]['calculated']['moving_lines']==orig['calculated_chart']['input']['moving_lines']
                    meta['pre_reveal_casts'][q]=dict(url=r['pre_answer_cast'],post_sha256=r['source_post_sha256'],posted_jst=r['cast_time_jst'])
                context=f['context'];instructions=f.get('instructions')
            elif group=='jp02':
                r=jo[cid];act=e2[cid];orig=d['chart']['casting'];v=r['board_as_reported']
                assert v['base']==orig['original_base'] and v['changed']==orig['source_changed'] and v['moving_positions']==orig['source_positions']
                inputs[qid]=get_recorded(v['base'],v['changed'],v['moving_positions'],orig['calculated_chart'])
                meta=dict(event_key=cid,series=act['question_post'].split('/')[-2],original_series=act['series_dependency'],host_group='jp02-'+act['host_block'],opening=act['question_post'],pre_reveal_casts={qid:dict(url=r['reply_post'],posted_jst=r['date_jst'])})
                other=d['chart'].get('other_original_notation')
                for side in d['chart'].get('same_round_companions',{}).get('companion_questions',[]):
                    cb=side['calculated_chart']; val=cb['input']; lookup={'二':2,'五':5}
                    name,line=recover_short(side['source_cast'],lookup)
                    companions.append(dict(context=side['context'],options=side['options'],cast=get_recorded(name,None,[line],cb),source_notation=side['source_cast']))
                context=f['context'];instructions=f.get('instructions')
            else:
                obs=tobs[cid]['recorded'];cal=d['chart']['input']; rec=tr[cid]
                assert obs['four_pillars']==[cal[k] for k in ('year','month_ganzhi','day_ganzhi','hour')]
                vals={'input':{'base_hex':cal['base_hex'],'changed_hex':cal['changed_hex'],'moving_lines':d['chart']['moving_positions']}}
                inputs[qid]=get_recorded(obs['base_hex'],obs['changed_hex'],obs['moving_positions'],vals)
                inputs[qid]['month_branch']=cal['month_branch']
                inputs[qid]['recorded_calendar']={k:obs[k] for k in ('four_pillars','civil_local_as_printed','lunar_date_as_printed')}
                meta=dict(event_key=rec['event_id'],series='天机2020六爻联赛',host_group='天机课题研究室',opening=rec['organizer_post'],
                          pre_reveal_casts={qid:dict(url=rec['native_chart_url'],original_image_sha256=rec['native_chart_sha256'])})
                # Remove the native six-line forecast machinery while retaining all problem facts and the neutral day lookup.
                context=f['context'].split('\n【六爻排盘】',1)[0]
                assert context and len(context)<100 and '\n【六爻排盘】' in f['context']
                instructions=f.get('instructions')
                if obs['lunar_date_as_printed']:
                    assert (obs['lunar_date_as_printed'],obs['civil_local_as_printed'])==('六月二十','2020-08-09T09:06')
                    day=dict(year_branch=obs['four_pillars'][0][1],lunar_month=6,lunar_day=20,hour_branch=obs['four_pillars'][3][1],leap=False)
                    dates=d['lookup']['day_cycle']['']
            src[cid]=dict(case_id=cid,original_method=d['method'],group=group,meta=meta,context=context,instructions=instructions,
                          native_forms=frozen[cid],inputs=inputs,time_inputs=day,calendar_lookup=dates,companion_inputs=companions,other_source_notation=other)
    return src

def recover_short(text,labels):
    assert text[-1]=='爻' and text[-2] in labels
    return text[:-2],labels[text[-2]]

def build(root=None, *, repo=None, output=HERE):
    from exam import available, build_chart
    records=extract(root,repo=repo)
    public_root=repo if repo is not None else root/'github_release/divination-arena-bench-source-data'
    public_rules=public_root/'community_cases/engine/yi_rules.py'
    if hs(public_rules)!=hs(HERE/'engine/yi_rules.py'):
        raise ValueError('公开八卦排盘规则与冻结模块不符')
    resolver=(make_lookup(public_volumes=repo/'raw_data/field_sources/reference_texts/yilin')
              if repo is not None else make_lookup(root))
    dictionary={};index={};source=[];counts=Counter();groups={}
    for cid,row in records.items():
        casts=[*row['inputs'].values(),*(s['cast'] for s in row['companion_inputs'])]
        for c in casts:
            val=c['calculated'];entry=resolver(val['base_hex'],val['changed_hex'])
            assert entry['header_status']!='unresolved_heading_conflict' and all(entry['external_glyphs'].values())
            dictionary[entry['pair_key']]=entry
        src=row.pop('meta')
        src.update(case_id=cid,group=row['group'],variants={v:{k:t[k] for k in ('native_manifest_sha256','native_unit_sha256','source_relative_path','original_form_sha256')} for v,t in row['native_forms'].items()})
        source.append(src)
        views=available(row)
        row['views']={method:{qid:build_chart(c,method,row['time_inputs'],dictionary) for qid,c in row['inputs'].items()} for method in views}
        # Supplementary casts are deliberately unscored. They remain attached to their source round.
        row['companion_views']={method:[build_chart(s['cast'],method,None,dictionary) for s in row['companion_inputs']] for method in views if method in ('xiaochengtu','yilin','meihua_single')}
        path=output/'units'/f'{cid}.json';write(path,row)
        qids=list(row['inputs']);index[cid]=dict(event_key=src['event_key'],group=row['group'],method_views=views,qids=qids,unit_sha256=hs(path),variants=list(row['native_forms']))
        g=groups.setdefault(row['group'],{'events':0,'source_questions':0,'methods':{}});g['events']+=1;g['source_questions']+=len(qids)
        for method in views:
            v=g['methods'].setdefault(method,dict(events=0,questions=0));v['events']+=1;v['questions']+=len(qids)
    write(output/'references/yilin_selected.json',dictionary)
    write(output/'researcher/source_index.json',source)
    observed=[dict(case_id=row['case_id'],group=row['group'],questions={qid:dict(recorded=raw['recorded'],derived=raw['calculated'],calendar=raw.get('recorded_calendar')) for qid,raw in row['inputs'].items()},
                   time_inputs=row['time_inputs'],unscored_companions=[dict(recorded=c['source_notation'],derived=c['cast']['calculated']) for c in row['companion_inputs']],
                   unknown=('起盘日期、时刻及月建均未在赛前卦盘里独立给出；发帖日期未代入。' if row['group'].startswith('jp') else '以原图可见字段为准。缺公历、农历日期者未另拟时间盘。')) for row in records.values()]
    write(output/'researcher/observations.json',observed)
    previous_pairs=set(load(public_root/'community_cases/raw/yilin_passages.json')['pairs'])
    scored_pair_keys={v['pair_key'] for r in records.values() for v in r['views']['yilin'].values()}
    write(output/'manifest.json',dict(edition='field03-chart-pairs-1.0.0',cases=index,selected_yilin_sha256=hs(output/'references/yilin_selected.json'),rule_sha256=hs(HERE/'engine/yi_rules.py')))
    method_counts={m:dict(events=sum(m in row['method_views'] for row in index.values()),questions=sum(len(r['qids']) for r in index.values() if m in r['method_views'])) for m in METHODS}
    write(output/'counts.json',dict(source_events=len(index),source_questions=sum(len(e['qids']) for e in index.values()),new_independent_events=0,new_independent_questions=0,
          native_champion_transfers=0,model_submissions=0,group_counts=groups,methods=method_counts,selected_yilin_entries=len(dictionary),
          previous_community_lookup_entries=len(previous_pairs),selected_entries_beyond_previous_lookup=len(set(dictionary)-previous_pairs),scored_entries_beyond_previous_lookup=len(scored_pair_keys-previous_pairs),distinct_scored_yilin_pairs=len(scored_pair_keys),unscored_companion_casts=sum(len(r['companion_inputs']) for r in records.values())))


    # Also generate every frozen paper hash and the answer-format validation report from the new units.
    from verify import verify
    forms, report = verify(data_root=output)
    write(output/'paper_hashes.json',forms)
    write(output/'validation.json',report)

def generated_paths(folder):
    return sorted([p.relative_to(folder) for p in (folder/'units').glob('*.json')] + [Path(p) for p in (
        'manifest.json','counts.json','references/yilin_selected.json','researcher/source_index.json',
        'researcher/observations.json','paper_hashes.json','validation.json')])

def check_generated(result, frozen):
    new=generated_paths(result); old=generated_paths(frozen)
    if new!=old: raise ValueError('重建后的文件数量或名称与冻结卷不一致')
    checks={}
    for rel in new:
        a=(result/rel).read_bytes(); b=(frozen/rel).read_bytes()
        if a!=b:raise ValueError('字节不一致: '+rel.as_posix())
        checks[rel.as_posix()]=hashlib.sha256(a).hexdigest()
    return {'generated_files':len(checks),'identical_bytes':True,'manifest_sha256':checks['manifest.json'],
            'generated_sha256':checks}

def main():
    cli=argparse.ArgumentParser(description='从公开题源及四卷固定古籍离线再生成。')
    cli.add_argument('study_root',type=Path,nargs='?',help='旧版研究目录，仅作兼容')
    cli.add_argument('--repo',type=Path,help='包含 field_round3 和 raw_data 的公开仓库根目录')
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--check',action='store_true',help='在空临时目录重建，逐字节对照冻结卷')
    mode.add_argument('--output',type=Path,help='把全部重建数据写到空目录，保留冻结卷')
    a=cli.parse_args()
    if bool(a.study_root)==bool(a.repo):cli.error('请选择 --repo 或旧版研究目录，限选其一')
    repo=a.repo.resolve() if a.repo else None
    study=a.study_root.resolve() if a.study_root else None
    if a.output:
        dest=a.output.resolve()
        if dest.exists() and (not dest.is_dir() or any(dest.iterdir())):
            cli.error('--output 只接受不存在的目录或空目录')
        dest.mkdir(parents=True,exist_ok=True)
        build(study,repo=repo,output=dest)
        print(json.dumps({'generated_files':len(generated_paths(dest)),'manifest_sha256':hs(dest/'manifest.json')},ensure_ascii=False))
    else:
        with TemporaryDirectory(prefix='field03-rebuild-') as temp:
            fresh=Path(temp)
            build(study,repo=repo,output=fresh)
            report=check_generated(fresh,HERE)
        print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':
    main()
