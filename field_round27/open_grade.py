"""Blind review of open answers. Identity and signature checks are external."""

import hashlib
import json
import re
import secrets
import unicodedata


CASE_FIELDS = ('case_id', 'question', 'fact', 'criterion')
ROW_FIELDS = (*CASE_FIELDS, 'answer_id', 'text')
LABELS = ('hit', 'partial', 'miss')
RECEIPT_FIELDS = ('plan_sha256', 'blind_id', 'packet_sha256', 'slot',
                  'reviewer_id', 'label', 'reason', 'prior_sha256')
IDENTIFIER = re.compile(
    r'https?://|www\.|\b(?:chatgpt|gpt[- ]?\d|openai|claude|gemini|deepseek)\b|'
    r'(?<!\w)@[\w.-]+|(?:^|\s)(?:model|source|author|award|winner|autor|'
    r'źródło|nagroda|zwycięzca|模型|来源|作者|奖项|获奖者)\s*[:：]', re.I)


def _encoded(kind, data):
    return json.dumps(['open-grade-v1', kind, data], ensure_ascii=False,
                      sort_keys=True, allow_nan=False, separators=(',', ':')).encode('utf-8')


def _hash(kind, data):
    return hashlib.sha256(_encoded(kind, data)).hexdigest()


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _string(value):
    return type(value) is str and bool(value.strip())


def _cases(rows, *, answers):
    _require(type(rows) is list and rows, 'expected a nonempty list')
    cases = {}
    seen = set()
    for row in rows:
        _require(type(row) is dict, 'expected a dictionary')
        fields = set(row)
        _require(fields == set(ROW_FIELDS) or (not answers and fields == set(CASE_FIELDS)),
                 'unexpected row fields')
        _require(all(_string(value) for value in row.values()), 'empty or non-string field')
        case_id = row['case_id']
        case = {key: row[key] for key in CASE_FIELDS}
        _require(cases.setdefault(case_id, case) == case, 'conflicting case definition')
        if 'answer_id' in row:
            _require(row['answer_id'] not in seen, 'duplicate answer_id')
            seen.add(row['answer_id'])
    return cases


def freeze_cases(rows):
    """Commit the entire case set before collecting answers. Store the hash externally."""
    return _hash('cases', _cases(rows, answers=False))


def prepare(rows, frozen_sha256):
    """Create a private JSON plan once. Reuse it for all rounds of the same review."""
    cases = _cases(rows, answers=True)
    _require(_hash('cases', cases) == frozen_sha256, 'case freeze mismatch')
    groups = {}
    for row in rows:
        normalized = ' '.join(unicodedata.normalize('NFC', row['text']).split())
        key = (row['case_id'], normalized)
        groups.setdefault(key, []).append(row['answer_id'])
    entries = []
    for (case_id, text), answer_ids in groups.items():
        packet = {field: cases[case_id][field] for field in ('question', 'fact', 'criterion')}
        packet['text'] = text
        _require(not any(IDENTIFIER.search(unicodedata.normalize('NFKC', value))
                         for value in packet.values()), 'possible identifying text: redact first')
        entries.append({'blind_id': secrets.token_hex(16), 'case_id': case_id,
                        'answer_ids': answer_ids, 'packet': packet})
    secrets.SystemRandom().shuffle(entries)
    plan = {'frozen_sha256': frozen_sha256, 'entries': entries}
    plan['plan_sha256'] = _hash('plan', plan)
    return plan


def _entries(plan):
    expected = _hash('plan', {key: value for key, value in plan.items() if key != 'plan_sha256'})
    _require(plan['plan_sha256'] == expected, 'private plan changed')
    entries = {entry['blind_id']: entry for entry in plan['entries']}
    _require(entries and len(entries) == len(plan['entries']), 'invalid blind IDs')
    for entry in entries.values():
        _require(set(entry['packet']) == {'question', 'fact', 'criterion', 'text'},
                 'unexpected packet fields')
    return entries


