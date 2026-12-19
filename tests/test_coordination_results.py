import unittest

from experiments.communications.coordination import Coordinator
from experiments.communications.negotiation import Refused
from experiments.communications.relay import Relay, profile_first_day, run_trial
from reference.communications.interop import public_fixture
from reference.communications.message import Context
from reference.communications.structured_interop import structured_pairs


class CoordinationResultsTests(unittest.TestCase):
    def test_matched_emergency(self):
        for case, first, expected in (
            ('direct', (0,), (4, 0, 0, 4, 4, 4, 0)),
            ('boundary', (90, 91), (4, 0, 0, 3, 4, 3, 1)),
            ('late', (91, 92), (3, 1, 0, 3, 3, 3, 0)),
            ('uncertain', (90, 91), (4, 0, 1, 3, 3, 3, 0)),
            ('loss', (), (3, 0, 0, 3, 3, 2, 0)),
        ):
            with self.subTest(case=case):
                self.compare(case, first, expected)

    def compare(self, case, first, expected):
        timely, expired, unknown, acts, answers, on_time, late = expected
        p, messages = profile_first_day('emergency')
        base = p['distribution']['idle_days'] * 86400
        ttl = p['deadline_seconds']
        schedule = (first,) + tuple((at,) for at, _ in messages[1:])
        plain = run_trial(p, messages, schedule, attempts=4, context=bytes(16))
        self.assertEqual((plain.misses, plain.stale), (4 - timely, expired))
        data = p['rejection_limits']['max_data_bytes_per_direction']
        slots = p['rejection_limits']['max_auth_slots_per_direction']
        contexts = tuple(Context(bytes([i]) * 16, name, (data, data), (slots, slots), (4, 4))
                         for i, name in enumerate(('text/1', 'message/1'), 1))
        material = b''.join(public_fixture(c.data_bytes, c.slots, c.context_id) for c in contexts)
        with structured_pairs(contexts, material) as (old, new):
            a, b = (Coordinator(b'synthetic-pair01', role, (old, new), old.context_id, limit=4)
                    for role in ('A', 'B'))
            baseline = Relay()
            for (at, text), times in zip(messages, schedule, strict=True):
                baseline.ingest(at, old.a.send(text), times)
            horizon = messages[-1][0] + ttl + 1
            for t, local in zip(baseline.release_through(horizon), plain.local, strict=True):
                d = b.receive(old.context_id, t.record).decision
                self.assertEqual((t.ingress, t.at, d.reason, d.remaining),
                                 (local.transit.ingress, local.transit.at,
                                  local.decision.reason, local.decision.remaining))
                if local.decision.display is None:
                    self.assertIsNone(d.presentation)
                else:
                    self.assertEqual((d.presentation.content, d.presentation.metadata),
                                     (local.decision.display[1], None))
            self.assertEqual(old.a.state()[1], plain.usage)
            self.assertEqual(old.b.state()[1].slots, 0)
            proposal = a.propose(new.context_id, consent=True)
            a.confirm(b.agree(proposal, authenticated_peer='A', consent=True), authenticated_peer='B')
            forward, reverse = Relay(), Relay()
            refs = []
            for (at, text), times in zip(messages, schedule, strict=True):
                end = base + at + ttl
                ref, frame = a.ask(text, 'device', expiry=end, deadline=end)
                refs.append(ref)
                forward.ingest(at, frame, times)
            ages, labels, effects = [None] * len(messages), [], []
            for t in forward.release_through(horizon):
                i, now = t.ingress, base + t.at
                width = int(case == 'uncertain' and i == 0)
                window = (now - width, now + width)
                received = b.receive(new.context_id, t.record, trusted_interval=window)
                if ages[i] is not None:
                    self.assertEqual(received.decision.reason, 'replay')
                    continue
                self.assertEqual(received.reference, refs[i])
                message = received.decision.presentation
                self.assertEqual(message.content, messages[i][1])
                ages[i] = t.at - messages[i][0]
                labels.append(message.metadata.validity)
                if labels[-1] == 'within-validity':
                    reply = b.respond(received.reference, consent=True, trusted_interval=window)
                    release = () if case == 'loss' and i == 1 else (t.at + 1,)
                    reverse.ingest(t.at, reply, release)
                else:
                    with self.assertRaisesRegex(ValueError, 'expired|outside known response window'):
                        b.respond(received.reference, consent=True, trusted_interval=window)
                try:
                    action = b.act(received.reference, consent=True, trusted_interval=tuple(v + 1 for v in window))
                except Refused:
                    self.assertEqual(b.outcome(received.reference), 'pending')
                else:
                    self.assertTrue(action.simulated_effect)
                    effects.append(i)
            for t in reverse.release_through(horizon):
                now = base + t.at
                result = a.receive(new.context_id, t.record, trusted_interval=(now, now))
                self.assertEqual(result.event, 'matched')
            end = base + horizon
            status = [a.status(ref, trusted_interval=(end, end)).status for ref in refs]
            self.assertEqual(tuple(ages), plain.first_display_ages)
            self.assertCountEqual(labels, ['expired'] * expired + ['time-unknown'] * unknown
                                  + ['within-validity'] * (timely - unknown))
            self.assertEqual(effects, list(range(4 - acts, 4)))
            self.assertEqual(status, ['overdue, receipt unknown'] * (4 - on_time - late)
                             + ['late'] * late + ['on time'] * on_time)
            _, sent, back = new.a.state()
            _, returned, front = new.b.state()
            self.assertEqual((sent.data_bytes, sent.slots, sent.auth_bytes), (600 + 4 * 62, 4, 16660))
            self.assertEqual((returned.data_bytes, returned.slots, returned.auth_bytes),
                             (answers * 96, answers, answers * 4165))
            self.assertEqual((front.remaining, len(front.spent)), (plain.attempts_left, len(labels)))
            self.assertEqual((back.remaining, len(back.spent)), (4 - on_time - late, on_time + late))
            for events, expected_bytes in (
                (plain.incoming, 812), (baseline.incoming, 812), (forward.incoming, 1060),
                (plain.outgoing, 812 + (len(first) - 1) * 173),
                (baseline.outgoing, 812 + (len(first) - 1) * 173),
                (forward.outgoing, 1060 + (len(first) - 1) * 235),
                (reverse.incoming, answers * 149), (reverse.outgoing, (on_time + late) * 149),
            ):
                self.assertEqual(sum(len(e.record) for e in events), expected_bytes)
