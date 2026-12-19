"""E3.3 offline metadata only. One trusted, serialized in-memory history."""
from dataclasses import dataclass

from experiments.communications.codec import U64_LIMIT
from reference.authentication.tags import AUTH_SLOT_BYTES


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Region:
    direction: int
    purpose: str
    start: int
    end: int


def layout(data_bytes, slots):
    for counts in (data_bytes, slots):
        if (type(counts) is not tuple or len(counts) != 2 or
                any(type(n) is not int or not 0 <= n <= U64_LIMIT for n in counts)):
            raise Refused('invalid directional capacity')
    start, regions = 0, []
    for d in (0, 1):
        split = start + data_bytes[d]
        end = split + slots[d] * AUTH_SLOT_BYTES
        regions.extend((Region(d, 'data', start, split), Region(d, 'authentication', split, end)))
        start = end
    return tuple(regions)


def _label(value):
    return type(value) is str and bool(value) and value == value.strip()


@dataclass(frozen=True)
class Manifest:
    batch: str
    context: bytes
    session: str
    devices: tuple[str, str]
    profile: str
    policy: str
    data_bytes: tuple[int, int]
    slots: tuple[int, int]
    attempts: tuple[int, int]
    usable: int
    regions: tuple[Region, ...]
    envelope: str = 'v1'

    def validate(self):
        if (not all(_label(v) for v in (self.batch, self.session, self.policy)) or
                type(self.context) is not bytes or len(self.context) != 16 or
                type(self.devices) is not tuple or len(self.devices) != 2 or
                not all(map(_label, self.devices)) or self.devices[0] == self.devices[1]):
            raise Refused('invalid identity')
        if (type(self.envelope) is not str or self.envelope != 'v1' or
                type(self.profile) is not str or self.profile not in ('text/1', 'message/1', 'binary/1')):
            raise Refused('unsupported binding')
        if (type(self.attempts) is not tuple or len(self.attempts) != 2 or
                any(type(n) is not int or not 0 <= n <= U64_LIMIT for n in self.attempts)):
            raise Refused('invalid attempt limits')
        expected = layout(self.data_bytes, self.slots)
        if (type(self.usable) is not int or self.usable != expected[-1].end or
                type(self.regions) is not tuple or len(self.regions) != 4 or
                any(type(r) is not Region or type(r.purpose) is not str or
                    any(type(v) is not int for v in (r.direction, r.start, r.end))
                    for r in self.regions) or self.regions != expected):
            raise Refused('wrong length or partition')


class Ledger:
    def __init__(self):
        self._issued = {}
        self._contexts = {}
        self._status = {}
        self._ready = {}
        self._activation = {}
        self._lost = set()

    def status(self, batch):
        if not _label(batch) or batch not in self._issued:
            raise Refused('unissued batch')
        return self._status[batch]

    def _stop(self, batch):
        if self.status(batch) == 'active':
            self._status[batch] = 'retired'
        elif self.status(batch) == 'staging':
            self._status[batch] = 'quarantined'

    def _block_conflicts(self, manifest):
        if _label(manifest.batch) and manifest.batch in self._issued:
            self._stop(manifest.batch)
        if type(manifest.context) is bytes and manifest.context in self._contexts:
            self._stop(self._contexts[manifest.context])

    def reserve(self, manifest, inventory, *, source_released=False):
        if type(manifest) is not Manifest:
            raise Refused('expected manifest')
        manifest.validate()
        if (type(inventory) is not tuple or not all(map(_label, inventory)) or
                manifest.devices != inventory or self._lost.intersection(inventory)):
            raise Refused('unverified or lost device')
        batch, context = manifest.batch, manifest.context
        if batch in self._issued or context in self._contexts:
            self._block_conflicts(manifest)
            raise Refused('batch or context already reserved')
        self._issued[batch] = manifest
        self._contexts[context] = batch
        self._status[batch] = 'staging'
        self._ready[batch], self._activation[batch] = set(), set()
        if source_released is not True:
            self.interrupt(batch)
            raise Refused('missing source release')

    def _stage(self, batch):
        if self.status(batch) != 'staging':
            raise Refused('handoff closed')
        return self._issued[batch]

    def ready(self, batch, role, device, reported, *, compared=False, confirmed=False,
              initialized=False):
        expected = self._stage(batch)
        try:
            if type(reported) is not Manifest:
                raise Refused('missing manifest')
            reported.validate()
            if (reported != expected or type(role) is not str or role not in ('A', 'B') or
                    role in self._ready[batch] or not _label(device) or
                    expected.devices[('A', 'B').index(role)] != device or
                    compared is not True or confirmed is not True or initialized is not True):
                raise Refused('mismatched or incomplete ready record')
        except Refused:
            self.interrupt(batch)
            if type(reported) is Manifest:
                self._block_conflicts(reported)
            raise
        self._ready[batch].add(role)

    def activate(self, batch, role, *, staging_cleared=False):
        self._stage(batch)
        if (self._ready[batch] != {'A', 'B'} or staging_cleared is not True or
                type(role) is not str or role not in ('A', 'B') or role in self._activation[batch]):
            self.interrupt(batch)
            raise Refused('incomplete or duplicate activation')
        self._activation[batch].add(role)
        if self._activation[batch] == {'A', 'B'}:
            self._status[batch] = 'active'

    def interrupt(self, batch):
        self._stage(batch)
        self._stop(batch)

    def retire(self, batch):
        if self.status(batch) != 'active':
            raise Refused('expected active batch')
        self._stop(batch)

    def lose(self, device):
        if not _label(device):
            raise Refused('invalid device')
        self._lost.add(device)
        for batch, manifest in self._issued.items():
            if device in manifest.devices:
                self._stop(batch)
