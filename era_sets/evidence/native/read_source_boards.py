"""只核对公开盘的图像指纹，再从原图读取年份或具体制度名。只输出脱敏纯事实。"""
from pathlib import Path
from collections import Counter
import json, hashlib, re
import numpy as np
from PIL import Image
from rapidocr_onnxruntime import RapidOCR

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
P=ROOT/'github_release/divination-arena-bench-source-data'
def read(p):return json.loads(p.read_bytes())
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def year(v):
    m=re.search(r'(?<!\d)((19|20)\d\d)(?!\d)',str(v))
    return int(m.group(1)) if m else None
rows=[json.loads(l) for l in (P/'raw_data/field_sources/cases.jsonl').read_text('utf8').splitlines()]
fingerprints=read(P/'raw_data/observations/source_checks.json')
targets={}
for x in rows:
    if x['publisher']=='天机六爻论卦联赛':
        targets[x['case_id']]=fingerprints[x['case_id']].get('source_chart_sha256') or fingerprints[x['case_id']].get('inspected_chart_copy_sha256')
for x in read(P/'field_round3/tianji/researcher/source_registry.json'):
    targets[x['case_id']]=x['original_chart_sha256'] if 'original_chart_sha256'in x else x['chart_native_sha256'] if 'chart_native_sha256'in x else x.get('native_chart_sha256')
td={x['source_case']:x for x in read(ROOT/'sources/github_publication/time_transfers/sources.json') if x['source_method']=='liuyao'}
existing={}
for x in rows:
    if x['publisher']!='天机六爻论卦联赛':continue
    c=x['case_id'];stamp=x['observations']['reported'].get('additional_source_fields',{}).get('civil_datetime_as_printed')
    if stamp:existing[c]=year(stamp)
for c,q in td.items():
    if c in targets and q.get('time_role_code')=='source_cast_time' and q.get('clock_local') and q['citations'].get('source_chart_sha256')==targets[c]:
        existing[c]=year(q['clock_local'])
for c,review in read(ROOT/'sources/github_publication/ranked_round_v15_paired/.study/source_readback.json').items():
    if review.get('civil_datetime_as_printed') and targets.get(c)==review['source_chart_image_sha256']:
        existing[c]=year(review['civil_datetime_as_printed'])
def choose_image_roots():
    for root,words in [(ROOT/'judge/competitions',('liuyao','tianji')),(ROOT/'judge/github_publication',('liuyao','tianji','ranked','transfer','new_independent','chinese_contests_field03','calendar_inspection','expansion_pack')),
                       (ROOT/'sources/github_publication',('liuyao','tianji','ranked','transfer'))]:
        for sub in root.iterdir():
            if sub.is_dir() and any(t in sub.name for t in words):yield sub
by_hash={}
for root in choose_image_roots():
    for img in root.rglob('*'):
        if img.suffix.lower() not in ('.png','.jpg','.jpeg','.webp','.gif','.img'):continue
        dig=sha(img)
        if dig in targets.values() and dig not in by_hash:by_hash[dig]=img
print('targets,matching_originals,previously_actual_dates',len(targets),len(by_hash),len(existing),flush=True)
reader=RapidOCR(intra_op_num_threads=1,inter_op_num_threads=1)
# Only record institutional/technological facts. Do not use phone-app watermarks, the upload time,
# or story wording rewritten by this project as proof of the earlier casting epoch.
markers=re.compile(r'U盘|显示屏|发布.{0,4}(软件|版本)|软件.{0,4}(升级|上线)|身份证|银行卡|车牌|摇号|提车|驾驶证|驾照|驾校|科目[一二三四1234]|购车|买车|研究生|高考|公务员|事业单位|教师资格|教师编制|考编|教师招聘|考研|政审|国企|公司|职称|工厂|电工|中标|投标|招标|面试|部门|岗位|单位.{0,6}(调动|调岗|借调|请假|选聘)|职务.{0,3}调整|金融|银行|发票|英语.{0,3}考|经济适用房|手机|二手房|电梯|收快递|微信|人民币|招聘|录用通知')
# Full date must be part of the chart, next to its label. We do not derive a year from a six-decade cycle.
date_pattern=re.compile(r'(?:公[历曆]|阳历|起卦时间|起卦日期|摇卦时间|排[卦盘]时间|占卦时间)\D{0,3}((?:19|20)\d{2})[./年-]\d{1,2}[./月-]\d{1,2}')
cached=HERE/'original_chart_evidence.json'
out=read(cached) if cached.exists() else {}
for c,dig in targets.items():
    if c in out and out[c]['sha256']==dig and (c not in existing or out[c].get('source_cast_year')==existing[c]):continue
    if c in existing:
        out[c]={'sha256':dig,'source_cast_year':existing[c],'evidence':'source_cast_time_bound_to_original_chart_sha256'}
        continue
    if dig not in by_hash:continue
    path=by_hash[dig]
    im=Image.open(path).convert('RGB'); width,height=im.size
    scale=min(1,1150/width)
    if scale<1:im=im.resize((int(width*scale),int(height*scale)))
    boxes,_=reader(np.array(im))
    boxes=boxes or []
    texts=[(b[1],float(b[2])) for b in boxes]
    joined=''.join(t for t,conf in texts if conf>=.88)
    ds=sorted({int(m[1]) for m in date_pattern.finditer(joined)})
    found=sorted({m[0] for t,conf in texts if conf>=.93 for m in markers.finditer(t) if len(t)>len(m[0]) and '微信' not in m[0]})
    # Generic software boilerplate is not accepted as an event.
    if '手机' in found:
        found.remove('手机')
    datum={'sha256':dig,'evidence':'original_board_inspected','original_board_checked':True}
    if len(ds)==1:
        datum.update(source_cast_year=ds[0],evidence='year_in_original_chart_date_header')
    if found:datum['institution_or_object_as_printed']=found
    out[c]=datum
    if len(out)%20==0:print('checked',len(out),flush=True)
out=dict(sorted(out.items()))
(HERE/'original_chart_evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
print('done',len(out),sum(bool(z.get('source_cast_year')) for z in out.values()),sum(bool(z.get('institution_or_object_as_printed')) for z in out.values()),flush=True)
