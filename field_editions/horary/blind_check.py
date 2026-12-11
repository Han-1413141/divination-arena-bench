"""仅使用公开输入，验证清单、原盘覆盖、研究分层及隔离边界。"""
from pathlib import Path
import hashlib
import json
import sys
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import arena_core as arena
from exam import chart_field

def require(value, reason):
    if not value:
        raise ValueError(reason)

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def walk(value):
    if isinstance(value,dict):
        yield from value
        for part in value.values():
            yield from walk(part)
    elif isinstance(value,list):
        for part in value:
            yield from walk(part)
    elif isinstance(value,str):
        yield value

def run():
    observations = arena.read(HERE / 'chart_observations.json')
    index = arena.read(HERE / 'source_index.json')
    sets = arena.read(HERE / 'validation.json')['editions']
    inventory=arena.read(HERE/'PUBLIC_FILES.json')
    for rel, expected in inventory.items():
        path=(HERE / rel).resolve()
        require(path.is_relative_to(HERE) and path.is_file() and digest(path)==expected,f'公开文件摘要不符 {rel}')
    seen=set()
    for group,count in [('prospective',4),('retrospective',2),('archive',1)]:
        ed=arena.Edition(HERE/group)
        ed.verify()
        require(ed.sha256==sets[group]['manifest_sha256'] and len(ed.index)==count,'清单摘要或题量不符')
        for cid in ed.index:
            require(cid not in seen,'重复案例')
            seen.add(cid)
            packet=ed.paper(cid)
            arena.public_only(packet)
            require(packet['method']=='western_horary' and len(packet['form']['questions'])==1,'题型错误')
            banned=('://','scorebook','source_index.json','official_answer','feedback_post','feedback_url')
            require(not any(t in s for s in walk(packet) for t in banned),'受试端含题源导航或私有键')
            chart=packet['chart']
            require(len(chart['天体'])>=10 and len(chart['四轴'])==4,'缺少十天体或四轴')
            require(all(len(v['宫头'])==12 for v in chart['分宫'].values()),'宫头不全')
            require(chart_field(chart,'positions/太阳')==chart['天体']['太阳'] and '分宫' in chart_field(chart,'index'),'单案离线查询失败')
            item=observations[cid]
            require(index[cid]['level']==group and item['origin']==index[cid]['opening_url'],'证据归属错误')
            require(urlsplit(item['origin']).scheme=='https' and index[cid]['champion_accuracy'] is None,'题源或冠军标签错误')
            if item['input_kind']=='published_question_wheel':
                require(item['published_location'] is None and len(item['source_10_body_tropical_dms'])==10,'原图边界错误')
            elif item['input_kind']=='original_question_datetime_and_place':
                require(bool(item['source_degree_controls_tropical']) and bool(item['coordinate_basis']),'缺少原刊星位或坐标范围')
            else:
                raise ValueError('未知取盘依据')
        # 评分自检使用明确虚构的字串。它们从未接触真实答案。
        fake='SELF-CHECK-CONTENT'
        control={'manifest_sha256':ed.sha256,'cases':{i:{'Q1':{'kind':'exact','expected':fake,'aliases':[]}} for i in ed.index}}
        for submission,expected_correct in [(fake,count),('EMPTY-CONTROL',0)]:
            response={'manifest_sha256':ed.sha256,'cases':{i:{'status':'completed','answers':{'Q1':submission}} for i in ed.index}}
            metric=arena.score(ed,response,control,None,scored_methods=('western_horary',))
            require(metric['by_method']['western_horary']['correct']==expected_correct,'公开虚拟答案自检失败')
    require(seen==set(index)==set(observations),'案例与原始观测集合不符')
    require(len({r['same_querent_block'] for r in index.values()})==6,'失主分组不符')
    return {'ok':True,'cases':len(seen),'scored_facts':len(seen),'questioner_blocks':6,'editions':{k:v['cases'] for k,v in sets.items()},'checks':'公开文件摘要、单案盲态、来源与原盘、虚拟内容评分'}
if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    print(json.dumps(run(),ensure_ascii=False,indent=2))

