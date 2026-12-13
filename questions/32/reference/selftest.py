"""Offline checks. Supply --public-root to include the older public release."""

import argparse
import json
from pathlib import Path
from copy import deepcopy

from kipper32 import CARDS, PAIRS, assist


def validate(chart):
    before = deepcopy(chart)
    result = assist(chart)
    assert chart == before
    output = json.dumps(result, ensure_ascii=False)
    assert not any(word in output for word in ('://', 'www.', '楼复述', '原帖', 'case_id', 'question', 'source_', 'feedback'))
    if isinstance(chart, dict) and 'rows' in chart:
        for field in ('rows', 'qs', 'cut', 'positions', 'orientation_reported', 'fallen_cards', 'deck'):
            if field in chart:
                assert result[field] == chart[field], field
        for index, row in enumerate(chart['rows']):
            line = result['逐行'][index]
            assert [pair['牌号'] for pair in line['相邻']] == [row[start:start + 2] for start in range(len(row) - 1)]
            if not chart.get('deck'):
                assert all(person['面向'] == '未定' for person in line.get('人物与朝向', []))
    return result


def validate_public(path, count):
    cases = json.loads(path.read_bytes())
    assert len(cases) == count
    for case in cases:
        result = validate(case['chart'])
        for number, entry in case['reference']['cards'].items():
            assert result['cards'][number]['name_de'] == entry['name_de']
        if 'central_position' in case['chart']:
            assert result['指定中心及邻牌']['牌号'] == 16
        if result['qs'] and len(result['rows']) == 1:
            assert result['逐行'][0]['QS'] == result['qs']
        if len(result['rows']) == len(result['qs']):
            assert [row['QS'][0] for row in result['逐行']] == result['qs']
        if result.get('row_roles', [''])[0] == '主牌':
            for line in result['逐行'][1:]:
                assert all('正放图面' not in marker for marker in line.get('人物与朝向', []))
    print(path.name, count, 'OK')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--public-root', type=Path)
    parser.add_argument('--cases', type=Path)
    args = parser.parse_args()
    assert set(CARDS) == set(range(1, 37))
    assert all(entry.get('meaning_zh') and entry.get('extension_zh') for entry in CARDS.values())
    assert all(1 <= left < right <= 36 for left, right in PAIRS)
    chart = {'rows': [[1, 17, 2]], 'deck': 'Mystisches Kipper'}
    for deck, expected, movement in [('Mystisches Kipper', '相向', '收到'),
                                     ('Original Kipper (19th century)', '相向', '收到'),
                                     ('Original Kipper (mirrored)', '背向', '送出')]:
        result = validate(dict(chart, deck=deck))['逐行'][0]
        assert result['人物关系'][0]['按上述面向'] == expected
        assert movement in result['相邻'][0]['按上述面向举例']
        assert result['人物关系'][0]['中间牌'] == [17]
    reversed_line = assist(dict(chart, orientation_reported='reversed'))['逐行'][0]
    assert reversed_line['人物关系'][0]['按上述面向'] == '背向'
    explicit = assist({'rows': [[1, 17]], 'facing': [['左', '未记']]})
    assert '送出' in explicit['逐行'][0]['相邻'][0]['按上述面向举例']
    unknown = validate({'rows': [[1, 17, 2]], 'qs': [17, 8]})
    assert '按上述面向' not in unknown['逐行'][0]['人物关系'][0]
    assert '按上述面向举例' not in unknown['逐行'][0]['相邻'][0]
    vague = assist(dict(chart, deck='Original Kipper'))
    assert '按上述面向' not in vague['逐行'][0]['人物关系'][0]
    assert assist(dict(chart, feedback='x', case_id='x', question='x')) == assist(chart)
    for bad in ({'rows': [[True]]}, {'rows': [[39]]}, {'rows': [[]]}, dict(chart, deck='Fin de Siècle Kipper')):
        try:
            assist(bad)
        except ValueError:
            continue
        raise AssertionError('无效牌阵被接受')
    print(len(CARDS), 'cards,', len(PAIRS), 'pairs, orientation and input checks OK')
    cases = args.cases or Path(__file__).resolve().parent.parent / 'field30_kipper/cases.json'
    if args.cases or cases.exists():
        validate_public(cases, 31)
    if args.public_root:
        validate_public(args.public_root / 'field_round17/kipper.json', 13)
        for number in (173, 308, 461, 564, 725, 849):
            path = args.public_root / f'field_round3/european-cards/units/EU-{number}.json'
            old = json.loads(path.read_bytes())['chart']
            result = validate(old)
            assert result['rows'][0] == [card['standard_kipper_number'] for card in old['Q1']['cards']]
            if number == 173:
                assert '相邻' not in result['逐行'][0]
        path = args.public_root / 'field_round6/cards/public/forms/A/FC6-A6EEDF7FA1.json'
        assert validate(json.loads(path.read_bytes())['chart'])['rows'] == [[30, 12, 4]]
        print('6 + 1 legacy Polish chart checks OK')


if __name__ == '__main__':
    main()
