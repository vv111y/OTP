from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum, auto
from threading import Lock

Interval = tuple[int, int]


class Crash(Enum):
    BEFORE_RESERVE = auto()
    AFTER_RESERVE = auto()
    AFTER_OUTPUT = auto()


class Interrupted(Exception):
    pass


class Exhausted(Exception):
    pass


@dataclass
class Ledger:
    capacity: int
    cursor: int = 0
    available: bool = True
    _lock: Lock = field(default_factory=Lock, init=False, repr=False, compare=False)

    def __post_init__(self):
        if type(self.capacity) is not int or type(self.cursor) is not int:
            raise ValueError("integer positions required")
        if not 0 <= self.cursor <= self.capacity:
            raise ValueError("invalid initial cursor or capacity")

    def reserve(self, size: int) -> Interval:
        if type(size) is not int or size <= 0:
            raise ValueError("expected a positive integer")
        with self._lock:
            if not self.available:
                raise ConnectionError("ledger unavailable")
            start = self.cursor
            stop = start + size
            if stop > self.capacity:
                raise Exhausted
            self.cursor = stop
            return start, stop


@dataclass(frozen=True)
class Sender:
    ledger: Ledger
    independent: bool = False

    def snapshot(self):
        if self.independent:
            return Sender(self.ledger, independent=True)
        return Sender(Ledger(self.ledger.capacity, self.ledger.cursor, self.ledger.available))

    def send(self, size: int, release: Callable[[Interval], None], crash: Crash | None = None):
        if crash is not None and not isinstance(crash, Crash):
            raise ValueError("unknown crash point")
        if crash is Crash.BEFORE_RESERVE:
            raise Interrupted(crash)
        interval = self.ledger.reserve(size)
        if crash is Crash.AFTER_RESERVE:
            raise Interrupted(crash)
        release(interval)
        if crash is Crash.AFTER_OUTPUT:
            raise Interrupted(crash)
        return interval


if __name__ == "__main__":
    for independent in (False, True):
        sender = Sender(Ledger(12), independent)
        backup = sender.snapshot()
        released = []
        for event, fault in (("send", None), ("restore and retry", None),
                             ("lose reservation", Crash.AFTER_RESERVE), ("retry", None)):
            if event == "restore and retry":
                sender = backup.snapshot()
            try:
                sender.send(3, released.append, fault)
            except Interrupted:
                pass
            mode = "independent" if independent else "local"
            print(f"{mode:11}  {event:18}  cursor={sender.ledger.cursor:2}  output={released}")
