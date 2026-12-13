"""Offline Kipper card and position reference. No case or result data are loaded."""

import csv
import re
from itertools import combinations
from pathlib import Path


def _read_cards():
    with Path(__file__).with_name('cards.tsv').open(encoding='utf-8', newline='') as stream:
        entries = list(csv.DictReader(stream, delimiter='\t'))
    if [int(entry['number']) for entry in entries] != list(range(1, 37)):
        raise ValueError('Kipper 牌表编号应恰为 1 至 36')
    return {int(entry['number']): {key: value for key, value in entry.items()
            if value and key != 'number'} for entry in entries}


CARDS = _read_cards()
PEOPLE = {1, 2, 5, 6, 12, 13}
PARTNERS = {(1, 2), (5, 6), (12, 13)}
POLISH = {'Osoba z Sądownictwa': 30, 'Zamożna Panna': 12, 'Spotkanie': 4}
EDITION = {
    'original kipper (19th century)': 'early', 'original kipper (pre-1920)': 'early',
    'original kipper (1920)': 'mirrored', 'original kipper (mirrored)': 'mirrored',
    'mystisches kipper': 'mystical', 'mystical kipper': 'mystical',
    'fin de siècle kipper': 'fds', 'fin de siecle kipper': 'fds',
}
FACES = {
    'early': {1: '右', 2: '左', 5: '右', 6: '左', 12: '左', 13: '右'},
    'mirrored': {1: '左', 2: '右', 5: '左', 6: '右', 12: '右', 13: '左'},
    'mystical': {1: '右', 2: '左', 5: '左', 6: '左', 12: '左', 13: '右'},
}
PAIRS = {
    (1, 7): '给男性主角的私人消息', (2, 7): '给女性主角的私人消息',
    (3, 15): '双方关系融洽而稳定', (8, 23): '不实的说法引起争议',
    (10, 20): '返家或迁居', (11, 27): '意料之外的丰厚进账',
    (1, 12): '男性主角身边的年轻女子', (3, 23): '正式协议或合同',
    (4, 21): '私下会面', (5, 30): '有经验的人出面提供专业帮助',
    (6, 8): '有关女性长辈的传言，或友善背后另有隐情', (6, 32): '从女性长辈处得到安慰',
    (7, 17): '消息带来惊喜', (7, 27): '未曾预料的好消息', (8, 36): '误会有望澄清',
    (9, 19): '旧事结束，转入新阶段', (9, 20): '迁居或调整家中布置',
    (9, 29): '原来受阻的局面发生松动', (9, 34): '更换工作或接手新任务',
    (10, 15): '旅途中的愉快相逢', (10, 22): '因公外出', (10, 35): '远行或行程较长',
    (11, 26): '成果丰厚，遇到好机会', (11, 34): '工作带来回报',
    (12, 17): '小小的惊喜', (15, 16): '心怀好感或惦念对方',
    (15, 25): '彼此尊重、欣赏', (15, 26): '感情上有喜事',
    (16, 21): '未对外说的心事', (16, 33): '反复琢磨一件令人担心的事',
    (17, 18): '孩子带来的喜悦或给孩子的礼物', (17, 27): '意外收获带来惊喜',
    (18, 20): '孩子与家庭生活', (18, 34): '刚开始的小项目',
    (19, 36): '告别之后又有盼头', (20, 21): '家人相处、私人生活',
    (22, 34): '工作中的规章或严格的主管', (23, 30): '咨询专业人士或办理正式手续',
    (24, 34): '劳动成果未获应有肯定', (24, 36): '失去的时间或信任有望挽回',
    (25, 34): '工作得到肯定', (26, 28): '所盼的事有了好结果',
    (26, 32): '麻烦得到缓解', (28, 35): '需要等候较久', (29, 34): '工作受日常规程限制',
    (31, 34): '工作中需要休整', (31, 36): '低迷期后恢复精力', (33, 36): '疑虑渐消',
}
MYSTICAL_ORDERED = {
    (7, 5): '男性长辈面向消息，可读作收信人', (13, 33): '男性同辈正为计划感到犹疑',
    (5, 13): '两名男子背向而坐，可比较各自重视的事',
}


def _text(value):
    if not isinstance(value, str):
        raise ValueError('牌位说明应为文本')
    if re.search(r'://|www\.|\b(?:https?|file|data):|[a-z0-9-]+\.(?:com|org|de|net)\b', value, re.I):
        raise ValueError('牌阵字段含外部链接')
    value = value.replace('原发布帖列', '初列').replace('原帖', '').replace('原读者', '')
    return re.sub(r'[，,]?第\d+楼复述', '', value)


def _number(value):
    if isinstance(value, str) and value.isdecimal():
        value = int(value)
    if type(value) is not int or value not in CARDS:
        raise ValueError('仅支持可核实的 1 至 36 号 Kipper 牌')
    return value


