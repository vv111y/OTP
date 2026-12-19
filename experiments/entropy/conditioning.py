from dataclasses import dataclass

from experiments.entropy.health import HealthMonitor, Limits
from reference.entropy.extractor import MAX_BLOCK_BITS, extract


@dataclass(frozen=True)
class Entry:
    batch: str
    state: str
    reason: str | None
    windows_planned: int
    raw_bytes: int
    startup_bytes: int
    tested_bits: int
    conditioned_bytes: int

    @property
    def quarantined_raw_bytes(self):
        return self.raw_bytes if self.state == 'quarantined' else 0

    @property
    def quarantined_bytes(self):
        return self.conditioned_bytes if self.state == 'quarantined' else 0

    @property
    def staged_bytes(self):
        return self.conditioned_bytes if self.state == 'active' else 0

    @property
    def released_bytes(self):
        return self.conditioned_bytes if self.state == 'released' else 0


class Conditioner:
    def __init__(self, limits=Limits(), *, output_bytes):
        if (not isinstance(limits, Limits) or limits.window % 8 or limits.window > MAX_BLOCK_BITS
                or type(output_bytes) is not int or not 0 <= output_bytes * 8 <= limits.window):
            raise ValueError('expected byte-aligned windows and bounded output size')
        self._limits = limits
        self._m = output_bytes * 8
        self._health = HealthMonitor(limits)
        self._closed = []
        self._seeds = None

    def begin(self, batch, seeds, *, cleared=False):
        if self._seeds is not None:
            raise RuntimeError('interrupt the active batch first')
        if type(batch) is not str or not batch or any(e.batch == batch for e in self._closed):
            raise ValueError('expected a fresh batch identifier')
        if type(seeds) is not tuple or not seeds or any(type(s) is not str for s in seeds):
            raise ValueError('expected one synthetic seed per planned window')
        self._health.begin(batch, cleared=cleared)
        self._seeds = seeds
        self._raw = self._windows = self._conditioned = 0
        self._block = bytearray()

    def _entry(self, state='active', reason=None):
        status = self._health.status
        return Entry(status.batch, state, reason, len(self._seeds), self._raw,
                     (status.startup_discarded + 7) // 8, status.tested, self._conditioned)

    @property
    def ledger(self):
        closed = tuple(self._closed)
        return closed if self._seeds is None else closed + (self._entry(),)

    def _require_active(self):
        if self._seeds is None:
            raise RuntimeError('no active batch')

    def _close(self, reason):
        if reason is not None and self._health.status.phase != 'quarantined':
            self._health.interrupt()
        entry = self._entry('released' if reason is None else 'quarantined', reason)
        self._closed.append(entry)
        self._block.clear()
        self._seeds = None
        self._conditioned = 0
        if reason is None:
            self._health = HealthMonitor(self._limits)
        return entry

    def interrupt(self):
        self._require_active()
        return self._close('interrupted')

    def feed(self, data):
        self._require_active()
        if type(data) is not bytes:
            return self._close('invalid input')
        for byte in data:
            if self._windows == len(self._seeds):
                return self._close('excess input')
            startup = self._health.status.phase == 'startup'
            self._raw += 1
            for shift in range(7, -1, -1):
                status = self._health.feed((byte >> shift) & 1)
                if status.phase == 'quarantined':
                    return self._close(status.reason)
            if startup:
                continue
            self._block.append(byte)
            if status.pending_samples == 0:
                block = ''.join(f'{x:08b}' for x in self._block)
                try:
                    output = extract(block, self._seeds[self._windows], m=self._m)
                except ValueError:
                    return self._close('invalid extraction input')
                self._conditioned += len(output) // 8
                self._windows += 1
                self._block.clear()
        return self._entry()

    def finish(self):
        self._require_active()
        if self._windows != len(self._seeds):
            return self._close('incomplete batch')
        return self._close(None)


def demo():
    model = Conditioner(output_bytes=32)
    seed = '01' * 639 + '0'
    window = b'\x55' * 128
    model.begin('alarm', (seed,) * 3)
    model.feed(window * 2 + b'\xaa' * 128 + b'\xff' * 8)
    model.begin('interrupted', (seed,) * 2, cleared=True)
    model.feed(window * 2 + window[:7])
    model.interrupt()
    model.begin('replacement', (seed,), cleared=True)
    model.feed(window * 2)
    model.finish()
    print('Synthetic counts only. No entropy credit.')
    for e in model.ledger:
        print(e, 'quarantined raw', e.quarantined_raw_bytes,
              'quarantined conditioned', e.quarantined_bytes, 'released', e.released_bytes)


if __name__ == '__main__':
    demo()
