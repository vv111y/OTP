"""Offline H2.1 marker observation. Only public dummy data, no host inspection."""
from dataclasses import dataclass
from hashlib import shake_256
from io import BytesIO

from experiments.communications.relay import Relay
from reference.communications.exchange import AUTH_SLOT_BYTES, SyntheticPair


def matches(marker: str, incoming, outgoing, diagnostic: bytes) -> tuple[tuple[str, int], ...]:
    if type(marker) is not str or not marker or type(diagnostic) is not bytes:
        raise ValueError('expected nonempty marker text and a captured diagnostic stream')
    needle = marker.encode('utf-8')
    hits = []
    for side, events in (('ingress', incoming), ('release', outgoing)):
        for index, event in enumerate(events):
            if needle in event.record:
                hits.append((side, index))
    if needle in diagnostic:
        hits.append(('diagnostic', diagnostic.index(needle)))
    return tuple(hits)


@dataclass(frozen=True)
class Observation:
    control_detected: bool
    records_checked: int
    marker_hits: tuple
    stale_control_hits: tuple
    decisions: tuple[str, str]

    @property
    def outcome(self):
        if self.marker_hits:
            return 'marker detected'
        if (not self.control_detected or self.stale_control_hits or self.records_checked != 4 or
                self.decisions != ('accepted', 'replay')):
            return 'inconclusive'
        return 'marker unseen in captured bytes'


def trial(suffix: int) -> Observation:
    if type(suffix) is not int or not 0 <= suffix <= 9999:
        raise ValueError('expected a four-digit trial number')
    control, marker = (f'{prefix}{suffix:04d}' for prefix in ('PINE', 'LARK'))
    with BytesIO() as log:
        prefix = b'diagnostic '
        log.write(prefix)
        log.write(control.encode())
        detected = matches(control, (), (), log.getvalue()) == (('diagnostic', len(prefix)),)

    context = b'H2.1 offline' + suffix.to_bytes(4, 'big')
    size = len(marker.encode())
    material = shake_256(b'H2.1 public dummy ' + context).digest(size + AUTH_SLOT_BYTES)
    pair = SyntheticPair(context, material, data_bytes=(size, 0), slots=(1, 0), attempts=(2, 0))
    hits, stale, decisions = [], [], []
    count = 0
    for phase in range(2):
        relay = Relay()
        raw = pair.a.send(marker) if phase == 0 else pair.a.retry()
        relay.ingest(0, raw, (1,))
        relay.release_through(1)
        if (len(relay.incoming) != 1 or len(relay.outgoing) != 1 or
                relay.incoming[0].record != raw or relay.outgoing[0].record != raw):
            raise RuntimeError('incomplete relay observation')
        with BytesIO() as log:
            log.write(f'phase={phase} bytes={len(raw)}'.encode())
            capture = relay.incoming, relay.outgoing, log.getvalue()
            hits.extend((phase, *hit) for hit in matches(marker, *capture))
            stale.extend((phase, *hit) for hit in matches(control, *capture))
        count += len(relay.incoming) + len(relay.outgoing)
        decision = pair.b.receive(relay.outgoing[0].record)
        decisions.append(decision.reason)
        if (decision.display != (None if phase else ('A', marker)) or
                decision.reason != ('replay' if phase else 'accepted') or
                pair.b.receive_state.spent != ((0, (0, size)),) or pair.b.receive_state.remaining != 1):
            raise RuntimeError('unexpected endpoint evidence')
    return Observation(detected, count, tuple(hits), tuple(stale), tuple(decisions))


if __name__ == '__main__':
    result = trial(6401)
    print(result)
    print(result.outcome)
    if result.outcome != 'marker unseen in captured bytes':
        raise SystemExit(1)
