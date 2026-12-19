"""Offline two-process XOR/tag witness; public synthetic material only."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from hashlib import shake_256
import json
from multiprocessing import get_context
from os import getpid

from allocation import Exhausted
from experiments.authentication.receiver import Decision, Inbound
from experiments.authentication.restart import RestartableReceiver, Snapshot, Store
from experiments.communications.codec import Frame, HEADER, MAX_PAYLOAD, TAG_SIZE, U64_LIMIT, encode
from reference.authentication.tags import AUTH_SLOT_BYTES, SlotMaterial, TagDomain
from reference.communications.exchange import Partition, Usage, xor_bytes


@dataclass(frozen=True)
class _Pool:
    data: bytes = field(repr=False)
    authentication: bytes = field(repr=False)
    attempts: int

    def domain(self, context_id, direction):
        return TagDomain(context_id, direction, {
            i // AUTH_SLOT_BYTES: SlotMaterial.from_packed(self.authentication[i:i + AUTH_SLOT_BYTES])
            for i in range(0, len(self.authentication), AUTH_SLOT_BYTES)
        })


def _partition(context_id, material, data_bytes, slots, attempts):
    if type(context_id) is not bytes or len(context_id) != 16 or type(material) is not bytes:
        raise ValueError('expected a context and immutable synthetic material')
    for counts in (data_bytes, slots, attempts):
        if (type(counts) is not tuple or len(counts) != 2 or
                any(type(n) is not int or not 0 <= n <= U64_LIMIT for n in counts)):
            raise ValueError('expected two nonnegative integer directional capacities')
    cursor, regions = 0, []
    for n, s in zip(data_bytes, slots):
        data_end = cursor + n
        end = data_end + s * AUTH_SLOT_BYTES
        regions.append(Partition((cursor, data_end), (data_end, end)))
        cursor = end
    if cursor != len(material):
        raise ValueError('material must exactly fill the four partitions')
    pools = tuple(_Pool(material[slice(*p.data)], material[slice(*p.authentication)], a)
                  for p, a in zip(regions, attempts))
    return tuple(regions), pools


class _LocalPeer:
    """One serialized send ledger and one receive store owned by this process."""

    def __init__(self, context_id, direction, pools):
        self._outbound, self._inbound = pools[direction], pools[1 - direction]
        self._generator = self._outbound.domain(context_id, direction)
        self._verifier = self._inbound.domain(context_id, 1 - direction)
        slots = len(self._verifier.slots)
        self._store = Store.fresh(Inbound(context_id, 1 - direction, ('A', 'B')[1 - direction],
                                         slots, len(self._inbound.data), slots, self._inbound.attempts))
        self.usage = Usage()
        self._saved = None

    def send(self, data):
        if not 1 <= len(data) <= MAX_PAYLOAD:
            raise ValueError('v1 protected payload length out of bounds')
        data.decode('utf-8', errors='strict')
        offset, seq = self.usage.data_bytes, self.usage.slots
        end = offset + len(data)
        if end > len(self._outbound.data) or seq >= len(self._generator.slots):
            raise Exhausted('data or authentication pool exhausted')
        # These are local in-memory commits, not durable reservations.
        # No fresh output or pending permission escapes before both advance.
        self.usage = Usage(end, seq + 1)
        self._saved = None
        frame = Frame(self._generator.direction, self._generator.context_id, seq, offset,
                      xor_bytes(data, self._outbound.data[offset:end]), bytes(TAG_SIZE))
        tag_input = encode(frame)[:-TAG_SIZE]
        self._saved = tag_input + self._generator.generate(tag_input)
        return self._saved

    def retry(self):
        if self._saved is None:
            raise ValueError('no saved frame')
        return self._saved

    def receive(self, record):
        def plaintext(frame):
            end = frame.offset + len(frame.ciphertext)
            return xor_bytes(frame.ciphertext, self._inbound.data[frame.offset:end])

        # No UI or protocol response. Decision is a local, post-commit handoff.
        return RestartableReceiver(self._store, self._verifier.verify, plaintext,
                                   lambda _: None).receive(record)

    def state(self):
        return {'usage': asdict(self.usage), 'receive': asdict(self._store.snapshot), 'pid': getpid()}


def _json(value):
    return json.dumps(value, ensure_ascii=True).encode('ascii')


def _worker(commands, results, context_id, direction, pools, peer_factory):
    # Trusted test-control pipes. The forwarded record is a raw byte string;
    # it is never deserialized as a Python object or fed to a release oracle.
    with commands, results:
        peer = peer_factory(context_id, direction, pools)
        while True:
            try:
                request = commands.recv_bytes()
            except EOFError:
                return
            op, payload = request[:1], request[1:]
            try:
                if op == b's':
                    reply = peer.send(payload)
                elif op == b't' and not payload:
                    reply = peer.retry()
                elif op == b'r':
                    reply = _json(asdict(peer.receive(payload)))
                elif op == b'i' and not payload:
                    reply = _json(peer.state())
                else:
                    raise ValueError('unknown local test command')
            except (ValueError, Exhausted) as exc:
                reply = (b'e' if isinstance(exc, Exhausted) else b'v') + str(exc).encode('utf-8')
            else:
                reply = b'o' + reply
            try:
                results.send_bytes(reply)
            except BrokenPipeError:
                return


def _snapshot(state):
    return Snapshot(state['remaining'], tuple((seq, tuple(span)) for seq, span in state['spent']))


class ProcessPeer:
    """Trusted, sequential test driver; not a concurrent or network API."""

    def __init__(self, context_id, direction, pools, *, _peer_factory=_LocalPeer):
        ctx = get_context('spawn')
        command_read, self._commands = ctx.Pipe(duplex=False)
        self._results, result_write = ctx.Pipe(duplex=False)
        self._process = ctx.Process(target=_worker, args=(command_read, result_write, context_id,
                                                          direction, pools, _peer_factory))
        try:
            self._process.start()
        except BaseException:
            self._commands.close()
            self._results.close()
            raise
        finally:
            command_read.close()
            result_write.close()

    def _request(self, request):
        if self._commands.closed:
            raise RuntimeError('test process is closed; do not restore or reuse its material')
        try:
            self._commands.send_bytes(request)
            if not self._results.poll(10):
                raise TimeoutError('test process produced no result')
            reply = self._results.recv_bytes()
            if reply[:1] not in (b'e', b'v', b'o'):
                raise RuntimeError('invalid test-process reply')
        except BaseException:
            # A missing or interrupted result can leave an outstanding
            # command. Never treat a queued reply as a later operation.
            self.close()
            raise
        if reply[:1] == b'e':
            raise Exhausted(reply[1:].decode('utf-8'))
        if reply[:1] == b'v':
            raise ValueError(reply[1:].decode('utf-8'))
        return reply[1:]

    def send(self, text):
        if type(text) is not str:
            raise ValueError('v1 accepts text only')
        return self._request(b's' + text.encode('utf-8', errors='strict'))

    def retry(self):
        return self._request(b't')

    def receive(self, record):
        if type(record) is not bytes:
            raise ValueError('expected immutable encoded bytes')
        status = json.loads(self._request(b'r' + record))
        display = status['display']
        return Decision(status['reason'], status['remaining'], None if display is None else tuple(display))

    def state(self):
        status = json.loads(self._request(b'i'))
        return status['pid'], Usage(**status['usage']), _snapshot(status['receive'])

    def close(self):
        if not self._commands.closed:
            self._commands.close()
            self._results.close()
            self._process.join(2)
            if self._process.is_alive():
                self._process.terminate()
                self._process.join(2)
            if self._process.is_alive():
                self._process.kill()
                self._process.join()


@dataclass(frozen=True)
class ProcessPair:
    a: ProcessPeer
    b: ProcessPeer
    partitions: tuple[Partition, Partition]


@contextmanager
def process_pair(context_id, material, *, data_bytes, slots, attempts):
    """Fresh disposable processes. No automatic recovery or re-provisioning."""
    regions, pools = _partition(context_id, material, data_bytes, slots, attempts)
    a = ProcessPeer(context_id, 0, pools)
    try:
        b = ProcessPeer(context_id, 1, pools)
        try:
            yield ProcessPair(a, b, regions)
        finally:
            b.close()
    finally:
        a.close()


def public_fixture(data_bytes, slots, label=b'demo'):
    # Fixed public input, not an entropy source, pad generator or key establishment.
    return shake_256(b'C2.3 public disposable test fixture: ' + label).digest(
        sum(data_bytes) + sum(slots) * AUTH_SLOT_BYTES)


def example():
    data_bytes, slots, attempts = (12, 12), (2, 2), (3, 3)
    material = public_fixture(data_bytes, slots)
    with process_pair(bytes(range(16)), material, data_bytes=data_bytes, slots=slots, attempts=attempts) as pair:
        a, b = pair.a, pair.b
        print('Two distinct child processes:', len({getpid(), a.state()[0], b.state()[0]}) == 3)
        record = a.send('v1!')
        print('A→B wire', record.hex())
        edited_ciphertext = record[:HEADER.size] + bytes([record[HEADER.size] ^ 1]) + record[HEADER.size + 1:]
        edited_tag = record[:-1] + bytes([record[-1] ^ 1])
        for label, candidate in (('changed ciphertext', edited_ciphertext), ('changed tag', edited_tag),
                                 ('genuine', record), ('immutable retry', a.retry())):
            print(label, b.receive(candidate))
        print('A outbound / B inbound:', a.state()[1], b.state()[2])
        reverse = b.send('✓')
        print('B→A wire', reverse.hex())
        print('genuine', a.receive(reverse))
        print('replay', a.receive(b.retry()))
        print('B outbound / A inbound:', b.state()[1], a.state()[2])


if __name__ == '__main__':
    print('Synthetic two-process witness; real reference tag calculation, public test material only.')
    example()