def _legacy(items, layout):
    numbers, positions, symbols, turns = [], [], [], []
    for item in items:
        name = _text(item.get('source_symbol', item.get('source_name', '')))
        number = _number(item.get('standard_kipper_number', POLISH.get(name)))
        if name in POLISH and POLISH[name] != number:
            raise ValueError('原牌名与标准牌号不符')
        numbers.append(number)
        positions.append(_text(str(item['position'])))
        symbols.append(name)
        turns.append(_text(item.get('orientation', 'unknown')))
    result = {'rows': [numbers], 'positions': positions, 'layout': layout,
              'orientation_reported': [turns], 'original_names': symbols}
    if items and items[0].get('position_question'):
        result['row_roles'] = [items[0]['position_question']]
    return result


def _normalize(chart):
    if isinstance(chart, list):
        return _legacy(chart, '按列出的先后次序')
    if not isinstance(chart, dict):
        raise ValueError('牌阵应为对象或旧版牌列')
    if 'rows' in chart:
        return chart
    record = chart.get('Q1', chart)
    if 'cards' not in record or record.get('method_label', 'Kipper') != 'Kipper':
        raise ValueError('缺少 Kipper 牌列')
    return _legacy(record['cards'], record.get('layout', ''))


def _matrix(value, rows):
    if not isinstance(value, list):
        return [[_text(value or 'unknown')] * len(row) for row in rows]
    if len(rows) == 1 and value and isinstance(value[0], str):
        value = [value]
    if len(value) != len(rows) or any(not isinstance(line, list) or len(line) != len(row)
                                      for line, row in zip(value, rows)):
        raise ValueError('方位与牌阵尺寸不匹配')
    return [[_text(item or 'unknown') for item in line] for line in value]


def _directions(row, edition, turns, explicit):
    markers, gazes = [], {}
    for index, number in enumerate(row):
        printed = FACES.get(edition, {}).get(number)
        actual = explicit[index].lower()
        if actual in ('unknown', '未记', 'not_reported', 'unmarked') and number in PEOPLE:
            actual = turns[index].lower()
        face = {'left': '左', 'right': '右', '左': '左', '右': '右',
                '向左': '左', '向右': '右'}.get(actual)
        if number not in PEOPLE and not face and not printed:
            continue
        marker = {'列': index + 1, '牌号': number}
        if printed:
            marker['正放图面'] = printed
        if edition == 'mystical' and number == 2:
            marker['图面说明'] = '头向左回望，脚步向右。这里按视线读。'
        if face:
            marker['依据'] = '记录的实际面向'
        elif explicit[index] in ('unknown', '未记', 'not_reported', 'unmarked') and printed:
            turn = turns[index].lower()
            if turn in ('reversed', '逆位', '倒置'):
                face = '左' if printed == '右' else '右'
                marker['依据'] = '按记录倒转图面'
            elif turn in ('upright', '正位', '正放'):
                face = printed
                marker['依据'] = '记录正放，按版别读图'
            elif turn in ('unknown', '未记', 'not_reported', 'unmarked'):
                face = printed
                marker['依据'] = '摆向未记，仅作正放假设'
        if face:
            step = 1 if face == '右' else -1
            gazes[index] = face
            marker.update(面向=face, 前方由近到远=row[index + step::step] if index + step >= 0 else [],
                          背后由近到远=row[index - step::-step] if index - step >= 0 else [])
        else:
            marker['面向'] = '未定'
        markers.append(marker)
    relations = []
    for left, right in combinations([index for index, number in enumerate(row) if number in PEOPLE], 2):
        pair = (row[left], row[right])
        relation = {'列': [left + 1, right + 1], '人物牌': list(pair), '中间牌': row[left + 1:right],
                    '传统配对': tuple(sorted(pair)) in PARTNERS}
        if left in gazes and right in gazes:
            relation['按上述面向'] = {('右', '左'): '相向', ('左', '右'): '背向',
                                    ('左', '左'): '同向左', ('右', '右'): '同向右'}[gazes[left], gazes[right]]
        relations.append(relation)
    return markers, relations


def _adjacent(row, edition, markers):
    result = []
    faces = {part['列']: part['面向'] for part in markers}
    for column, pair in enumerate(zip(row, row[1:]), 1):
        left, right = pair
        item = {'起列': column, '牌号': [left, right]}
        male_face = faces.get(column if left == 1 else column + 1)
        if {left, right} == {1, 17} and male_face in ('左', '右'):
            receiving = male_face == ('右' if left == 1 else '左')
            item['按上述面向举例'] = '男性主角收到礼物' if receiving else '男性主角送出礼物'
        elif (edition == 'mystical' and pair in MYSTICAL_ORDERED and
                all(faces.get(column + offset) == FACES[edition][number]
                    for offset, number in enumerate(pair) if number in PEOPLE)):
            item['按上述面向举例'] = MYSTICAL_ORDERED[pair]
        elif pair in {(1, 7), (2, 7), (3, 15), (8, 23), (10, 20), (11, 27)}:
            item['常见举例'] = PAIRS[pair]
        elif tuple(sorted(pair)) in PAIRS:
            item['两义合参'] = PAIRS[tuple(sorted(pair))]
        else:
            item['顺读'] = CARDS[left]['name_zh'] + '，用“' + CARDS[right]['meaning_zh'] + '”补充'
        result.append(item)
    return result


