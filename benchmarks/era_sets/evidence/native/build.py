"""按原始问事证据给原生事件分卷。仅读取匿名题面与研究用公开来源。"""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--source-repo", "--root", type=Path, default=HERE.parents[2], help="Public repository root")
parser.add_argument("--write", action="store_true", help="Refresh the four frozen outputs explicitly")
args = parser.parse_args()
PUBLIC = args.source_repo.resolve()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def lines(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8-sig").splitlines()]
def table(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def emit(path, text):
    # The first edition used CRLF. Preserve its frozen digest on every host.
    data = text.replace("\n", "\r\n").encode("utf-8")
    if args.write:
        path.write_bytes(data)
    elif path.read_bytes() != data:
        raise ValueError(f"Frozen export differs: {path.name}")


def write_json(path, rows):
    emit(path, json.dumps(rows, ensure_ascii=False, indent=2) + "\n")


def write_lines(path, rows):
    emit(path, "".join(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in rows))


def by_key(rows,key):
    return {x[key]:x for x in rows}
def match_year(s):
    m=re.search(r"(?<!\d)((?:19|20)\d\d)(?!\d)",str(s))
    return int(m.group(1)) if m else None
def dated(text):
    return {"era_class":"modern","era_evidence_level":"cast_date","original_cast_year":match_year(text),
            "era_evidence":"原盘或原作者给出的问事民用时刻含公历年。","witness_time":None}
def witnessed(text, stamp=None):
    return {"era_class":"modern","era_evidence_level":"contemporary_participant","original_cast_year":None,
            "era_evidence":text,"witness_time":stamp}
def unclear(text):
    return {"era_class":"undated","era_evidence_level":"era_unresolved","original_cast_year":None,
            "era_evidence":text,"witness_time":None}
def context_evidence(text):
    return {"era_class":"modern","era_evidence_level":"modern_event_context","original_cast_year":None,
            "era_evidence":text,"witness_time":None}

catalog=by_key(table(PUBLIC/'raw_data/catalog/cases.csv'),'case_id')
index=lines(PUBLIC/'raw_data/field_sources/cases.jsonl')
ed_data=table(PUBLIC/'field_editions/questions.csv')
ed_files={x['case_id']:x['case_file'] for x in ed_data}
pilot=lines(PUBLIC/'raw_data/field_sources/legacy_pilot/observations.jsonl')
community=by_key(read(PUBLIC/'community_cases/raw/researcher_sources.json'),'case')
sibilla=by_key(read(PUBLIC/'field_editions/italian-sibilla/source_catalog.json'),'case_id')
paired=by_key(read(PUBLIC/'field_editions/italian-paired/sources.json')['cases'],'case_id')
regional=by_key(read(PUBLIC/'field_followups/regional-cards/sources.json')['cases'],'case_id')
japan=by_key(read(PUBLIC/'field_editions/japan-zhucha/records/events.json'),'event_id')
african_open_dates={'EV-C87D6A52B4':'2014-03-04','EV-D065984EFF':'2014-02-24','EV-D855F90C22':'2014-10-01','EV-8E75C322BC':'2017-02-04','EV-1257E60F3D':'2016-07-31','EV-9E32D07358':'2014-03-26'}
japan2=by_key(read(PUBLIC/'field_followups/japan/records/events.json'),'case_id')
horary3=read(PUBLIC/'field_round3/horary/sources.json')
f3_obs=lines(PUBLIC/'field_round3/catalog/observations.jsonl')
f3_src=by_key(lines(PUBLIC/'field_round3/catalog/sources.jsonl'),'view_id')
board_evidence=read(HERE/'original_chart_evidence.json')
question_evidence=read(HERE/'original_question_evidence.json')
manually_confirmed=read(HERE/'source_notes.json')
def tianji(cid,plate):
    img=board_evidence.get(cid,{})
    native=question_evidence.get(cid,{})
    note=manually_confirmed.get(cid,{})
    if match_year(plate):
        e=dated(plate)
    elif img.get('source_cast_year'):
        e=dated(img['source_cast_year']);e['era_evidence']='已核对原盘公历栏与原盘摘要；只列原占年。'
    elif (terms:=note.get('era_specific_original_terms') or native.get('era_specific_original_terms')):
        e=context_evidence('当期原赛同题号的原问或配图明确涉及“'+'、'.join(terms)+'”；未用改写题面或比赛日期补原占年。')
    else:
        e=unclear('赛方在现代发布案例并反馈。公开原盘没有可锁定的公历年，原赛同题也没有足以定年的事件细节。')
    if cid=='TC0BE753FA4D19':
        assert e['era_class']=='undated'
        e['era_evidence']='第三问原图遮住公历及分钟，仅见四柱。原赛问钱包及项链的去向，2020年是赛期，不能确定本例起卦年代。'
    return e
def case_evidence(x):
    name=x['publisher']; cid=x['case_id']; ed=x['release']; o=x['observations']; activity='native_cast'
    note='同案所用传统排法、释义等若有，仅作为规则或查阅资料。'
    if ed=='v1.8.0':
        origin=o['reported']
        if '天机六爻' in name:
            case=read(PUBLIC/catalog[cid]['unit'])
            e=tianji(cid,origin.get('additional_source_fields',{}).get('civil_datetime_as_printed'))
        elif '龙隐' in name:e=dated(origin['reference_chart_header']['clock'])
        elif '六壬神课' in name:e=dated(origin['公历当地时刻'])
        elif 'Astroland' in name or 'AstroPro' in name:e=dated(origin['local_civil_time'])
        elif '日本周易' in name:
            e=witnessed("主持人当次摆放实物、发题，答手在本期回帖报告所用卦。",origin.get('reply_date_jst'));activity='physical_target_cast'
        elif 'Africaine' in name:
            e=witnessed("问事人或在场家属向论坛读者给出所问事项及四母，原帖有当事人后续通报。", african_open_dates[cid])
            note="Tannery 1920 与 az-Zanati 1952 版本用于同盘其他排法；这些书没有提供本组的原案。"
        elif 'СПАСАТЕЛИ' in name:
            e=witnessed("赛事或论坛练习留有当轮题主发问与揭晓。参赛者为该目标公开提交牌或符文；共用牌组由赛方为当轮提供。照片、纪念品等目标的物龄与下牌年代分列。")
            activity='forum_exercise_cast'
        elif 'Aeclectic' in name:
            e=witnessed("当事人在家藏起现代消费品并发题，答手以自己的牌回答该场游戏。");activity='physical_target_cast'
        elif 'FOROTAROT' in name or 'Gazeta' in name:
            e=witnessed("发题人向同站读者给出当天生活事务或本人掌握的情况及当次练习牌组，随后亲自通报；实体抽牌的具体时间未见统一登记。");activity='forum_exercise_cast'
        else:raise ValueError(name)
    elif name=='天机六爻联赛':
        if ed=='field-v0.1.0': context=read(PUBLIC/'field_editions'/ed_files[cid])['form']['context']
        else:context=''
        e=tianji(cid,o['recorded'].get('local_datetime_as_printed'))
    elif name in ('Astro-Ciel','AstroPro','Revista Stellium'):
        stamp=o.get('used_civil_datetime') or o.get('observed_time_note')
        if '发布日期' in str(stamp):e=witnessed("题主为当时的问题上传原轮盘，原图记录黄经。可定位当年的论坛问事；文中该日明确是发帖日，不能当作起盘日。",stamp.split(' ')[0].split('。')[-1])
        else:e=dated(stamp)
        if name=='Revista Stellium':activity='modern_published_case';note='现代期刊刊出作者回述的现代卜问，出版形式不改变原案年代。'
    elif name=='煮茶论命六爻擂台':
        e=unclear("原赛于2001年复断旧事。第一盘仅署乙亥年，赛后为该盘说明旧断及应验；第二盘才有明确第一人称回述，不能据此给第一盘补上1995年。")
        e['witness_time']='2001-11-08 15:04:54';activity='retrospective_exercise'
    elif name=='日本封内实物射覆':
        reg=japan[x['event_group']];e=witnessed("主持人贴出本轮封物照片，参与者围绕相同物件给卦或符文。当期原问时间可定位该次问占。",reg['question']['utc']);activity='physical_target_cast'
    elif name=='Spasateli':
        e=witnessed("主持人针对现场物件或旧照片开题。答手在揭晓前列出自己为此场所抽的牌，照片中事件可能更早。");activity='forum_exercise_cast'
    elif name.startswith('CuoriFiori'):
        y=sibilla[cid]['year_of_question'];e=witnessed("问事原帖列参加者自排的牌；后续由原题主或问事人反馈。年份出自原问。",str(y))
    elif name=='Cuori & Fiori':
        stamp=paired[cid]['chart_time_site_display'] if ed=='field-v0.1.0' else regional[cid]['chart']['site_time']
        e=witnessed("发题人或当轮答手在具体问事帖列出该次牌序，来历可定位到相应发盘帖。",stamp)
    elif cid in community:
        z=community[cid];e=witnessed("原题主发出本人的问事及卦，随后由本人或紧密相关当事人反馈。时间为原问帖的可见记录，不能替代起卦钟点。",z['original_post'])
    elif name=='5ch 易占论坛':
        e=witnessed("出题者发起对其掌握事实的竞猜，答手在当期揭晓前列出自己所用卦。",japan2[cid]['date_answer_jst']);activity='forum_exercise_cast'
    else:raise ValueError((cid,name))
    return e,activity,note
index_by_event=defaultdict(list)
for x in index:
    ed,cid,eid=x['release'],x['case_id'],x['event_group']
    e,activity,note=case_evidence(x)
    if ed=='v1.8.0':
        sg=x['variant'];obs_ref=catalog[cid]['unit']
    else:
        sg=x['variant'].split('/')[0]+'|'+x['publisher'];obs_ref=x['observation_file']
    index_by_event[ed,eid].append(dict(case_id=cid,source_group_id=ed+'/'+sg,publisher=x['publisher'],method=x['method'],
         era=e,activity=activity,reference=note,source_record=x['source_record'],observation_file=obs_ref,source_urls=x['publisher_urls']))
for x in f3_obs:
    ed='field-v0.3.0';eid=x['event_id'];s=f3_src[x['view_id']];ev=s['upstream_evidence'];family=eid.split('/')[0]
    packet=read(PUBLIC/'field_round3'/x['chart_packet']['path'])
    cid=packet.get('case_id') or s['source_id']
    if family=='european-cards':
        name='Ezoforum.pl' if x['method']=='kipper' else 'СПАСАТЕЛИ（俄语论坛）'
        e=witnessed("回帖人应实际提问给出该次牌序，原帖与开盘回复均可定位。",ev['cast_post']['time_on_site']);activity='forum_exercise_cast'
    elif family=='japan':
        name='5ch 易占论坛';e=witnessed("答手在本轮揭晓前发出自己的卦或词典占观察，答帖日期可证本次活动时代。",ev['cast_time_jst']);activity='forum_exercise_cast'
    elif family=='tianji':
        name='天机六爻联赛';e=tianji(cid,x['raw_observations']['civil_local_as_printed']);activity='native_cast'
    elif family=='horary':
        name='Astro-Ciel';cid=eid.split('/')[-1];e=dated(horary3[cid]['input']['当地问事时间']);activity='native_cast'
    else:raise ValueError(family)
    index_by_event[ed,eid].append(dict(case_id=cid,source_group_id=ed+'/'+family+'|'+name,publisher=name,method=x['method'],
        era=e,activity=activity,reference="方法文献和离线词典释义单列；人答所用牌、卦、词典词或问事时地由当期参与者提供。",
        source_record='field_round3/'+s['researcher_record']['path'],observation_file='field_round3/'+x['chart_packet']['path'],
        source_urls=[s['researcher_opening_url'],s['researcher_original_cast_url']]))
all_events=[]
for (ed,eid),rr in sorted(index_by_event.items()):
    states={r['era']['era_class'] for r in rr}
    assert len(states)==1,(ed,eid,states)
    one=rr[0]['era'].copy()
    assert all(r['era']['original_cast_year']==one['original_cast_year'] for r in rr)
    one.update(release=ed,event_group=eid,case_ids=sorted({r['case_id'] for r in rr}),source_group_ids=sorted({r['source_group_id'] for r in rr}),
              methods=sorted({r['method'] for r in rr}),activity_type=rr[0]['activity'],reference_text_role=rr[0]['reference'],
              physical_or_document_status="当期参与人用盘或赛方供盘。题中所测对象即使是旧照片，仍按此次排盘或抽牌分类。",
              original_cast_from_classical_source=False if one['era_class']=='modern' else None,
              source_records=sorted({r['source_record'] for r in rr}),observation_files=sorted({r['observation_file'] for r in rr}),
              public_source_urls=sorted({url for r in rr for url in r['source_urls'] if url}))
    if one['era_class']=='undated':one['physical_or_document_status']="赛方所给旧盘，原占的年代未能从本次公开证据确定。"
    all_events.append(one)
events_by_id={(x['release'],x['event_group']):x for x in all_events}
source_groups=[]
for g in sorted({g for e in all_events for g in e['source_group_ids']}):
    matches=[e for e in all_events if g in e['source_group_ids']]
    levels=Counter(e['era_evidence_level'] for e in matches)
    reasons=defaultdict(set)
    for e in matches:reasons[e['era_evidence_level']].add(e['era_evidence'])
    source_groups.append(dict(source_group_id=g,release=matches[0]['release'],event_groups=len(matches),
       by_era=dict(Counter(e['era_class'] for e in matches)),by_evidence_level=dict(levels),methods=sorted({m for e in matches for m in e['methods']}),
       evidence_examples_by_level={lev:sorted(ss)[0] for lev,ss in reasons.items()},source_records=sorted({s for e in matches for s in e['source_records']}),
       event_ids=[e['event_group'] for e in matches]))
legacy_details={
 "跨站赛事占例":("现代赛事实际赛程可定年代。原占涉及当届赛事；各站的赛前和事后占例分别保留并有公开赛果可核。","现代赛事和占例记录"),
 "元亨利贞个人问事":("发帖人就自己的近期事情给卦，后来在原帖或同事件追记结果。","当代社区原问及反馈"),
 "Online Clarity 英语论坛":("由英语论坛问事人就自身具体事务发卦，后续在论坛报告。","当代社区原问及反馈"),
 "台湾 DestinyNet 个人及公共问事":("留有实际结果以前的在线卦盘，事件来自本人生活或有日期的现代公共记录。","当代社区原问及反馈"),
 "Arsene Lee 梅花登记实验":("对应现代事件登记与逐项起卦数字，包含体育、市场和其他领域。公开提交及各项现实结果的时间可以核对；不据此给所有条目补上发盘时刻。","现代登记实验"),
 "道源命理实践者记录":("一位现代实践者发表本人问事和回访或回顾；该批源文发表于2012–2026。发表年不作为起占年。","实践者回述"),
}
diag={
 'K01':('rule_calculation','《增删卜易》八宫法，在给定卦上算世应；本题没有历史人物的原占。',False),
 'K02':('rule_calculation','《梅花易数》年月日时起例，输入干支与时辰做规则计算；没有一宗具有可判结果的历史实占。',None),
 'K03':('ancient_document_reading','《左传》襄公九年追叙穆姜入东宫时的旧筮。原文是传世叙述，本题判文本理解。',True),
 'K04':('ancient_artifact_reading','殷商妇好卜辞，安阳小屯YH127出土龟腹甲R041287。可核古代占卜原物，本题判刻辞与档案阅读。',False),
 'K05':('historical_fact','西周早期利簋铭文核对征商的时日；龟卜叙述另见《史记》。器铭没有记录所引占龟原盘。',None),
 'K06':('historical_fact','鲁桓公三年日食、《汉书》解释与现代天文目录交叉核查。测日食性质，没有原始断事盘。',False),
}
legacy=[]
for z in pilot:
    c=z['case'];s=z['source'];m=z['method']
    if c in diag:
        activity,basis,cls=diag[c]; era='reference'; evidence='source_text_or_artifact';raw=None
    else:
        basis,raw=legacy_details[s];activity='modern_event_task';cls=False;era='modern';evidence='contemporary_record_or_report'
    legacy.append(dict(case=c,release='legacy-v1.1.0',era_class=era,source_group_id='legacy-v1.1.0/'+s,method=m,source=s,
          original_section=z['group'],activity_type=activity,era_evidence_level=evidence,era_evidence=basis,physical_or_document_status=raw or basis,
          original_cast_from_classical_source=cls,reference_text_role='传统文献只提供规则或独立文献证据，须按该题实际任务解读。' if c in diag else '若调用传统文献，只用于规则或辅助解释。',
          exact_cast_date=None,chart_input_available=z['chart_input'] is not None,source_urls=z['public_source_locations']))
legacy_groups=[]
for s in sorted(set(l['source_group_id'] for l in legacy)):
    group=[l for l in legacy if l['source_group_id']==s]
    legacy_groups.append(dict(source_group_id=s,release='legacy-v1.1.0',event_groups=len(group),by_era=dict(Counter(l['era_class'] for l in group)),source=group[0]['source'],era_evidence=group[0]['era_evidence'],case_ids=[l['case'] for l in group]))
counts={edition:dict(Counter(x['era_class'] for x in all_events if x['release']==edition)) for edition in sorted({x['release'] for x in all_events})}
assert {v:sum(n.values()) for v,n in counts.items()}=={'v1.8.0':245,'field-v0.1.0':43,'field-v0.2.0':90,'field-v0.3.0':33}
assert len(all_events)==411 and len(legacy)==100 and Counter(l['era_class'] for l in legacy)=={'modern':94,'reference':6}
write_lines(HERE/'events.jsonl',all_events)
write_lines(HERE/'legacy_pilot.jsonl',legacy)
write_json(HERE/'source_groups.json',{'format_version':1,'unit':'release+event_group；旧百题另按case','current_groups':source_groups,'legacy_groups':legacy_groups})
write_json(HERE/'counts.json',{'native_events':411,'by_release':counts,'native_totals':dict(Counter(x['era_class'] for x in all_events)),
    'evidence_levels':dict(Counter(x['era_evidence_level'] for x in all_events)),
    'legacy_separate':{'cases':100,'modern':94,'reference':6},'coverage':'仅原生事件；不另计同事换盘、规则对拍、档案及早期百题。'})
print((HERE/'counts.json').read_text('utf8'))
