import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'


def read(path):
    return json.loads(path.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()


def verify(key_path=None):
    manifest_path = PUBLIC / 'manifest.json'
    manifest = read(manifest_path)
    by_case = {}
    for row in manifest['cases']:
        packets = {}
        for form, details in row['forms'].items():
            content = (PUBLIC / details['path']).read_bytes()
            if digest(content) != details['sha256']:
                raise ValueError(f"卷面摘要不符 {row['id']} {form}")
            packet = json.loads(content)
            if packet['case_id'] != row['id'] or packet['method'] != row['method']:
                raise ValueError('卷面题号或术数错误')
            packets[form] = packet
        first, second = packets['A'], packets['B']
        options = first.pop('options')
        if second.pop('options') != options[1:] + options[:1] or first != second or len(set(options)) != len(options):
            raise ValueError('A/B 内容或选项轮换错误')
        if row['id'] in by_case:
            raise ValueError('重复题号')
        by_case[row['id']] = options
    if key_path:
        key = read(key_path)
        if digest(canonical(key)) != manifest['judge_commitment']:
            raise ValueError('裁判答案承诺错误')
        if {case: value['answer'] for case, value in key['cases'].items()}.keys() != by_case.keys():
            raise ValueError('裁判答案的题号集合不同')
        for case_id, value in key['cases'].items():
            if value['answer'] not in by_case[case_id]:
                raise ValueError(f'答案不在选项中 {case_id}')
    return manifest, by_case


def main():
    parser = argparse.ArgumentParser(description='现代少样本术数离线工具')
    sub = parser.add_subparsers(dest='cmd', required=True)
    check = sub.add_parser('verify')
    check.add_argument('--key', type=Path)
    for command in ('paper', 'lookup'):
        case = sub.add_parser(command)
        case.add_argument('id')
        case.add_argument('--form', choices=('A', 'B'), default='A')
    grade = sub.add_parser('score')
    grade.add_argument('--key', required=True, type=Path)
    grade.add_argument('submission', type=Path)
    args = parser.parse_args()
    manifest, options = verify(getattr(args, 'key', None))
    if args.cmd == 'verify':
        result = Counter(row['method'] for row in manifest['cases'])
    elif args.cmd in ('paper', 'lookup'):
        row = next((row for row in manifest['cases'] if row['id'] == args.id), None)
        if row is None:
            parser.error('题号不存在')
        packet = read(PUBLIC / row['forms'][args.form]['path'])
        result = packet if args.cmd == 'paper' else packet['chart']
    else:
        submitted = read(args.submission)
        if not isinstance(submitted, dict) or submitted.keys() - options.keys():
            parser.error('答卷应为 JSON 对象且只含该卷题号')
        key = read(args.key)['cases']
        result = {}
        for row in manifest['cases']:
            case_id = row['id']
            selected = submitted.get(case_id)
            if isinstance(selected, str):
                selected = selected.strip()
            if selected in ('', '弃答', None):
                status = 'abstention'
            elif selected not in options[case_id]:
                status = 'invalid'
            else:
                status = 'correct' if selected == key[case_id]['answer'] else 'wrong'
            result.setdefault(row['method'], Counter())[status] += 1
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