def _center(rows, central):
    match = re.search(r'第(\d+)行第(\d+)张', central)
    if not match:
        return {'标注': central}
    middle, column = (int(value) - 1 for value in match.groups())
    if not (0 <= middle < len(rows) and 0 <= column < len(rows[middle])):
        raise ValueError('中心位置超出牌阵')
    around = {'标注': central, '牌号': rows[middle][column]}
    for row_offset, vertical in [(-1, '上'), (0, ''), (1, '下')]:
        for column_offset, horizontal in [(-1, '左'), (0, ''), (1, '右')]:
            local_row = middle + row_offset
            local_column = column + column_offset
            if (vertical or horizontal) and 0 <= local_row < len(rows) and 0 <= local_column < len(rows[local_row]):
                around[horizontal + vertical] = rows[local_row][local_column]
    return around


def assist(chart) -> dict:
    chart = _normalize(chart)
    rows = [[_number(value) for value in line] for line in chart['rows']]
    if not rows or not all(rows):
        raise ValueError('牌列不能为空')
    deck = _text(chart.get('deck') or '未记')
    edition = EDITION.get(deck.strip().casefold())
    if edition == 'fds':
        raise ValueError('Fin de Siècle 为 39 张变体，不能套用传统 36 张编号表')
    turns = _matrix(chart.get('orientation_reported'), rows)
    facing = _matrix(chart.get('facing'), rows)
    roles = [_text(role) for role in chart.get('row_roles', [])]
    positions = [_text(position) for position in chart.get('positions', [])]
    if (roles and len(roles) != len(rows)) or (positions and any(len(line) != len(positions) for line in rows)):
        raise ValueError('行列标注与牌数不符')
    hints = [_number(number) for number in chart.get('qs', [])]
    extras = [_number(number) for number in chart.get('fallen_cards', [])]
    cut = chart.get('cut')
    cut_cards = [] if cut is None else [_number(number) for number in (cut if isinstance(cut, list) else [cut])]
    used = {value for line in rows for value in line} | set(hints + extras + cut_cards)
    result = {'deck': deck, 'layout': _text(chart.get('layout', '')), 'rows': rows, 'qs': hints,
              'orientation_reported': turns if isinstance(chart.get('orientation_reported'), list) else turns[0][0],
              'cut': cut, 'cards': {str(number): dict(CARDS[number]) for number in sorted(used)}, '逐行': []}
    if not edition:
        result['版别说明'] = '无可核版别，仅按记录的实际面向读图。'
    if roles:
        result['row_roles'] = roles
    if positions:
        result['positions'] = positions
    if 'facing' in chart:
        result['facing'] = facing
    if 'original_names' in chart:
        result['原牌名'] = [_text(name) for name in chart['original_names']]
    if 'fallen_cards' in chart:
        result['fallen_cards'] = extras
    if 'qs_note' in chart:
        result['qs_note'] = _text(chart['qs_note'])
    if 'central_position' in chart:
        result['指定中心及邻牌'] = _center(rows, _text(chart['central_position']))
    independent = '再为' in result['layout'] and '抽一张' in result['layout']
    for index, row in enumerate(rows):
        derived = bool(roles) and any(word in roles[index] for word in ('隐藏', '合计'))
        line = {'行': index + 1}
        if derived:
            line['读法'] = '本行是派生牌，按编号及对应位置参看，不假设实体朝向。'
        if hints and (len(rows) == 1 or len(hints) == len(rows)):
            line['QS'] = hints if len(rows) == 1 else [hints[index]]
        if independent:
            line['读法'] = '不同问题分别抽牌，按各自牌位读。'
        else:
            markers, pairs = _directions(row, None if derived else edition, turns[index], facing[index])
            if markers:
                line['人物与朝向'] = markers
            if pairs:
                line['人物关系'] = pairs
            line['相邻'] = _adjacent(row, None if derived else edition, markers)
            if len(row) >= 3 and len(row) % 2:
                middle = len(row) // 2
                line['中间位'] = {'列': middle + 1, '牌号': row[middle], '左右紧邻': [row[middle - 1], row[middle + 1]]}
                line['对称位置由外向内'] = [[row[offset], row[-1 - offset]] for offset in range(middle)]
        result['逐行'].append(line)
    if len(rows) > 1 and len(set(map(len, rows))) == 1:
        result['同列由上到下'] = [list(column) for column in zip(*rows)]
    result['读法'] = '先遵循标明的牌位。顺读以左牌为话题，右牌补充。两义合参是组合提示。QS、切牌、掉牌另列，同列只表示位置对应。'
    return result
