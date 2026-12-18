from collections.abc import Callable

from allocation import Interval
from experiments.lifecycle.live import Live, Output, Packet, Slot, first_reuse


class Spent(PermissionError):
    pass


class Checked(Slot):
    pass


class Emitter:
    def __init__(self):
        self.spent: set[Interval] = set()

    def claim(self, interval: Interval):
        if interval in self.spent:
            raise Spent(interval)
        self.spent.add(interval)

    def emit_once(self, packet: Packet, publish: Callable[[Output], None], lose_output: bool):
        self.claim(packet.interval)
        if lose_output:
            raise TimeoutError("no receipt")
        publish(Output(packet))


class Emission(Live):
    def __init__(self, capacity: int, *, split: bool):
        super().__init__(capacity)
        self.split = split
        self.emitter = Emitter()

    def check(self, actor: str):
        slot = self.slots[actor]
        if slot.pending is None or isinstance(slot, Checked):
            raise ValueError("expected an unchecked reservation")
        if self.split:
            self.emitter.claim(slot.pending)
        elif slot.pending in self.emitter.spent:
            raise Spent(slot.pending)
        self.slots[actor] = Checked(slot.pending, slot.saved)

    def emit(self, actor: str, operation: str, publish: Callable[[Output], None],
             *, lose_reply: bool = False, lose_output: bool = False):
        slot = self.slots[actor]
        if slot.pending is None:
            raise ValueError("no reservation")
        if self.split and not isinstance(slot, Checked):
            raise ValueError("no checked permission")
        packet = Packet(slot.pending, operation)
        self.slots[actor] = Slot()
        if self.split:
            if lose_output:
                raise TimeoutError("no receipt")
            publish(Output(packet))
        else:
            self.emitter.emit_once(packet, publish, lose_output)
        self.slots[actor] = Slot(saved=packet)
        if lose_reply:
            raise TimeoutError("no receipt")


if __name__ == "__main__":
    print("Cloning and restart affect sender slots only. The ledger and emitter survive.")
    print("Independent claim and output form one serialized step, with possible loss after claim.")
    print("Split mode hands a checked permission back to copyable state.")
    for split in (False, True):
        model = Emission(6, split=split)
        events = []
        model.reserve("A", 3)
        model.check("A")
        model.clone("A")
        model.emit("A", "first", events.append)
        try:
            model.emit("B", "second", events.append)
            result = "released"
        except Spent:
            result = "refused"
        print("split" if split else "independent", "second", result,
              "fresh outputs", len(events), "reuse", first_reuse(events))
