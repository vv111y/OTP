"""Synthetic online binary health checks, not an entropy source or pad generator."""

from collections import Counter
from dataclasses import dataclass
from itertools import groupby, product


@dataclass(frozen=True)
class Limits:
    repetition: int = 21
    window: int = 1024
    proportion: int = 589
    startup_windows: int = 1

    def __post_init__(self):
        if (any(type(v) is not int for v in (self.repetition, self.window,
                                             self.proportion, self.startup_windows))
                or self.repetition < 2 or not 2 <= self.proportion <= self.window
                or self.startup_windows < 1):
            raise ValueError("invalid health-test limits")


@dataclass(frozen=True)
class Status:
    batch: str | None
    phase: str
    tested: int
    startup_discarded: int
    candidate_samples: int
    pending_samples: int
    reason: str | None


@dataclass(frozen=True)
class Quarantine:
    batch: str
    reason: str
    tested: int
    staged_samples: int
    unfinished_samples: int


class HealthMonitor:
    """Single-process model: aggregate counts only, no sample export."""

    def __init__(self, limits: Limits = Limits()):
        if not isinstance(limits, Limits):
            raise ValueError("expected Limits")
        self._limits = limits
        self._used = set()
        self._quarantines = []
        self._batch = None
        self._phase = "idle"
        self._reset_counts()

    def _reset_counts(self):
        self._tested = self._startup = self._staged = 0
        self._last = self._anchor = self._reason = None
        self._run = self._matches = self._window_used = 0

    @property
    def status(self) -> Status:
        return Status(self._batch, self._phase, self._tested, self._startup,
                      self._staged, self._window_used if self._phase == "continuous" else 0,
                      self._reason)

    @property
    def quarantines(self) -> tuple[Quarantine, ...]:
        return tuple(self._quarantines)

    def begin(self, batch: str, *, cleared: bool = False):
        """A new named batch; clearance models an external decision, not evidence."""
        if type(batch) is not str or not batch or type(cleared) is not bool:
            raise ValueError("expected a nonempty batch identifier and boolean clearance")
        if self._phase not in ("idle", "quarantined"):
            raise RuntimeError("interrupt the active batch before restarting")
        if batch in self._used:
            raise ValueError("batch identifier cannot be reused")
        if self._phase == "quarantined" and not cleared:
            raise RuntimeError("unresolved fault or interruption")
        self._used.add(batch)
        self._reset_counts()
        self._batch = batch
        self._phase = "startup"

    def _halt(self, reason: str):
        self._quarantines.append(Quarantine(
            self._batch, reason, self._tested, self._staged,
            self._window_used if self._phase == "continuous" else 0))
        self._phase = "quarantined"
        self._reason = reason
        self._staged = self._window_used = 0

    def interrupt(self):
        """Treat an interruption/uncertain state as quarantine, not a reset."""
        if self._phase not in ("startup", "continuous"):
            raise RuntimeError("no active batch")
        self._halt("interrupted")

    def feed(self, bit: int) -> Status:
        if self._phase not in ("startup", "continuous"):
            raise RuntimeError("no active batch")
        if type(bit) is not int or bit not in (0, 1):
            self._halt("invalid sample")
            return self.status

        self._tested += 1
        if self._phase == "startup":
            self._startup += 1
        if bit == self._last:
            self._run += 1
        else:
            self._run = 1
            self._last = bit

        if self._window_used == 0:
            self._anchor = bit
            self._matches = 0
        if bit == self._anchor:
            self._matches += 1
        self._window_used += 1

        # Inclusive cutoffs; if both first trigger on this sample, RCT wins.
        if self._run >= self._limits.repetition:
            self._halt("repetition")
        elif self._matches >= self._limits.proportion:
            self._halt("proportion")
        elif self._window_used == self._limits.window:
            self._window_used = 0
            if self._phase == "startup":
                if self._startup == self._limits.window * self._limits.startup_windows:
                    self._phase = "continuous"
            else:
                # Counts only; this is not entropy credit or external release.
                self._staged += self._limits.window
        return self.status


def feed_trace(monitor: HealthMonitor, bits) -> Status:
    """Consume a synthetic trace up to and including its first alarm."""
    for bit in bits:
        status = monitor.feed(bit)
        if status.phase == "quarantined":
            return status
    return monitor.status


def toy_false_alarms() -> tuple[dict[str, int], int]:
    """Exact one-window enumeration for a deliberately tiny fair-bit model."""
    limits = Limits(repetition=4, window=8, proportion=6)
    predicates = Counter()
    alarm_count = 0
    for bits in product((0, 1), repeat=limits.window):
        # Offline whole-window predicates, not the first-stop reason.
        rct = any(sum(1 for _ in run) >= limits.repetition for _, run in groupby(bits))
        apt = bits.count(bits[0]) >= limits.proportion
        label = ("both" if rct and apt else "rct_only" if rct else
                 "apt_only" if apt else "neither")
        predicates[label] += 1
        monitor = HealthMonitor(limits)
        monitor.begin("toy")
        alarm = feed_trace(monitor, bits).phase == "quarantined"
        if alarm != (rct or apt):
            raise AssertionError("streaming result disagrees with full-window predicates")
        alarm_count += alarm
    return dict(predicates), alarm_count


def demo():
    alternating = (0, 1) * 512
    monitor = HealthMonitor()
    monitor.begin("stuck-startup")
    print("stuck startup:", feed_trace(monitor, (0,) * 1024))
    monitor.begin("biased", cleared=True)
    print("fresh startup:", feed_trace(monitor, alternating))
    print("biased continuous:", feed_trace(monitor, (1, 1, 1, 0) * 256))
    monitor.begin("predictable", cleared=True)
    print("alternating passes:", feed_trace(monitor, alternating * 2 + (0, 1, 0)))
    monitor.interrupt()
    print("interruption:", monitor.quarantines[-1])
    try:
        monitor.begin("predictable", cleared=True)
    except ValueError as error:
        print("old batch refused:", error)
    monitor.begin("repeat", cleared=True)
    print("same predictable trace after restart:", feed_trace(monitor, alternating * 2))
    predicates, alarms = toy_false_alarms()
    print("toy fair-bit window predicates:", sorted(predicates.items()), f"alarm={alarms}/256")


if __name__ == "__main__":
    demo()
