from collections import Counter
from dataclasses import replace
import unittest

from experiments.authentication.receiver import Inbound, Receiver
from experiments.communications.codec import Frame, HEADER, decode, encode


def synthetic_frame(message, pad):
    if len(message) != len(pad):
        raise ValueError('pad length must match message')
    ciphertext = bytes(m ^ k for m, k in zip(message, pad))
    return Frame(0, bytes(range(16)), 0, 0, ciphertext, bytes(16))


def observe_trial(message, pad):
    frame = synthetic_frame(message, pad)
    emitted = encode(frame)
    altered = encode(replace(frame, ciphertext=bytes([frame.ciphertext[0] ^ 1]) + frame.ciphertext[1:]))
    original = decode(emitted)
    comparisons = []

    def verify(data, tag):
        verdict = (data, tag) == (original.tag_input, original.frame.tag)
        comparisons.append(verdict)
        return verdict

    def decrypt(candidate):
        return bytes(c ^ k for c, k in zip(candidate.ciphertext, pad))

    inbound = Inbound(frame.context_id, frame.direction, 'A', slots=1,
                      data_bytes=len(pad), records=1, attempts=2)
    receiver = Receiver(inbound, verify, decrypt)
    observation = [(0, 'emit', emitted, None)]
    local = []
    for tick, wire in enumerate((altered, emitted, emitted), 1):
        start = len(comparisons)
        local.append(receiver.receive(wire))
        feedback = tuple(comparisons[start:])
        observation.append((tick, 'deliver', wire, feedback or None))
    return tuple(observation), tuple(local)


class TranscriptTests(unittest.TestCase):
    def test_equal_length_trial_distributions(self):
        distributions = []
        for message in (b'A', b'B'):
            observations = Counter()
            for key in range(256):
                observed, local = observe_trial(message, bytes([key]))
                self.assertEqual([item[3] for item in observed], [None, (False,), (True,), None])
                self.assertEqual([item.reason for item in local], ['invalid tag', 'accepted', 'replay'])
                self.assertEqual([item.display for item in local], [None, ('A', message.decode()), None])
                self.assertEqual(observed[0][2], observed[2][2])
                self.assertEqual(observed[2][2], observed[3][2])
                self.assertNotEqual(observed[0][2], observed[1][2])
                observations[observed] += 1
            self.assertEqual(len(observations), 256)
            self.assertEqual(set(observations.values()), {1})
            distributions.append(observations)
        self.assertEqual(distributions[0], distributions[1])

    def test_length_discloses_unequal_length_messages(self):
        for message, wire_length in ((b'A', 54), (b'BB', 55)):
            for pad_byte in range(256):
                wire = encode(synthetic_frame(message, bytes([pad_byte]) * len(message)))
                self.assertEqual(len(wire), wire_length)
                self.assertEqual(HEADER.unpack_from(wire)[-1], len(message))
                self.assertEqual(len(decode(wire).frame.ciphertext), len(message))
