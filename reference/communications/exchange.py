"""Synthetic, in-process v1 exchange; never use as a cryptographic product."""
from dataclasses import dataclass
from enum import Enum

from allocation import Exhausted
from experiments.authentication.receiver import Decision, Inbound
from experiments.authentication.restart import Fault, RestartableReceiver, Snapshot, Store
from experiments.communications.codec import Frame, MAX_PAYLOAD, TAG_SIZE, U64_LIMIT, encode

AUTH_SLOT_BYTES = 4165  # illustrative A1.2 accounting, not a tag implementation
DUMMY_TAG = bytes(TAG_SIZE)


def xor_bytes(left: bytes, right: bytes) -> bytes:
    if type(left) is not bytes or type(right) is not bytes or len(left) != len(right):
        raise ValueError('XOR requires equally sized byte strings')
    return bytes(a ^ b for a, b in zip(left, right))


@dataclass(frozen=True)
class Partition:
    data: tuple[int, int]
    authentication: tuple[int, int]


@dataclass(frozen=True)
class Usage:
    data_bytes: int = 0
    slots: int = 0

    @property
    def auth_bytes(self):
        return self.slots * AUTH_SLOT_BYTES


class SendFault(Enum):
    ABANDON = 'after reserve, before first output'
    LOSE_REPLY = 'after first output, before receipt'


class OpaqueWire:
    """Only immutable records cross this modeled transport boundary."""

    def __init__(self):
        self._records: list[bytes] = []

    @property
    def records(self):
        return tuple(self._records)

    def publish(self, record: bytes):
        if type(record) is not bytes:
            raise ValueError('wire accepts only immutable bytes')
        self._records.append(record)


class _ReleaseOracle:
    """Trusted synthetic authentication fixture, NOT a hash/tag algorithm."""

    def __init__(self):
        self._first_releases: set[bytes] = set()

    def verify(self, tag_input: bytes, tag: bytes) -> bool:
        return tag_input + tag in self._first_releases

    def emit_first(self, wire: OpaqueWire, record: bytes):
        # One modeled serialized first-output event. The wire cannot enroll a
        # candidate; the verifier never consults its mutable transport history.
        wire.publish(record)
        self._first_releases.add(record)


class _Sender:
    def __init__(self, context_id, direction, data_pad, slots, oracle, wire):
        self._context_id = context_id
        self._direction = direction
        self._data_pad = data_pad
        self._slots = slots
        self._oracle = oracle
        self._wire = wire
        self.usage = Usage()
        self._saved = None

    def send(self, text: str, fault: SendFault | None = None) -> bytes:
        if type(text) is not str:
            raise ValueError('v1 accepts text only')
        if fault is not None and not isinstance(fault, SendFault):
            raise ValueError('unknown send fault')
        try:
            data = text.encode('utf-8', errors='strict')
        except UnicodeEncodeError as exc:
            raise ValueError('v1 accepts strict UTF-8 only') from exc
        if not 1 <= len(data) <= MAX_PAYLOAD:
            raise ValueError('v1 protected payload length out of bounds')
        start, slot = self.usage.data_bytes, self.usage.slots
        end = start + len(data)
        if end > len(self._data_pad) or slot >= self._slots:
            raise Exhausted('data or authentication pool exhausted')
        # Advance BOTH cursors before making anything visible. No pending
        # reservation or reusable permission leaves the protected sender.
        self.usage = Usage(end, slot + 1)
        self._saved = None
        if fault is SendFault.ABANDON:
            raise TimeoutError('no receipt')
        frame = Frame(self._direction, self._context_id, slot, start,
                      xor_bytes(data, self._data_pad[start:end]), DUMMY_TAG)
        record = encode(frame)
        self._oracle.emit_first(self._wire, record)
        self._saved = record
        if fault is SendFault.LOSE_REPLY:
            raise TimeoutError('no receipt')
        return record

    def retry(self) -> bytes:
        if self._saved is None:
            raise ValueError('no saved frame')
        self._wire.publish(self._saved)
        return self._saved

    def restart(self):
        # Only the local saved packet is lost; the protected ledger survives.
        self._saved = None


