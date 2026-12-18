import json
import unittest
from itertools import combinations
from pathlib import Path

from experiments.authentication.receiver import Decision, Inbound, Receiver
from experiments.communications.codec import Frame, TAG_SIZE, encode

PATH = Path(__file__).resolve().parents[1] / 'workloads/messages.json'
PROFILES = json.loads(PATH.read_text(encoding='utf-8'))['scenarios']


def cycle_messages(profile):
    dist, senders = profile['distribution'], profile['senders']
    events = sorted((block['start_seconds'] + i * block['spacing_seconds'], rank, block['payload_bytes'])
                    for block in (profile['routine'], profile['burst'])
                    for i in range(block['count_per_sender']) for rank in range(len(senders)))
    messages = {sender: [] for sender in senders}
    for day in range(dist['idle_days'], dist['next_refill_day']):
        first = (day - dist['idle_days']) * len(events)
        for number, (_, rank, size) in enumerate(events, first):
            messages[senders[rank]].append(str(number).ljust(size, '.'))
    return messages


def domains(profile, attempts):
    limits = profile['rejection_limits']
    slots = limits['max_auth_slots_per_direction']
    for index, pair in enumerate(combinations(profile['participants'], 2)):
        for direction, sender in enumerate(pair):
            if sender in profile['senders']:
                inbound = Inbound(index.to_bytes(16, 'big'), direction, sender, slots,
                                  limits['max_data_bytes_per_direction'], records=slots, attempts=attempts)
                yield sender, pair[1 - direction], inbound


def trial(inbound, messages):
    texts, records = {}, []
    offset = 0
    for sequence, text in enumerate(messages):
        data = text.encode('utf-8')
        frame = Frame(inbound.direction, inbound.context_id, sequence, offset, bytes(len(data)), bytes(TAG_SIZE))
        texts[frame] = data
        records.append(encode(frame))
        offset += len(data)
    verdicts = {(raw[:-TAG_SIZE], raw[-TAG_SIZE:]) for raw in records}
    return Receiver(inbound, lambda data, tag: (data, tag) in verdicts, texts.__getitem__), records


class ProfileReceiverTests(unittest.TestCase):
    def test_complete_cycles(self):
        self.assertCountEqual([p['id'] for p in PROFILES], ['personal', 'small_rd_team', 'emergency'])
        for profile in PROFILES:
            messages = cycle_messages(profile)
            days, daily = profile['distribution']['active_days'], profile['active_day']
            self.assertGreater(days, 0)
            count = daily['authored_messages'] * days // len(messages)
            self.assertGreater(count, 0)
            payload = daily['authored_payload_bytes'] * days // len(messages)
            routes = list(domains(profile, attempts=count))
            participants = profile['participants']
            self.assertCountEqual([(s, r) for s, r, _ in routes],
                                  [(s, r) for s in profile['senders'] for r in participants if s != r])
            self.assertEqual(len({(d.context_id, d.direction) for _, _, d in routes}), len(routes))
            pairs = {}
            for sender, recipient, inbound in routes:
                pair = frozenset((sender, recipient))
                self.assertEqual(pairs.setdefault(pair, inbound.context_id), inbound.context_id)
                self.assertEqual(inbound.direction, int(participants.index(sender) > participants.index(recipient)))
            self.assertEqual(len(set(pairs.values())), len(pairs))
            frames = frame_bytes = pairwise = 0
            for sender, recipient, inbound in routes:
                with self.subTest(profile=profile['id'], sender=sender, recipient=recipient):
                    texts = messages[sender]
                    receiver, records = trial(inbound, texts)
                    expected, offset = {}, 0
                    for seq, (raw, text) in enumerate(zip(records, texts, strict=True)):
                        result = receiver.receive(raw)
                        self.assertEqual(result, Decision('accepted', count - seq - 1, (sender, text)))
                        end = offset + len(text.encode('utf-8'))
                        expected[seq] = (offset, end)
                        offset = end
                        frame_bytes += len(raw)
                    self.assertEqual(receiver.spent, expected)
                    self.assertEqual((len(receiver.spent), offset), (count, payload))
                    self.assertEqual(receiver.remaining, inbound.attempts - count)
                    frames += len(receiver.spent)
                    pairwise += offset
            self.assertEqual(frames, daily['frames'] * days)
            self.assertEqual(pairwise, daily['pairwise_payload_bytes'] * days)
            self.assertEqual(frame_bytes, daily['frame_bytes'] * days)

    def test_first_emergency_display_age(self):
        profile = next(p for p in PROFILES if p['id'] == 'emergency')
        deadline, limits = profile['deadline_seconds'], profile['rejection_limits']
        sender, _, inbound = next(domains(profile, attempts=4))
        texts = cycle_messages(profile)[sender]
        _, records = trial(inbound, texts)
        spacing = profile['burst']['spacing_seconds']
        size = profile['burst']['payload_bytes']

        def exceeded_limits(decision, generated, arrival):
            first_display = arrival - generated if decision.display is not None else None
            misses = int(first_display is None or first_display > deadline)
            stale = int(first_display is not None and first_display > deadline)
            return misses > limits['max_deadline_misses'], stale > limits['max_stale_displays']

        cases = [(deadline, False, (False, False)), (deadline + 1, False, (True, True)),
                 (deadline, True, (True, False))]
        for age, expired, expected in cases:
            with self.subTest(age=age, expired=expired):
                receiver, _ = trial(inbound, texts)
                spent = {}
                for seq in (1, 2):
                    generated = seq * spacing
                    self.assertLess(generated, age)
                    result = receiver.receive(records[seq])
                    self.assertEqual(result, Decision('accepted', 4 - seq, (sender, texts[seq])))
                    self.assertEqual(exceeded_limits(result, generated, generated), (False, False))
                    spent[seq] = (seq * size, (seq + 1) * size)
                self.assertEqual(receiver.spent, spent)
                receiver.expired = expired
                decision = receiver.receive(records[0])
                self.assertEqual(exceeded_limits(decision, 0, age), expected)
                if expired:
                    self.assertEqual(decision, Decision('expired', 2))
                    self.assertEqual(receiver.remaining, 2)
                else:
                    self.assertEqual(decision, Decision('accepted', 1, (sender, texts[0])))
                    self.assertEqual(receiver.receive(records[0]), Decision('replay', 1))
                    self.assertEqual(receiver.remaining, 1)
                    spent[0] = (0, size)
                self.assertEqual(receiver.spent, spent)

    def test_one_bad_tag_blocks_emergency_follow_up(self):
        profile = next(p for p in PROFILES if p['id'] == 'emergency')
        sender, _, inbound = next(domains(profile, attempts=4))
        texts = cycle_messages(profile)[sender]
        receiver, records = trial(inbound, texts)
        bad = records[0][:-1] + b'\x01'
        self.assertEqual(receiver.receive(bad), Decision('invalid tag', 3))
        self.assertEqual(receiver.spent, {})
        for seq in range(3):
            self.assertEqual(receiver.receive(records[seq]), Decision('accepted', 2 - seq, (sender, texts[seq])))
        self.assertEqual(receiver.receive(records[3]), Decision('exhausted', 0))
        self.assertEqual(receiver.spent, {0: (0, 120), 1: (120, 240), 2: (240, 360)})

        _, _, extra = next(domains(profile, attempts=5))
        control, _ = trial(extra, texts)
        self.assertEqual(control.receive(bad), Decision('invalid tag', 4))
        for seq, raw in enumerate(records):
            self.assertEqual(control.receive(raw), Decision('accepted', 3 - seq, (sender, texts[seq])))
