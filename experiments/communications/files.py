"""C3.1 disposable binary/1 peers. Only for synthetic, in-memory experiments."""
from base64 import b64decode, b64encode
from contextlib import contextmanager, ExitStack
from dataclasses import dataclass
from functools import partial
import json
import re

from reference.communications.interop import _LocalPeer, _partition, ProcessPeer, public_fixture
from reference.communications.message import Context


CHUNK = 3024
CANCEL = 0xffffffff
_HEADER = re.compile(r'OTP-BIN/1 ([DC]) ([0-9a-f]{16}) ([0-9a-f]{16}) ([0-9a-f]{8}) ([0-9a-f]{8})\n')


@dataclass(frozen=True)
class Limits:
    object_bytes: int = 1 << 20
    staged_bytes: int = 1 << 20
    pending: int = 8
    ids: int = 256

    def __post_init__(self):
        if any(type(n) is not int or n < 0 for n in vars(self).values()) or self.object_bytes > CHUNK * CANCEL:
            raise ValueError('invalid binary receiver limits')


def chunks(length):
    if type(length) is not int or not 0 <= length <= CHUNK * CANCEL:
        raise ValueError('invalid object length')
    return max(1, (length + CHUNK - 1) // CHUNK)


def _parse(text):
    header = _HEADER.fullmatch(text[:64])
    if not header:
        raise ValueError('invalid header')
    key, length, count, index = (int(s, 16) for s in header.groups()[1:])
    if count != chunks(length):
        raise ValueError('wrong count')
    body = text[64:]
    if header[1] == 'C':
        if index != CANCEL or body:
            raise ValueError('invalid cancellation')
        return key, length, index, None
    if index >= count:
        raise ValueError('invalid chunk index')
    data = b64decode(body, validate=True)
    if len(data) != min(CHUNK, length - index * CHUNK) or b64encode(data).decode('ascii') != body:
        raise ValueError('wrong length or noncanonical encoding')
    return key, length, index, data


@dataclass(frozen=True)
class Delivery:
    reason: str
    remaining: int
    object_id: int | None = None
    content: bytes | None = None


@dataclass(frozen=True)
class _Reply:
    reason: str
    remaining: int
    object_id: int | None = None
    content_hex: str | None = None


class _Receiver(_LocalPeer):
    def __init__(self, context_id, direction, pools, *, limits):
        super().__init__(context_id, direction, pools)
        self.limits = limits
        self.pending = {}
        self.terminal = set()
        self.staged = self.parses = 0

    def send(self, data):
        if not self._store.trusted:
            raise ValueError('halted')
        return super().send(data)

    def retry(self):
        if not self._store.trusted:
            raise ValueError('halted')
        return super().retry()

    def state(self):
        return dict(super().state(), parses=self.parses, staged=self.staged,
                    pending=len(self.pending), terminal=len(self.terminal))

    def receive(self, raw):
        decision = super().receive(raw)
        if decision.reason != 'accepted':
            return _Reply(decision.reason, decision.remaining)
        self.parses += 1
        try:
            key, length, index, data = _parse(decision.display[1])
        except ValueError:
            return _Reply('profile refused', decision.remaining)

        def reply(reason, content=None):
            return _Reply(reason, decision.remaining, key, content)

        def finish(reason, content=None):
            if key in self.pending:
                _, parts = self.pending.pop(key)
                self.staged -= sum(map(len, parts.values()))
            self.terminal.add(key)
            return reply(reason, content)

        if key in self.terminal:
            return reply('terminal')
        if key not in self.pending and len(self.pending) + len(self.terminal) >= self.limits.ids:
            self._store.trusted = False
            return reply('halted')
        previous, parts = self.pending.get(key, (length, {}))
        if previous != length:
            return finish('conflict')
        if index == CANCEL:
            return finish('cancelled')
        if index in parts:
            return reply('duplicate') if data == parts[index] else finish('conflict')
        if (length > min(self.limits.object_bytes, self.limits.staged_bytes)
                or (key not in self.pending and len(self.pending) >= self.limits.pending)):
            return finish('capacity')
        self.pending[key] = length, parts
        if self.staged + len(data) > self.limits.staged_bytes:
            return reply('capacity')
        parts[index] = data
        self.staged += len(data)
        if len(parts) != chunks(length):
            return reply('pending')
        content = b''.join(parts[i] for i in range(len(parts)))
        if len(content) != length:
            return finish('conflict')
        return finish('complete', content.hex())


class FilePeer:
    """Trusted serial driver with one immutable outbound source at a time."""
    def __init__(self, channel, limit):
        self._channel = channel
        self._limit = limit
        self._id = -1
        self._source = None

    def start(self, data):
        if type(data) is not bytes or len(data) > self._limit or self._id == 2**64 - 1:
            raise ValueError('invalid source or exhausted ID space')
        self._id += 1
        self._source = data
        return self._id

    def _record(self, kind, index):
        if self._source is None:
            raise ValueError('no active object')
        length = len(self._source)
        count = chunks(length)
        if kind == 'D' and (type(index) is not int or not 0 <= index < count):
            raise ValueError('invalid chunk index')
        header = f'OTP-BIN/1 {kind} {self._id:016x} {length:016x} {count:08x} {index:08x}\n'
        body = self._source[index * CHUNK:(index + 1) * CHUNK] if kind == 'D' else b''
        return self._channel.send(header + b64encode(body).decode('ascii'))

    def send(self, index):
        return self._record('D', index)

    def cancel(self):
        raw = self._record('C', CANCEL)
        self._source = None
        return raw

    def retry(self):
        return self._channel.retry()

    def receive(self, raw):
        if type(raw) is not bytes:
            raise ValueError('expected immutable record')
        r = json.loads(self._channel._request(b'r' + raw))
        data = r['content_hex']
        return Delivery(r['reason'], r['remaining'], r['object_id'], None if data is None else bytes.fromhex(data))

    def state(self):
        return self._channel.state()

    def assembly(self):
        info = json.loads(self._channel._request(b'i'))
        return {key: info[key] for key in ('parses', 'pending', 'staged', 'terminal')}


@contextmanager
def file_pair(context, material, *, limits=Limits()):
    if (type(context) is not Context or type(context.profile) is not str or context.profile != 'binary/1'
            or type(limits) is not Limits):
        raise ValueError('expected provisioned binary/1 and local limits')
    _, pools = _partition(context.context_id, material, context.data_bytes, context.slots, context.attempts)
    with ExitStack() as stack:
        peers = []
        for direction in (0, 1):
            channel = ProcessPeer(context.context_id, direction, pools, _peer_factory=partial(_Receiver, limits=limits))
            stack.callback(channel.close)
            peers.append(FilePeer(channel, limits.object_bytes))
        yield tuple(peers)


if __name__ == '__main__':
    context = Context(bytes(range(16)), 'binary/1', (4164, 0), (2, 0), (2, 0))
    material = public_fixture(context.data_bytes, context.slots, b'C3.1 demo')
    with file_pair(context, material) as (a, b):
        data = bytes(range(256)) * 11 + bytes(range(209))
        a.start(data)
        first, last = a.send(0), a.send(1)
        print('tail first', b.receive(last), 'saved retry', b.receive(a.retry()))
        result = b.receive(first)
        print(result.reason, len(result.content), 'match', result.content == data)
        print('wire including retry', len(first) + 2 * len(last), 'outbound', a.state()[1],
              'auth bytes', a.state()[1].auth_bytes, 'inbound', b.state()[2])
