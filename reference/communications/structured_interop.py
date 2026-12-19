"""Disposable process pairs for C4.6. Public synthetic fixtures only."""
from contextlib import contextmanager, ExitStack
from dataclasses import asdict, dataclass
from functools import partial
import json
from os import getpid
from struct import Struct

from reference.communications.interop import _LocalPeer, _partition, _snapshot, ProcessPeer, public_fixture
from reference.communications.message import (Context, Field, MessageDecision, Metadata, Presentation,
                                              ProfileError, _after_core, _context_material, _usable_interval,
                                              decode_message, encode_message)

# Trusted test IPC only. Neither the wire record nor its tag input contains
# the receiver's local permission, clock availability or interval endpoints.
_LOCAL = Struct('>??QQ')


class _BoundPeer(_LocalPeer):
    def __init__(self, context_id, direction, pools, *, profile):
        super().__init__(context_id, direction, pools)
        self._binding = self._store.inbound, profile
        self._decodes = 0
        self._last_decode = None

    def _decode(self, payload):
        self._decodes += 1
        self._last_decode = getpid(), self._store.snapshot
        return decode_message(payload)

    def receive(self, request):
        permit, known, lo, hi = _LOCAL.unpack_from(request)
        decision = super().receive(request[_LOCAL.size:])
        return _after_core(decision, self._store, *self._binding, (lo, hi) if known else None,
                           permit, self._decode)

    def state(self):
        state = super().state()
        state['decodes'] = self._decodes
        if self._last_decode is not None:
            pid, snapshot = self._last_decode
            state['decoder_pid'] = pid
            state['at_decode'] = asdict(snapshot)
        return state


@dataclass(frozen=True, init=False)
class StructuredPeer:
    """Local test control. The raw core Decision never leaves the receiver."""
    profile: str
    _channel: ProcessPeer

    def __init__(self, context, direction, pools):
        factory = partial(_BoundPeer, profile=context.profile)
        object.__setattr__(self, 'profile', context.profile)
        object.__setattr__(self, '_channel', ProcessPeer(context.context_id, direction, pools,
                                                         _peer_factory=factory))

    def send(self, message: str | tuple[Field, ...]) -> bytes:
        if self.profile == 'text/1' and type(message) is str:
            return self._channel.send(message)
        if self.profile == 'message/1':
            return self._channel.send(encode_message(message).decode('utf-8'))
        raise ProfileError('message does not match provisioned profile')

    def retry(self):
        return self._channel.retry()

    def receive(self, record: bytes, *, trusted_interval=None, permit_action=False) -> MessageDecision:
        if type(record) is not bytes:
            raise ValueError('expected immutable encoded bytes')
        interval = _usable_interval(trusted_interval)
        local = _LOCAL.pack(permit_action is True, interval is not None, *(interval or (0, 0)))
        result = json.loads(self._channel._request(b'r' + local + record))
        presentation = result['presentation']
        if presentation is not None:
            metadata = presentation['metadata']
            if metadata is not None:
                presentation['metadata'] = Metadata(**metadata)
            result['presentation'] = Presentation(**presentation)
        return MessageDecision(**result)

    def state(self):
        return self._channel.state()

    def decode_trace(self):
        """Read-only diagnostic of count, interpreter PID and commitment at latest parser entry."""
        state = json.loads(self._channel._request(b'i'))
        return (state['decodes'], state.get('decoder_pid'),
                _snapshot(state['at_decode']) if state['decodes'] else None)


@dataclass(frozen=True)
class StructuredPair:
    context_id: bytes
    profile: str
    a: StructuredPeer
    b: StructuredPeer


@contextmanager
def structured_pairs(contexts: tuple[Context, ...], material: bytes):
    """One provisioning event with disjoint material and two fresh children per binding."""
    pairs = []
    with ExitStack() as stack:
        for context, chunk in _context_material(contexts, material):
            _, pools = _partition(context.context_id, chunk, context.data_bytes, context.slots, context.attempts)
            a = StructuredPeer(context, 0, pools)
            stack.callback(a._channel.close)
            b = StructuredPeer(context, 1, pools)
            stack.callback(b._channel.close)
            pairs.append(StructuredPair(context.context_id, context.profile, a, b))
        yield tuple(pairs)


def example():
    context = Context(bytes(range(16)), 'message/1', (256, 32), (4, 1), (5, 1))
    material = public_fixture(context.data_bytes, context.slots, b'C4.6')
    fields = (Field(1, '!', 'Hi ✓'), Field(4, '!', '90'), Field(5, '!', 'device'))
    with structured_pairs((context,), material) as (pair,):
        a, b = pair.a, pair.b
        for interval in ((90, 90), (91, 91), (90, 91)):
            result = b.receive(a.send(fields), trusted_interval=interval, permit_action=True)
            print(interval, result.presentation.metadata.validity, 'eligible', result.action_eligible)
        # The lower-level peer deliberately authors a nonconforming payload.
        bad = a._channel.send(encode_message(fields).decode() + '8 ! 1\nx\n')
        altered = bad[:-1] + bytes([bad[-1] ^ 1])
        for raw in (altered, bad, a.retry()):
            result = b.receive(raw, trusted_interval=(90, 90), permit_action=True)
            print(result.reason, 'attempts left', result.remaining, 'decodes', b.decode_trace()[0])
        print('receiver child decoded', b.decode_trace()[1] == b.state()[0] != getpid())
        print('outbound', a.state()[1], 'auth bytes', a.state()[1].auth_bytes)
        print('inbound', b.state()[2])


if __name__ == '__main__':
    print('Synthetic reference tags and asserted decision times. No action or durable storage.')
    example()
