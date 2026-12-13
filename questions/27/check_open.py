"""Run with python -B check_open.py. Only synthetic inputs and mock receipts are used."""

import copy
import json
import secrets
import unittest

if __package__:
    from . import open_grade as review
else:
    import open_grade as review


class OpenReviewTests(unittest.TestCase):
    def setUp(self):
        self.case = dict(case_id='source-X', question='Co było w pudełku?',
                         fact='Żółty klucz.', criterion='Obiekt i kolor.')
        self.row = dict(self.case, answer_id='human-prize', text='Żółty klucz.')
        self.freeze = review.freeze_cases([self.case])
        self.plan = review.prepare([self.row], self.freeze)
        self.handle = next(iter(review.packets(self.plan)))
        self.mock_records = {}

    def vote(self, slot, label='hit', identity=None, prior='none', handle=None):
        person = identity or f'test-{slot}'
        receipt = review.make_receipt(self.plan, handle or self.handle, slot, person,
                                      label, 'Próba.', prior)
        ticket = secrets.token_hex(16)
        self.mock_records[ticket] = (review.signed_bytes(receipt), person)
        return dict(receipt, signature=ticket)

    def mock_verify(self, payload, ticket):
        stored, identity = self.mock_records.get(ticket, (None, None))
        return identity if payload == stored else None

    def evaluate(self, *receipts):
        return review.grade(self.plan, list(receipts), self.mock_verify)

    def test_schema(self):
        for bad in ([], None, [None], [self.row, self.row], [dict(self.row, source='x')]):
            with self.assertRaises(ValueError):
                review.prepare(bad, self.freeze)
        for key in self.row:
            for value in ('', '  ', None, 7, True):
                with self.assertRaises(ValueError):
                    review.prepare([{**self.row, key: value}], self.freeze)
            with self.assertRaises(ValueError):
                review.prepare([{name: value for name, value in self.row.items() if name != key}],
                               self.freeze)

    def test_freeze(self):
        changed = dict(self.row, answer_id='machine', text='Inna odpowiedź.')
        self.assertEqual(self.freeze, review.freeze_cases([self.row, changed]))
        for field in self.case:
            different = {**changed, field: 'changed'}
            with self.assertRaises(ValueError):
                review.prepare([different], self.freeze)
            with self.assertRaises(ValueError):
                review.prepare([self.row, different], self.freeze)
        with self.assertRaises(ValueError):
            review.prepare([self.row], '0' * 64)

    def test_blind_packet(self):
        packet = review.packets(self.plan)[self.handle]
        self.assertEqual(packet, {key: self.row[key] for key in ('question', 'fact', 'criterion', 'text')})
        packet['text'] = 'changed'
        self.assertEqual(review.packets(self.plan)[self.handle]['text'], self.row['text'])
        for clue in ('GPT-6.2', 'Model: x', 'https://example.invalid', '@autor', 'Źródło: X', 'Nagroda: Y'):
            for field in ('question', 'fact', 'criterion', 'text'):
                rows = [{**self.row, field: clue}]
                with self.assertRaises(ValueError):
                    review.prepare(rows, review.freeze_cases(rows))

    def test_dedup_and_denominator(self):
        rows = [self.row, dict(self.row, answer_id='model', text=' Z\u0307ółty\n klucz. '),
                dict(self.row, case_id='other', answer_id='other'),
                dict(self.row, answer_id='short', text='Klucz.')]
        frozen = review.freeze_cases(rows)
        self.assertEqual(frozen, review.freeze_cases(rows[::-1]))
        self.plan = json.loads(json.dumps(review.prepare(rows, frozen)))
        self.assertEqual(len(review.packets(self.plan)), 3)
        receipts = []
        for entry in self.plan['entries']:
            label = 'hit' if len(entry['answer_ids']) == 2 else 'miss'
            receipts.extend(self.vote(slot, label, handle=entry['blind_id']) for slot in (1, 2))
        self.assertIsNone(self.evaluate(*receipts[:-1])['accuracy'])
        result = self.evaluate(*receipts)
        self.assertEqual(result['accuracy'], 0.5)
        self.assertEqual(result['results']['model'], result['results']['human-prize'])
        self.assertFalse(result['results']['other']['correct'])

    def test_pending_and_agreement(self):
        for result in (review.grade(self.plan, []), self.evaluate(self.vote(2))):
            self.assertEqual(result['pending'], 1)
            self.assertIsNone(result['accuracy'])
            self.assertIsNone(result['results']['human-prize']['correct'])
        for label in review.LABELS:
            result = self.evaluate(self.vote(2, label), self.vote(1, label))
            self.assertEqual(result['accuracy'], float(label == 'hit'))
            self.assertEqual(result['results']['human-prize']['status'], 'agreed')

    def test_dispute(self):
        first, second = self.vote(1), self.vote(2, 'miss')
        pending = self.evaluate(second, first)
        self.assertIsNone(pending['accuracy'])
        prior = pending['needs_third'][self.handle]
        third = self.vote(3, 'partial', prior=prior)
        result = self.evaluate(third, first, second)
        self.assertEqual(result['accuracy'], 0.0)
        self.assertEqual(result['results']['human-prize'],
                         {'status': 'adjudicated', 'label': 'partial', 'correct': False})
        for bad in ((first, third), (first, self.vote(2), third),
                    (first, second, self.vote(3, identity='test-1', prior=prior)),
                    (first, second, self.vote(3, prior='wrong')),
                    (first, self.vote(2, 'partial'), third)):
            with self.assertRaises(ValueError):
                self.evaluate(*bad)

    def test_invalid_votes(self):
        first = self.vote(1)
        for bad in (self.vote(1, identity='other'), self.vote(2, identity='test-1'), first):
            with self.assertRaises(ValueError):
                self.evaluate(first, bad)
        for slot in (0, True, 1.0, '2', 4):
            with self.assertRaises(ValueError):
                self.vote(slot)
        for label in ('yes', '', None):
            with self.assertRaises(ValueError):
                self.vote(1, label)

    def test_identity_and_signature(self):
        first = self.vote(1)
        unsigned = {key: value for key, value in first.items() if key != 'signature'}
        with self.assertRaises(ValueError):
            review.grade(self.plan, [first])
        for invalid in (unsigned, dict(first, signature='unknown'), dict(first, source='extra')):
            with self.assertRaises(ValueError):
                self.evaluate(invalid)
        for identity in (True, 'different', None):
            with self.assertRaises(ValueError):
                review.grade(self.plan, [first], lambda payload, signature: identity)
        rewritten = review.make_receipt(self.plan, self.handle, 1, 'test-1', 'miss', 'Próba.')
        with self.assertRaises(ValueError):
            self.evaluate(dict(rewritten, signature=first['signature']))

    def test_binding(self):
        first = self.vote(1)
        for field in (*review.RECEIPT_FIELDS, 'receipt_sha256'):
            with self.assertRaises(ValueError):
                self.evaluate({**first, field: 'changed'})
        for field in ('case_id', 'answer_ids', 'packet', 'blind_id'):
            altered = copy.deepcopy(self.plan)
            altered['entries'][0][field] = 'changed'
            with self.assertRaises(ValueError):
                review.grade(altered, [], self.mock_verify)
        with self.assertRaises(ValueError):
            review.grade(review.prepare([self.row], self.freeze), [first], self.mock_verify)


if __name__ == '__main__':
    unittest.main(verbosity=2)