def packets(plan):
    """Only the four-field values may be displayed. Keys are opaque routing handles."""
    entries = list(_entries(plan).items())
    secrets.SystemRandom().shuffle(entries)
    return {blind_id: dict(entry['packet']) for blind_id, entry in entries}


def _content(receipt):
    content = {field: receipt[field] for field in RECEIPT_FIELDS}
    _require(type(content['slot']) is int and content['slot'] in (1, 2, 3), 'invalid slot')
    _require(all(_string(value) for key, value in content.items() if key != 'slot'),
             'invalid receipt field')
    _require(content['label'] in LABELS, 'invalid label')
    return content


def make_receipt(plan, blind_id, slot, reviewer_id, label, reason, prior_sha256='none'):
    """Construct unsigned evidence. For slot 3 use the prior_sha256 from grade()."""
    entry = _entries(plan)[blind_id]
    content = _content({'plan_sha256': plan['plan_sha256'], 'blind_id': blind_id,
                        'packet_sha256': _hash('packet', entry['packet']), 'slot': slot,
                        'reviewer_id': reviewer_id, 'label': label, 'reason': reason,
                        'prior_sha256': prior_sha256})
    _require((slot == 3) == (prior_sha256 != 'none'), 'invalid prior binding')
    return {**content, 'receipt_sha256': _hash('receipt', content)}


def signed_bytes(receipt):
    """Bytes for the external review service to sign or verify."""
    fields = set(RECEIPT_FIELDS) | {'receipt_sha256'}
    _require(type(receipt) is dict and set(receipt) in (fields, fields | {'signature'}),
             'unexpected receipt fields')
    content = _content(receipt)
    _require(_hash('receipt', content) == receipt['receipt_sha256'], 'receipt changed')
    return _encoded('signed', {**content, 'receipt_sha256': receipt['receipt_sha256']})


def grade(plan, receipts, verify=None):
    """verify(bytes, signature) must return the authenticated, authorized canonical person ID."""
    entries = _entries(plan)
    votes = {blind_id: {} for blind_id in entries}
    for receipt in receipts:
        payload = signed_bytes(receipt)
        blind_id = receipt['blind_id']
        _require(blind_id in entries and receipt['plan_sha256'] == plan['plan_sha256'],
                 'unknown task or wrong plan')
        _require(_hash('packet', entries[blind_id]['packet']) == receipt['packet_sha256'],
                 'packet mismatch')
        _require(callable(verify) and _string(receipt.get('signature')), 'verification required')
        identity = verify(payload, receipt['signature'])
        _require(_string(identity) and identity == receipt['reviewer_id'], 'invalid signer')
        group = votes[blind_id]
        _require(receipt['slot'] not in group, 'duplicate review slot')
        _require(all(other['reviewer_id'] != identity for other in group.values()),
                 'reviewers must be distinct')
        group[receipt['slot']] = receipt

    results = {}
    disputes = {}
    for blind_id, group in votes.items():
        label = None
        status = 'pending'
        primary = [group[slot] for slot in (1, 2) if slot in group]
        _require(all(item['prior_sha256'] == 'none' for item in primary), 'invalid primary')
        if len(primary) == 2 and primary[0]['label'] != primary[1]['label']:
            prior = _hash('prior', [item['receipt_sha256'] for item in primary])
            if 3 in group:
                _require(group[3]['prior_sha256'] == prior, 'wrong adjudication context')
                label = group[3]['label']
                status = 'adjudicated'
            else:
                disputes[blind_id] = prior
                status = 'needs_third'
        else:
            _require(3 not in group, 'third review without a disagreement')
            if len(primary) == 2:
                label = primary[0]['label']
                status = 'agreed'
        for answer_id in entries[blind_id]['answer_ids']:
            results[answer_id] = {'status': status, 'label': label,
                                  'correct': None if label is None else label == 'hit'}
    pending = sum(result['correct'] is None for result in results.values())
    accuracy = None if pending else sum(result['correct'] for result in results.values()) / len(results)
    return {'results': results, 'needs_third': disputes, 'pending': pending,
            'unique_packets': len(entries), 'accuracy': accuracy}
