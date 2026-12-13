"""Verify the three frozen editions, their question files, and shared-event counts."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def require(condition, message):
    if not condition:
        raise ValueError(message)

def verify(bench, root=ROOT):
    catalog = read(root / 'catalog.json')
    events = read(root / catalog['source_register'])
    views = read(root / catalog['observations_by_view'])
    human = read(root / catalog['human_comparison'])
    unique_events = {event['event_id'] for event in events}
    require(len(events) == len(unique_events) == catalog['unique_events'], '独立事件数或案号重复')
    require({view['cluster_id'] for view in views} == unique_events, '视图没有关联到全部事件')
    require(all(view['cluster_id'] == view['event_id'] for view in views), '同案关系有误')
    available = set()
    for name, edition in catalog['editions'].items():
        path = root / edition['manifest']
        require(hashlib.sha256(path.read_bytes()).hexdigest() == edition['manifest_sha256'], f'{name} 清单与冻结版本不符')
        subprocess.run([sys.executable, '-B', str(bench), '--root', str(path.parent), 'verify'], check=True, stdout=subprocess.DEVNULL)
        manifest = read(path)
        require(manifest['case_count'] == edition['view_count'], f'{name} 数量不一致')
        for case in manifest['cases']:
            for question in case['qids']:
                available.add((name, case['id'], question, (path.parent / case['path']).relative_to(root).as_posix()))
    registered = {(view['edition'], view['event_id'], view['qid'], view['public_case_file']) for view in views}
    require(available == registered and len(registered) == len(views) == catalog['method_views'], '题面与观测索引不一致')
    strata = {row['condition']: row for row in human['strata']}
    require(len(strata) == catalog['information_conditions'], '参照层数不一致')
    for name, row in strata.items():
        group = [view for view in views if view['stratum'] == name]
        require(sorted(row['events']) == sorted(view['event_id'] for view in group), '分层案号不符')
        require(row['method_view_count'] == len(group), '分层数量不符')
        require(0 <= row['ordinary_correct'] <= row['ordinary_submissions'], '参照分母无效')
    photo_count = sum(len(photos) for event in events for photos in event.get('photo_fingerprints', {}).values())
    require(photo_count == 15, '应有五次出题、揭晓的十五个照片指纹')
    print(f"通过。{len(catalog['editions'])} 份冻结题包，{len(unique_events)} 个独立事件，{len(views)} 份方法题面，{len(strata)} 种信息条件，{photo_count} 个照片指纹。")

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bench', type=Path, default=ROOT.parent / 'bench.py')
    args = parser.parse_args()
    verify(args.bench.resolve())
