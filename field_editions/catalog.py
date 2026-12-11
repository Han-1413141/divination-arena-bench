"""Index distinct events, original questions and method-specific forms of the field editions."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent
REGISTRIES=[
 ('意大利西比拉牌','italian-sibilla','事先公开原牌','italian-sibilla/source_catalog.json'),
 ('意大利同案与地方牌','italian-paired','分层见原清单','italian-paired/sources.json'),
 ('日本射覆与煮茶擂台','japan-zhucha/editions/yizhan','参加者原卦','japan-zhucha/records/events.json'),
 ('日本射覆与煮茶擂台','japan-zhucha/editions/runes','同物卢恩','japan-zhucha/records/events.json'),
 ('日本射覆与煮茶擂台','japan-zhucha/editions/liuyao','普通答者擂台','japan-zhucha/records/events.json'),
 ('西洋卜问寻物','horary/prospective','揭晓前公开问盘','horary/source_index.json'),
 ('西洋卜问寻物','horary/retrospective','已知结局后向读者出题','horary/source_index.json'),
 ('西洋卜问寻物','horary/archive','执业者事后回顾','horary/source_index.json'),
 ('俄语塔罗射覆','russian/physical','现场实物，文字版','russian/sources/rounds.json'),
 ('俄语塔罗射覆','russian/photo-archive','缺原图诊断','russian/sources/rounds.json'),
 ('天机六爻联赛','tianji','按原期核查获奖情况','tianji/source_registry.json')]
def read(path):return json.loads(path.read_bytes())
def hexdigest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def build():
    records=[]
    jp={row['public_case_file']:row for row in read(HERE/'japan-zhucha/records/observations.json')}
    rank={r['case_id']:r for r in read(HERE/'tianji/source_registry.json')['items']}
    def register(group,reg,stratum,source,cid,method,event,path,qids,expected_sha):
        assert (HERE/source).is_file() and path.resolve().is_relative_to(HERE) and hexdigest(path)==expected_sha
        case=read(path)
        form=case.get('form',case)
        questions={r['id']:r for r in form['questions']}
        for index,qid in enumerate(qids):
            assert qid in questions,(cid,qid)
            q=questions[qid]
            stem=q.get('prompt') or q.get('question') or q.get('stem')
            assert isinstance(stem,str) and stem
            records.append({'collection':group,'stratum':stratum,'edition_dir':reg,'event_group':event,'target':f'{event}/Q{index+1}',
                            'case_id':cid,'method':method,'question_id':qid,'prompt':stem,'options':' | '.join(q.get('options',[])),
                            'case_file':path.relative_to(HERE).as_posix(),'case_sha256':expected_sha,'researcher_source':source})
    for group,reg,stratum,source in REGISTRIES:
        base=HERE/reg
        manifest=read(base/'manifest.json')
        for row in manifest['cases']:
            cid=row['id']; event=row.get('event_group',cid)
            condition=row.get('stratum',row.get('subset',stratum))
            if reg.startswith('japan-zhucha/'):
                view=jp[(base/row['path']).relative_to(HERE/'japan-zhucha').as_posix()];event=view['event_id'];condition=view['stratum']
            if reg=='tianji':event=rank[cid]['event_key']; condition=rank[cid]['rank_evidence_class']
            unit,checksum=base/row['path'],row['sha256']
            if reg.startswith('russian/'):
                view=read(HERE/'russian/manifest.json')['editions'][reg.split('/')[1]]['cases'][cid]
                unit,checksum=HERE/'russian'/view['paper'],view['file_sha256']
            register(group,reg,condition,source,cid,row['method'],event,unit,row['qids'],checksum)
    alt=read(HERE/'russian/paired-round-reader/manifest.json')
    cid=alt['case']
    register('俄语塔罗射覆','russian/paired-round-reader','同题获杯者另盘，选择使用赛后信息','russian/sources/rounds.json',cid,'tarot',cid,
             HERE/'russian/paired-round-reader'/f'{cid}.json',alt['printed_qids'],read(HERE/'russian/manifest.json')['editions']['cup-reader']['cases'][cid]['file_sha256'])
    assert len({(r['case_file'],r['question_id']) for r in records})==len(records)
    def totals(rows):
        return {'events':len({x['event_group'] for x in rows}),'distinct_fact_questions':len({x['target'] for x in rows}),
                'case_forms':len({x['case_file'] for x in rows}),'method_question_presentations':len(rows)}
    groups={s:totals([r for r in records if r['collection']==s]) for s in dict.fromkeys(r['collection'] for r in records)}
    return records,{'release':'field-v0.1.0','base_release':'v1.8.0','total':totals(records),'by_collection':groups,
                    'by_method_presentations':dict(sorted(Counter(r['method'] for r in records).items())),'subjects_sent':0}
def serialize():
    rows,counts=build();output=io.StringIO(newline='')
    writer=csv.DictWriter(output,fieldnames=list(rows[0]),lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    return {'questions.csv':output.getvalue().encode('utf-8-sig'),'counts.json':(json.dumps(counts,indent=2,ensure_ascii=False)+'\n').encode()}
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('--write',action='store_true')
    args=cli.parse_args()
    for name,value in serialize().items():
        path=HERE/name
        if args.write:path.write_bytes(value)
        elif path.read_bytes()!=value:raise ValueError(f'Frozen field index mismatch: {name}')
    print((HERE/'counts.json').read_text('utf8'))
