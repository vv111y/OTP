from collections.abc import Callable
from dataclasses import dataclass, replace
from enum import Enum

from experiments.authentication.receiver import Decision, Inbound, Receiver
from experiments.communications.codec import Frame, TAG_SIZE, encode


class Fault(Enum):
    BEFORE_DEBIT = 'before debit'
    AFTER_DEBIT = 'after debit before verification'
    AFTER_VERIFICATION = 'after verification before commit'
    AFTER_COMMIT = 'after commit before display'
    AFTER_DISPLAY = 'after display'
    UNCERTAIN_DEBIT_LOST = 'uncertain debit (lost)'
    UNCERTAIN_DEBIT_STORED = 'uncertain debit (stored)'
    UNCERTAIN_COMMIT_LOST = 'uncertain commit (lost)'
    UNCERTAIN_COMMIT_STORED = 'uncertain commit (stored)'


class SimulatedCrash(Exception):
    pass


class UncertainState(Exception):
    pass


@dataclass(frozen=True)
class Snapshot:
    remaining: int
    spent: tuple[tuple[int, tuple[int, int]], ...] = ()


@dataclass
class Store:
    inbound: Inbound
    snapshot: Snapshot
    trusted: bool = True
    expired: bool = False

    @classmethod
    def fresh(cls, inbound: Inbound):
        return cls(inbound, Snapshot(inbound.attempts))


class RestartableReceiver:
    def __init__(self, store: Store, verify: Callable[[bytes, bytes], bool],
                 plaintext: Callable[[Frame], bytes], display: Callable[[tuple[str, str]], None]):
        self.store = store
        self.verify = verify
        self.plaintext = plaintext
        self.display = display

    def receive(self, raw: bytes, fault: Fault | None = None) -> Decision:
        if fault is not None and not isinstance(fault, Fault):
            raise ValueError('unknown fault')

        def crash(point):
            if fault == point:
                raise SimulatedCrash(point.value)

        def sync_status():
            receiver.halted = not self.store.trusted
            receiver.expired = self.store.expired

        def write(lost, stored):
            if fault == lost:
                self.store.trusted = False
                raise UncertainState
            self.store.snapshot = Snapshot(receiver.remaining, tuple(receiver.spent.items()))
            if fault == stored:
                self.store.trusted = False
                raise UncertainState

        def verify(tag_input, tag):
            crash(Fault.BEFORE_DEBIT)
            write(Fault.UNCERTAIN_DEBIT_LOST, Fault.UNCERTAIN_DEBIT_STORED)
            crash(Fault.AFTER_DEBIT)
            verified = self.verify(tag_input, tag)
            sync_status()
            if verified is True:
                crash(Fault.AFTER_VERIFICATION)
            return verified

        def decrypt(frame):
            write(Fault.UNCERTAIN_COMMIT_LOST, Fault.UNCERTAIN_COMMIT_STORED)
            crash(Fault.AFTER_COMMIT)
            data = self.plaintext(frame)
            sync_status()
            return data

        receiver = Receiver(self.store.inbound, verify, decrypt)
        receiver.remaining = self.store.snapshot.remaining
        receiver.spent = dict(self.store.snapshot.spent)
        sync_status()
        try:
            result = receiver.receive(raw)
        except UncertainState:
            return Decision('halted', self.store.snapshot.remaining)
        if result.display is not None:
            self.display(result.display)
            crash(Fault.AFTER_DISPLAY)
        return result


def example():
    frame = Frame(0, bytes(range(16)), 7, 32, bytes.fromhex('a1b2c3'), bytes(range(240, 256)))
    raw = encode(frame)
    inbound = Inbound(frame.context_id, 0, 'A', slots=9, data_bytes=38, records=4, attempts=1)

    def verify(data, tag):
        return (data, tag) == (raw[:-TAG_SIZE], raw[-TAG_SIZE:])

    def restart(store, seen):
        return RestartableReceiver(store, verify, lambda _: b'v1!', seen.append)

    store, visible = Store.fresh(inbound), []
    old = store.snapshot
    restart(store, visible).receive(raw)
    rolled_back = replace(store, snapshot=old)
    accepted = restart(rolled_back, visible).receive(raw)
    print('Trusted stale snapshot:', 'restored attempts', old.remaining,
          'retry', accepted.reason, 'displays', len(visible))

    for fault in Fault:
        store, visible = Store.fresh(inbound), []
        try:
            result = restart(store, visible).receive(raw, fault)
            outcome = result.reason
        except SimulatedCrash:
            outcome = 'crash'
        remaining, spent = store.snapshot.remaining, dict(store.snapshot.spent)
        retry = restart(store, visible).receive(raw)
        print(f'{fault.value:34} {outcome:6} left={remaining} spent={spent} '
              f'retry={retry.reason} displays={len(visible)}')


if __name__ == '__main__':
    print('Symbolic restart experiment; atomic writes and trust signals are assumptions.')
    example()
