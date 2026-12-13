"""Read anonymous cases and verify or score this independent research archive."""
import argparse
import hashlib
import json
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOMAIN = b'divination-arena-bench/v1.7/archives/jinkou-and-historical/1\0'


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def canonical(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True, allow_nan=False).encode('utf-8')


def normalized(value):
    if not isinstance(value, str):
        raise ValueError('提交内容应为词语。')
    return ' '.join(unicodedata.normalize('NFKC', value).casefold().split())


def public_index():
    cases = read(ROOT / 'manifest.json')['cases']
    indexed = {case['id']: case for case in cases}
    if len(indexed) != len(cases):
        raise ValueError('案例编号重复。')
    for case_id, row in indexed.items():
        file = ROOT / row['form']
        if read(file)['id'] != case_id or hashlib.sha256(file.read_bytes()).hexdigest() != row['form_sha256']:
            raise ValueError(f'{case_id} 的题面与清单不符。')
    return indexed


def open_keys(path, public):
    records = read(path)['records']
    keyed = {r['case_id']: r for r in records}
    if set(keyed) != set(public) or len(records) != len(public):
        raise ValueError('本地评分记录与公开题号不一致。')
    nonces = set()
    for case_id, opening in keyed.items():
        key = opening['holder_record']
        salt = bytes.fromhex(opening['salt_hex'])
        digest = hashlib.sha256(DOMAIN + case_id.encode('ascii') + b'\0' + salt + canonical(key)).hexdigest()
        if len(salt) != 32 or salt in nonces or digest != public[case_id]['private_key_commitment_sha256']:
            raise ValueError(f'{case_id} 的承诺与裁判键不符。')
        if key['public_form_sha256'] != public[case_id]['form_sha256'] or key['case_id'] != case_id:
            raise ValueError(f'{case_id} 的本地裁判键引用了其他题面。')
        nonces.add(salt)
    return {case_id: value['holder_record'] for case_id, value in keyed.items()}


def score(key, response):
    if not isinstance(response, dict) or not set(response) <= {'items', 'shape'}:
        return {'status': 'invalid', 'correct': 0}
    item_list = response.get('items', [])
    shape = response.get('shape', '')
    if not isinstance(item_list, list) or not all(isinstance(word, str) for word in item_list) or not isinstance(shape, str):
        return {'status': 'invalid', 'correct': 0}
    selected = [shape] if key['score_type'] == '形制' else item_list
    entries = {normalized(word) for word in selected if normalized(word)}
    positives = [{normalized(word) for word in group} for group in key['accepted_categories']]
    known_negative = {normalized(word) for word in key['confirmed_negative_terms']}
    matches = [int(bool(entries & group)) for group in positives]
    extra = entries - set.union(*positives)
    review = bool(extra - known_negative)
    return {'status': 'human_review_needed' if review else 'scored', 'correct': None if review else int(all(matches) and not extra), 'matched_fact_count': sum(matches), 'fact_count': len(matches), 'fact_vector_provisional': matches}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['case', 'list', 'verify', 'score', 'human-reference'])
    parser.add_argument('--id')
    parser.add_argument('--opening')
    parser.add_argument('--answers', help='UTF-8 JSON object keyed by case ID')
    args = parser.parse_args()
    cases = public_index()
    if args.command == 'list':
        return list(cases)
    if args.command == 'case':
        if args.id not in cases:
            parser.error('请用 --id 指定已收录的案例。')
        return read(ROOT / cases[args.id]['form'])
    keys = open_keys(args.opening, cases) if args.opening else None
    if args.command == 'verify':
        return {'forms_checked': len(cases), 'private_commitments_verified': len(keys) if keys else 0}
    if keys is None:
        parser.error('核分必须提供本地 --opening 路径。')
    if args.command == 'human-reference':
        submissions = {key: value['original_human_normalized_for_this_fact'] for key, value in keys.items()}
    else:
        if not args.answers:
            parser.error('请提供 --answers。')
        submissions = read(args.answers)
        if not isinstance(submissions, dict) or not set(submissions) <= set(cases):
            parser.error('答卷应为按题号组织的 JSON 对象。')
    result = {}
    for case_id, key in keys.items():
        answer = submissions.get(case_id)
        value = score(key, answer) if case_id in submissions else {'status': 'missing', 'correct': 0}
        if args.command == 'human-reference' and (value['correct'] != key['original_human_case_score'] or value['fact_vector_provisional'] != key['original_human_fact_vector']):
            raise ValueError(f'{case_id} 的人工记录与评分规则不符。')
        result[case_id] = {'group': cases[case_id]['group'], **value}
    return result


if __name__ == '__main__':
    print(json.dumps(main(), ensure_ascii=False, indent=2))
