"""L3.4. Serialized metadata transitions, symbolic verification and observable effects."""
from dataclasses import dataclass, fields, is_dataclass, replace
from enum import Enum, auto

from experiments.authentication.receiver import Inbound, Receiver
from experiments.communications.codec import Frame, MAX_PAYLOAD, TAG_SIZE, encode
from experiments.provisioning.manifest import Ledger, Manifest, Refused, layout


PAIR = Manifest('P1', bytes(range(16)), 'S1', ('unit-1', 'unit-2'), 'text/1', 'eligible-1',
                (12, 12), (2, 2), (3, 3), 16684, layout((12, 12), (2, 2)))


class Write(Enum):
    OK = auto()
    BEFORE = auto()
    DATA_ONLY = auto()
    SLOT_ONLY = auto()
    LOST = auto()
    STORED = auto()
    AFTER = auto()


@dataclass(frozen=True)
class Binding:
    manifest: Manifest
    outbound: int
    generation: int


@dataclass(frozen=True)
class Image:
    binding: Binding
    revision: int = 0
    offset: int = 0
    slot: int = 0
    debits: int = 0
    spent: tuple[tuple[int, tuple[int, int]], ...] = ()
    retired: bool = False


def _same(expected, observed):
    if type(expected) is not type(observed):
        return False
    if is_dataclass(expected):
        return all(_same(getattr(expected, f.name), getattr(observed, f.name))
                   for f in fields(expected))
    if type(expected) is tuple:
        return len(expected) == len(observed) and all(map(_same, expected, observed))
    return expected == observed


class Cut(Exception):
    pass


class Store:
    """One local authority, one binding at a time. Only image and pool are restorable."""

    def __init__(self, observe, *, manifest=PAIR, outbound=0, rollbackable=False,
                 last_revision=2**64 - 1, interrupt_pairing=False):
        if type(outbound) is not int or outbound not in (0, 1):
            raise ValueError('invalid role')
        if type(last_revision) is not int or last_revision < 0:
            raise ValueError('invalid revision limit')
        self.observe, self.rollbackable = observe, rollbackable
        self.last_revision, self.full = last_revision, False
        self.inhibited, self.updating, self.staged = False, False, None
        self.ledger = Ledger()
        self._issue(Binding(manifest, outbound, 1), 0, interrupt_pairing)

    def _issue(self, binding, revision, interrupt=False):
        m = binding.manifest
        self.ledger.reserve(m, m.devices, source_released=True)
        for role, device in zip(('A', 'B'), m.devices):
            self.ledger.ready(m.batch, role, device, m, compared=True, confirmed=True, initialized=True)
        self.ledger.activate(m.batch, 'A', staging_cleared=True)
        if interrupt:
            self.ledger.interrupt(m.batch)
        else:
            self.ledger.activate(m.batch, 'B', staging_cleared=True)
        self.pool = binding
        self.image = self._current = Image(binding, revision)
        self.restart()

    def _intact(self):
        expected = 'retired' if self._current.retired else 'active'
        try:
            status = self.ledger.status(self._current.binding.manifest.batch)
        except Refused:
            status = None
        if (self.updating or status != expected or not _same(self._current, self.image)
                or not _same(self._current.binding, self.pool)):
            self.inhibited = True
        return not self.inhibited

    def restart(self):
        if self.rollbackable:
            self._current = self.image
        return self._intact() and not self._current.retired

    def reissue(self, manifest):
        prev = self._current
        if (not self._intact() or not prev.retired or self.full or prev.revision >= self.last_revision
                or manifest.devices != prev.binding.manifest.devices):
            raise Refused('cannot reissue')
        binding = Binding(manifest, prev.binding.outbound, prev.binding.generation + 1)
        self._issue(binding, prev.revision + 1)

    def _room(self, writes):
        return (self._intact() and not self._current.retired and not self.full
                and self._current.revision + writes <= self.last_revision)

    def _commit(self, fault, **changes):
        if not isinstance(fault, Write):
            raise ValueError('unknown write outcome')
        if not self._room(1) or fault == Write.BEFORE:
            raise Cut
        old = self._current
        target = replace(old, revision=old.revision + 1, **changes)
        self.updating = True
        self.staged = target
        if fault == Write.DATA_ONLY:
            self.staged = replace(target, slot=old.slot)
        elif fault == Write.SLOT_ONLY:
            self.staged = replace(target, offset=old.offset)
        elif fault == Write.LOST:
            self.staged = None
        if not _same(target, self.staged):
            self.inhibited = True
            raise Cut
        if target.retired:
            self.ledger.retire(target.binding.manifest.batch)
        self.image = self._current = self.staged
        self.staged, self.updating = None, False
        if fault == Write.STORED:
            self.inhibited = True
            raise Cut
        if fault == Write.AFTER:
            raise Cut

    def retire(self):
        if not self._room(1):
            self.inhibited = True
            return False
        self._commit(Write.OK, retired=True)
        return True

    def send(self, size, fault=Write.OK, *, cut_after=None):
        old = self._current
        m, d = old.binding.manifest, old.binding.outbound
        if (not self._room(1) or type(size) is not int or not 1 <= size <= MAX_PAYLOAD
                or old.offset + size > m.data_bytes[d] or old.slot >= m.slots[d]):
            return False
        if cut_after is not None and (type(cut_after) is not int or not 0 <= cut_after <= size):
            raise ValueError('invalid release prefix')
        try:
            self._commit(fault, offset=old.offset + size, slot=old.slot + 1)
        except Cut:
            return False
        count = size if cut_after is None else cut_after
        if count:
            self.observe(('release', old.slot, old.offset, old.offset + count))
        return cut_after is None

    def receive(self, raw, *, valid=True, debit=Write.OK, spend=Write.OK):
        if any(not isinstance(f, Write) or f in (Write.DATA_ONLY, Write.SLOT_ONLY)
               for f in (debit, spend)):
            raise ValueError('invalid receive fault')
        if not self._room(2):
            return False
        old = self._current
        m, d = old.binding.manifest, 1 - old.binding.outbound
        inbound = Inbound(m.context, d, m.devices[d], m.slots[d], m.data_bytes[d],
                          m.slots[d], m.attempts[d])

        def verify(data, tag):
            self._commit(debit, debits=old.debits + 1)
            self.observe(('verify', self._current.debits))
            return valid

        def decrypt(frame):
            self._commit(spend, spent=tuple(receiver.spent.items()))
            return b'x' * len(frame.ciphertext)

        receiver = Receiver(inbound, verify, decrypt)
        receiver.remaining -= old.debits
        receiver.spent = dict(old.spent)
        try:
            result = receiver.receive(raw)
        except Cut:
            return False
        if result.display is None:
            return False
        self.observe(('display', self._current.spent[-1][0]))
        return True


def packet(sequence=0, offset=0, size=3, direction=1, context=PAIR.context):
    return encode(Frame(direction, context, sequence, offset, bytes(size), bytes(TAG_SIZE)))


def replay(rollbackable):
    events = []
    store = Store(events.append, rollbackable=rollbackable)
    original = store.image
    store.send(3)
    store.receive(packet())
    store.image = original
    store.restart()
    store.send(3)
    store.receive(packet())
    return events


if __name__ == '__main__':
    for rollback in (False, True):
        print('rollbackable' if rollback else 'protected', replay(rollback))