class _Receiver:
    def __init__(self, inbound: Inbound, data_pad: bytes, oracle: _ReleaseOracle):
        self.store = Store.fresh(inbound)
        self._data_pad = data_pad
        self._oracle = oracle

    def _plaintext(self, frame: Frame) -> bytes:
        end = frame.offset + len(frame.ciphertext)
        return xor_bytes(frame.ciphertext, self._data_pad[frame.offset:end])

    def receive(self, record: bytes, fault: Fault | None = None) -> Decision:
        # A2.2's display callback is deliberately non-presenting here. The
        # returned Decision is the local handoff AFTER commit and UTF-8 check.
        return RestartableReceiver(self.store, self._oracle.verify, self._plaintext,
                                   lambda _: None).receive(record, fault)


@dataclass(frozen=True)
class Endpoint:
    """Local handle; copying a handle is not copying its protected state."""
    _sender: _Sender
    _receiver: _Receiver

    def __copy__(self):
        return self

    def __deepcopy__(self, memo):
        return self

    @property
    def usage(self) -> Usage:
        return self._sender.usage

    @property
    def receive_state(self) -> Snapshot:
        return self._receiver.store.snapshot

    def send(self, text: str, *, fault: SendFault | None = None) -> bytes:
        return self._sender.send(text, fault)

    def retry(self) -> bytes:
        return self._sender.retry()

    def restart_sender(self):
        self._sender.restart()

    def receive(self, record: bytes, *, fault: Fault | None = None) -> Decision:
        return self._receiver.receive(record, fault)


def _validate_counts(counts):
    if (type(counts) is not tuple or len(counts) != 2 or
            any(type(n) is not int or not 0 <= n <= U64_LIMIT for n in counts)):
        raise ValueError('expected two nonnegative integer directional capacities')


class SyntheticPair:
    """One context, two paired endpoints, disjoint direction/purpose regions."""

    def __init__(self, context_id: bytes, material: bytes, *,
                 data_bytes: tuple[int, int], slots: tuple[int, int],
                 attempts: tuple[int, int]):
        if type(context_id) is not bytes or len(context_id) != 16:
            raise ValueError('expected a 16-byte context')
        if type(material) is not bytes:
            raise ValueError('expected one immutable dummy material block')
        for counts in (data_bytes, slots, attempts):
            _validate_counts(counts)
        start, parts = 0, []
        for n, s in zip(data_bytes, slots):
            data_end = start + n
            auth_end = data_end + s * AUTH_SLOT_BYTES
            parts.append(Partition((start, data_end), (data_end, auth_end)))
            start = auth_end
        if start != len(material):
            raise ValueError('material must exactly fill the four partitions')
        self.partitions = tuple(parts)
        self.wire = OpaqueWire()
        oracle = _ReleaseOracle()
        senders, receivers = [], []
        for d, part in enumerate(parts):
            data_pad = material[slice(*part.data)]
            senders.append(_Sender(context_id, d, data_pad, slots[d], oracle, self.wire))
            # Matching data-pad copy at the opposite endpoint. Auth material
            # is exclusively allocated to this direction; the oracle ignores
            # its contents. Attempts are indexed by sending direction too.
            inbound = Inbound(context_id, d, ('A', 'B')[d], slots[d], data_bytes[d],
                              slots[d], attempts[d])
            receivers.append(_Receiver(inbound, data_pad, oracle))
        self.a = Endpoint(senders[0], receivers[1])
        self.b = Endpoint(senders[1], receivers[0])


def example():
    material = (bytes.fromhex('d783e2010203') + b'A' * (AUTH_SLOT_BYTES * 2)
                + bytes.fromhex('010203040506') + b'B' * (AUTH_SLOT_BYTES * 2))
    pair = SyntheticPair(bytes(range(16)), material,
                         data_bytes=(6, 6), slots=(2, 2), attempts=(3, 3))
    for source, destination, message in ((pair.a, pair.b, 'v1!'), (pair.b, pair.a, '✓')):
        record = source.send(message)
        print('wire', record.hex())
        print('local committed decision', destination.receive(record))
        print('retry identical', source.retry() == record, 'receiver', destination.receive(record).reason)
    try:
        pair.a.send('abc', fault=SendFault.ABANDON)
    except TimeoutError as exc:
        print('abandoned', exc, pair.a.usage)
    try:
        pair.a.send('z')
    except Exhausted as exc:
        print('fresh send refused:', exc)


if __name__ == '__main__':
    print('Synthetic XOR only; trusted first-release oracle; no real authentication.')
    example()
