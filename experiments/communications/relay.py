"""Offline C2.2 experiment: a byte-only relay, with separate local scoring."""
import hashlib
import heapq
import json
from dataclasses import dataclass
from pathlib import Path

from experiments.authentication.receiver import Decision
from experiments.communications.codec import decode
from reference.communications.exchange import AUTH_SLOT_BYTES, SyntheticPair, Usage


@dataclass(frozen=True)
class Transit:
    at: int
    ingress: int
    record: bytes


class Relay:
    """Store opaque records; zero, one or many scheduled releases per ingress."""

    def __init__(self):
        self._incoming = []
        self._outgoing = []
        self._pending = []
        self._closed_through = -1

    @property
    def incoming(self) -> tuple[Transit, ...]:
        return tuple(self._incoming)

    @property
    def outgoing(self) -> tuple[Transit, ...]:
        return tuple(self._outgoing)

    def ingest(self, at: int, record: bytes, release_times: tuple[int, ...]):
        if (type(at) is not int or at < 0 or at <= self._closed_through
                or (self._incoming and at < self._incoming[-1].at)):
            raise ValueError('ingress time must be chronological and not already closed')
        if type(record) is not bytes or type(release_times) is not tuple:
            raise ValueError('expected immutable bytes and a tuple of release times')
        if any(type(t) is not int or t < at for t in release_times):
            raise ValueError('cannot release before ingress')
        index = len(self._incoming)
        self._incoming.append(Transit(at, index, record))
        for copy, t in enumerate(release_times):
            heapq.heappush(self._pending, (t, index, copy, record))

    def release_through(self, at: int) -> tuple[Transit, ...]:
        if type(at) is not int or at < 0 or at < self._closed_through:
            raise ValueError('release clock cannot go backwards')
        self._closed_through = at
        released = []
        while self._pending and self._pending[0][0] <= at:
            time, index, _, record = heapq.heappop(self._pending)
            released.append(Transit(time, index, record))
        self._outgoing.extend(released)
        return tuple(released)


@dataclass(frozen=True)
class LocalDelivery:
    transit: Transit
    decision: Decision


@dataclass(frozen=True)
class Result:
    # Only incoming/outgoing are relay observations; remaining fields are
    # experiment-harness or endpoint-local observations, never relay inputs.
    incoming: tuple[Transit, ...]
    outgoing: tuple[Transit, ...]
    local: tuple[LocalDelivery, ...]
    first_display_ages: tuple[int | None, ...]
    misses: int
    stale: int
    usage: Usage
    attempts_left: int


def profile_first_day(name):
    path = Path(__file__).resolve().parents[2] / 'workloads/messages.json'
    profiles = json.loads(path.read_text(encoding='utf-8'))['scenarios']
    profile = next(p for p in profiles if p['id'] == name)
    # Exactly B2.1's first active day numbering, sorted by time and sender.
    events = sorted((p['start_seconds'] + i * p['spacing_seconds'], rank, p['payload_bytes'])
                    for p in (profile['routine'], profile['burst'])
                    for i in range(p['count_per_sender'])
                    for rank in range(len(profile['senders'])))
    first_sender = [(at, str(n).ljust(size, '.'))
                    for n, (at, rank, size) in enumerate(events) if rank == 0]
    return profile, first_sender


def run_trial(profile, messages, release_times, *, attempts, context):
    """One selected A-to-B link; release equals arrival in the simulator."""
    if len(messages) != len(release_times):
        raise ValueError('one schedule per offered message')
    limits = profile['rejection_limits']
    data = limits['max_data_bytes_per_direction']
    slots = limits['max_auth_slots_per_direction']
    # PUBLIC deterministic fixture, NOT entropy or a pad generator for use.
    material = hashlib.shake_256(b'C2.2 synthetic fixture ' + context).digest(
        data + slots * AUTH_SLOT_BYTES)
    pair = SyntheticPair(context, material, data_bytes=(data, 0),
                         slots=(slots, 0), attempts=(attempts, 0))
    relay = Relay()
    local = []

    def deliver(until):
        for transit in relay.release_through(until):
            # No decision returns to the relay. Simulate immediate local
            # presentation only when the committed Decision contains text.
            local.append(LocalDelivery(transit, pair.b.receive(transit.record)))

    for (at, message), times in zip(messages, release_times, strict=True):
        if at:
            deliver(at - 1)
        raw = pair.a.send(message)
        relay.ingest(at, raw, times)
    deadline = profile['deadline_seconds']
    horizon = max([at + deadline for at, _ in messages]
                  + [t for times in release_times for t in times], default=0)
    deliver(horizon)

    ages = [None] * len(messages)
    for arrival in local:
        index = arrival.transit.ingress
        if arrival.decision.display is not None:
            if ages[index] is not None:
                raise AssertionError('unexpected repeated display of one frame')
            ages[index] = arrival.transit.at - messages[index][0]
    misses = sum(age is None or age > deadline for age in ages)
    stale = sum(age is not None and age > deadline for age in ages)
    return Result(relay.incoming, relay.outgoing, tuple(local), tuple(ages),
                  misses, stale, pair.a.usage, pair.b.receive_state.remaining)


def personal_trial(disrupted=False):
    profile, first = profile_first_day('personal')
    messages = first[:4]
    a, b, c, d = (at for at, _ in messages)
    schedule = (((a + profile['deadline_seconds'] + 1,), (b, b + 2), (), (d,))
                if disrupted else ((a,), (b,), (c,), (d,)))
    return run_trial(profile, messages, schedule, attempts=4, context=bytes(16))


def emergency_trial(*, late=False):
    profile, messages = profile_first_day('emergency')
    deadline = profile['deadline_seconds']
    a, b, c, d = (at for at, _ in messages)
    first = a + deadline + int(late)
    schedule = ((first, first + 1), (b,), (c,), (d,))
    return run_trial(profile, messages, schedule, attempts=4, context=bytes([1]) * 16)


def report(label, result, *, show_hex=False):
    print(f'\n{label} (relay-observable events; seconds from first active day start)')
    for source, events in (('ingress', result.incoming), ('release', result.outgoing)):
        for event in events:
            frame = decode(event.record).frame
            fingerprint = hashlib.sha256(event.record).hexdigest()[:16]
            print(f'{source:7} {event.at:5} s seq={frame.sequence} off={frame.offset}'
                  f' ctx={frame.context_id.hex()} dir={frame.direction}'
                  f' N={len(frame.ciphertext)} wire={len(event.record)} sha256[:16]={fingerprint}')
            if show_hex:
                print(event.record.hex())
    original = sum(len(e.record) for e in result.incoming)
    forwarded = sum(len(e.record) for e in result.outgoing)
    identical = all(e.record == result.incoming[e.ingress].record for e in result.outgoing)
    print(f'wire bytes {original} -> {forwarded}; releases exactly match ingress: {identical}')
    print('observer/endpoint ONLY (not replies):')
    print([(e.transit.at, e.transit.ingress, e.decision.reason) for e in result.local])
    print(f'first display ages {result.first_display_ages}; misses={result.misses}; stale={result.stale}')
    print(f'fresh payload bytes={result.usage.data_bytes}; slots={result.usage.slots};'
          f' attempts left={result.attempts_left}')


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hex', action='store_true', help='print complete synthetic wire records')
    args = parser.parse_args()
    for label, trial in (('personal direct control', personal_trial()),
                         ('personal disrupted', personal_trial(True)),
                         ('emergency at deadline', emergency_trial()),
                         ('emergency late', emergency_trial(late=True))):
        report(label, trial, show_hex=args.hex)
