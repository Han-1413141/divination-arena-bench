"""取原赛事开帖的第N道问句。保留可证时代的短术语、原件摘要；不保存答案或转发赛帖。"""
from collections import defaultdict
from pathlib import Path
import concurrent.futures, hashlib, json, re
import requests
import os
from bs4 import BeautifulSoup
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def read(p):return json.loads(p.read_bytes())
def textsha(s):return hashlib.sha256(s.encode()).hexdigest()
catalog=read(ROOT/'sources/github_publication/contest_wave2/dedup/core_audit.json')['base_case_inventory']
bindings={}
def bind(cid,url,event):
    m=re.search(r'(\d{7})-(\d+)$',event)
    if m and url:bindings[cid]=(m[1],int(m[2]),url)
for x in catalog:
    if x['method']=='liuyao':bind(x['id'],x['original_post'],x['event_key'])
legacy=ROOT/'judge/github_publication/ranked_round_v15/event_links.json'
readbacks=read(ROOT/'sources/github_publication/ranked_round_v15_paired/.study/source_readback.json')
for x in read(legacy)['new_events']:
    cid=x['id']
    if cid in readbacks:bind(cid,readbacks[cid]['original_post'],x['stable_event_key'])
for x in read(ROOT/'github_release/divination-arena-bench-source-data/field_round3/tianji/researcher/source_registry.json'):
    bind(x['case_id'],x['organizer_post'],x['event_id'])
all_periods=defaultdict(set)
for cid,(period,slot,url) in bindings.items():all_periods[period].add(url)
primary_sources={}
def addhtml(f):
    s=BeautifulSoup(f,"html.parser")
    n=s.select_one('div.replycontent')
    if n is None:
        for node in s.find_all(string=lambda t:t and '以下均为真实卦例' in t):
            n=next((el for el in node.parents if 450<=len(el.get_text(' ',strip=True))<10500),None)
            if n is not None:break
        if n is None:return None
    return '\n'.join(n.stripped_strings)
d=ROOT/'judge/competitions'
for period in all_periods:
    structured=d/'tianji2022'/period/'sources.json'
    if structured.exists():primary_sources[period]=read(structured)['original'].replace(' | ','\n');continue
    candidates=[d/'tianji2023/local_only'/period/'0.html']
    for base in [ROOT/'judge/github_publication/new_independent',d/'tianji2020',ROOT/'judge/github_publication/extra_liuyao']:
        candidates+=list(base.glob('**/'+period+'*/0.html'))+list(base.glob('**/*'+period+'*_0.html'))
        candidates+=list(base.glob('**/'+period+'/'+'0.html'))+list(base.glob('**/'+period+'.html'))
    for f in candidates:
        if f.exists():
            t=addhtml(f.read_bytes())
            if t:primary_sources[period]=t;break
def fetch(x):
    per,urls=x
    if per in primary_sources:return
    for u in list(dict.fromkeys([next(iter(urls)).split('#')[0].split('?')[0], 'https://bbscn-ly.luckerhome.com/posts/list/108/'+per+'.html','https://tj.howzhan.com/post/g108t'+per])):
        try:
            res=requests.get(u,timeout=(4,6));res.raise_for_status();t=addhtml(res.content)
            if t:primary_sources[per]=t;break
        except requests.RequestException:pass
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:list(pool.map(fetch,all_periods.items()))
print('bound cases, opened rounds, total rounds',len(bindings),len(primary_sources),len(all_periods),flush=True)
num_convert={'一':1,'二':2,'三':3,'１':1,'２':2,'３':3,'４':4,'四':4}
header=re.compile(r'^(?:(?:卦例|案例|例题|卦|问题|第)\s*)?([1234１２３４一二三四])\s*(?:[）)\-、.．：:，]|(?:卦|题)\s*[、.：:]?)\s*(.*)$')
# Common modern technical/institutional words only. Count as era evidence only inside the question's numbered block.
markers=re.compile(r'U盘|显示屏|软件|身份证|银行卡|车牌|摇号|提车|驾驶证|驾照|驾校|科目[一二三四1234]|购车|买车|研究生|高考|公务员|事业单位|教师资格|教师编制|考编|教师招聘|考研|政审|国企|公司|职称|工厂|电工|中标|投标|招标|竞聘|面试|部门|岗位|干部|工作调动|工作单位|单位.{0,6}(?:调动|调岗|借调|请假|选聘)|职务.{0,3}调整|金融|银行|发票|英语(?:四|六)级|英语考试|经济适用房|电子|电脑|二手房|电梯|快递|微信|人民币|招聘|大学|录取通知书|笔试|满分(?:为)?(?:100|一百)分|选聘|拿到.{0,2}offer|贷款|营业执照|驾考|公示|驾驶|开车|报名考.{0,3}证|高中|毕业证|学籍|手机|网店|公司|社保|医疗保险|薪资|国庆节')
digits=re.compile(r'(?:于|在|公历|阳历|起卦时间.{0,3})((?:19|20)\d{2})[-/.年]\d{1,2}[-/.月]\d{1,2}')
def candidates(text):
    result=defaultdict(list);current=None
    for line in text.splitlines():
        line=line.strip()
        if re.search(r'开奖|优秀作品|优秀分析|答题示例|反馈如下|公布答案',line):
            current=None;continue
        m=header.match(line)
        if m:
            val=num_convert.get(m[1]) or int(m[1])
            current=val if val in (1,2,3,4) else None
            if current:result[current].append(m[2])
        elif current and len(line)<190 and not re.search(r'评判|卦例简介|回复|截止|前十|[活动规]则|奖励|开赛|状元|优胜|评奖|公告|SCORE|特此说明',line):
            result[current].append(line)
        else:current=None
    return result
out={}
for cid,(period,slot,url) in sorted(bindings.items()):
    if period not in primary_sources:continue
    raw=primary_sources[period];opts=candidates(raw).get(slot,[])
    nonformat=[t for t in opts if not any(w in t for w in ('附结论','结论：','阁下','易币','论易理','附分析','满分参与','三道题','分派奖'))]
    # Only trust individual question lines, not other round boilerplate or generic platform notices.
    qlines=[x for x in nonformat if (('？' in x or '?' in x or '测' in x or '问' in x or '求' in x or '卦主' in x or '请断' in x or '应聘' in x) and not re.search('反馈|发卦|意见|活动|用户|截图|遏制|答案|平台|官方|冠军|规则|公开奖|举例|示例',x))]
    anchors=sorted({m[0] for l in qlines for m in markers.finditer(l)})
    out[cid]={'primary_round_opening_sha256_normalized':textsha(raw),'indexed_question_extracted':bool(qlines),'era_specific_original_terms':anchors}
    if qlines:out[cid]['extracted_lines_sha256']=textsha('\n'.join(qlines))
    if cid in os.environ.get('SAMPLE_CALENDAR_QUESTIONS','').split(','):
        print(cid, [t[:95] for t in qlines][:3],flush=True)
(HERE/'original_question_evidence.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n','utf8')
print('source questions identified, with modern marker',sum(x['indexed_question_extracted'] for x in out.values()),sum(bool(x['era_specific_original_terms']) for x in out.values()),flush=True)
