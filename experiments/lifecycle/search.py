from dataclasses import dataclass

from experiments.lifecycle.emission import Checked, Emission, Spent
from experiments.lifecycle.live import Output, Slot, first_reuse

Trace = tuple[tuple[str, str], ...]
ORDINARY = tuple((actor, action) for actor in "AB" for action in ("reserve", "check", "emit"))


def enabled(model: Emission, size: int):
    for actor, slot in model.slots.items():
        if slot.pending is None:
            if model.ledger.cursor + size <= model.ledger.capacity:
                yield actor, "reserve"
        elif isinstance(slot, Checked):
            for action in ("emit", "lose-output", "lose-reply"):
                yield actor, action
        else:
            yield actor, "check"
        if model.slots["A"] != model.slots["B"]:
            yield actor, "clone"
        if slot != Slot():
            yield actor, "restart"
        if slot.saved is not None:
            yield actor, "retransmit"


@dataclass
class Trial:
    model: Emission
    outputs: list[Output]
    refused: bool = False

    def positions(self):
        used = {event.packet.interval for event in self.outputs if not event.retransmission}
        live = set()
        for slot in self.model.slots.values():
            has_permission = self.model.split and isinstance(slot, Checked)
            if slot.pending is not None and (has_permission or slot.pending not in self.model.emitter.spent):
                live.add(slot.pending)
        released = sum(end - start for start, end in used)
        pending = sum(end - start for start, end in live - used)
        return released, pending, self.model.ledger.cursor - released - pending


def replay(trace: Trace, *, split: bool, capacity: int = 4, size: int = 2) -> Trial:
    model = Emission(capacity, split=split)
    outputs = []
    for step, (actor, action) in enumerate(trace, 1):
        try:
            if action == "reserve":
                model.reserve(actor, size)
            elif action == "check":
                model.check(actor)
            elif action == "clone":
                model.clone(actor)
            elif action == "restart":
                model.restart(actor)
            elif action == "retransmit":
                model.retransmit(actor, outputs.append)
            elif action in ("emit", "lose-output", "lose-reply"):
                model.emit(actor, f"{actor}{step}", outputs.append,
                           lose_output=action == "lose-output", lose_reply=action == "lose-reply")
            else:
                raise ValueError(action)
        except TimeoutError:
            if action not in ("lose-output", "lose-reply"):
                raise
        except Spent:
            return Trial(model, outputs, refused=True)
    return Trial(model, outputs)


@dataclass
class Report:
    paths: int = 0
    refused: int = 0
    progress: int = 0
    reuse: int = 0
    released: int = 0
    pending: int = 0
    wasted: int = 0
    shortest: Trace = ()

    def record(self, trace: Trace, trial: Trial):
        self.paths += 1
        self.refused += trial.refused
        released, pending, wasted = trial.positions()
        self.progress += released > 0
        self.released += released
        self.pending += pending
        self.wasted += wasted
        if first_reuse(trial.outputs):
            self.reuse += 1
            if not self.shortest or len(trace) < len(self.shortest):
                self.shortest = trace


def search(horizon: int = 6, *, capacity: int = 4, size: int = 2):
    if horizon < 1 or size < 1:
        raise ValueError("expected a positive horizon and reservation size")
    independent, split = Report(), Report()

    def visit(prefix, model):
        for event in enabled(model, size):
            trace = prefix + (event,)
            a = replay(trace, split=False, capacity=capacity, size=size)
            b = replay(trace, split=True, capacity=capacity, size=size)
            independent.record(trace, a)
            split.record(trace, b)
            if len(trace) < horizon and not (a.refused or b.refused):
                if a.model.slots != b.model.slots or a.model.ledger.cursor != b.model.ledger.cursor:
                    raise AssertionError("different enabled schedules")
                visit(trace, a.model)

    visit((), Emission(capacity, split=False))
    return independent, split


if __name__ == "__main__":
    print("All nonempty prefixes through 6 steps, capacity 4, reservation size 2")
    for mode, report in zip(("independent", "split"), search()):
        print(mode, report)
        control = replay(ORDINARY, split=mode == "split")
        fresh = [e.packet.interval for e in control.outputs if not e.retransmission]
        if control.refused or fresh != [(0, 2), (2, 4)] or control.positions() != (4, 0, 0):
            raise AssertionError("ordinary workload failed")
        print("ordinary fresh outputs", fresh)
