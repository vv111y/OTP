from collections.abc import Callable, Iterable
from dataclasses import dataclass

from allocation import Interval, Ledger


@dataclass(frozen=True)
class Packet:
    interval: Interval
    operation: str


@dataclass(frozen=True)
class Output:
    packet: Packet
    retransmission: bool = False


@dataclass(frozen=True)
class Slot:
    pending: Interval | None = None
    saved: Packet | None = None


class Live:
    def __init__(self, capacity: int):
        self.ledger = Ledger(capacity)
        self.slots = {"A": Slot(), "B": Slot()}

    def reserve(self, actor: str, size: int):
        slot = self.slots[actor]
        if slot.pending is not None:
            raise ValueError("reservation already pending")
        self.slots[actor] = Slot(self.ledger.reserve(size), slot.saved)

    def clone(self, actor: str):
        self.slots["B" if actor == "A" else "A"] = self.slots[actor]

    def restart(self, actor: str):
        if actor not in self.slots:
            raise KeyError(actor)
        self.slots[actor] = Slot()

    def emit(self, actor: str, operation: str, publish: Callable[[Output], None],
             *, lose_reply: bool = False):
        interval = self.slots[actor].pending
        if interval is None:
            raise ValueError("no reservation")
        packet = Packet(interval, operation)
        self.slots[actor] = Slot(saved=packet)
        publish(Output(packet))
        if lose_reply:
            raise TimeoutError("no receipt")

    def retransmit(self, actor: str, publish: Callable[[Output], None]):
        packet = self.slots[actor].saved
        if packet is None:
            raise ValueError("no saved output")
        publish(Output(packet, retransmission=True))


def first_reuse(outputs: Iterable[Output]) -> tuple[Packet, Packet] | None:
    fresh = []
    for event in outputs:
        packet = event.packet
        if event.retransmission:
            if packet not in fresh:
                raise ValueError("retransmission without matching output")
            continue
        start, stop = packet.interval
        for previous in fresh:
            left, right = previous.interval
            if start < right and left < stop:
                return previous, packet
        fresh.append(packet)
    return None


if __name__ == "__main__":
    model = Live(6)
    events = []
    model.reserve("A", 3)
    model.clone("A")
    model.emit("A", "first", events.append)
    model.emit("B", "second", events.append)
    print("reserve A → clone A to B → emit A → emit B")
    print("cursor", model.ledger.cursor, "reuse", first_reuse(events))
    print("Minimum four steps from empty slots. Two fresh outputs need one reservation")
    print("and one copy to overlap, since new reservations are disjoint and emission clears the slot's permission.")
