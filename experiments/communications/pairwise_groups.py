"""C3.6 synthetic pairwise text traffic and provisioning counts."""
from dataclasses import dataclass
from itertools import combinations
import json
from pathlib import Path

from experiments.communications.codec import MAX_PAYLOAD, OVERHEAD
from experiments.provisioning.manifest import layout
from reference.authentication.tags import AUTH_SLOT_BYTES


@dataclass(frozen=True)
class Route:
    context: int
    direction: int
    data_bytes: int = 0
    slots: int = 0


@dataclass(frozen=True)
class Totals:
    authored: int
    authored_bytes: int
    demands: int
    frames: int
    unavailable: int
    data_bytes: int
    auth_bytes: int
    wire_bytes: int
    issued_pairs: int
    retired_pairs: int
    provisioned_bytes: int


class Group:
    def __init__(self, members, *, data_bytes, slots):
        self._batch = layout((data_bytes,) * 2, (slots,) * 2)[-1].end
        self._data, self._slots = data_bytes, slots
        self._routes, self._retired = {}, []
        self._issued = self._authored = self._bytes = self._demands = self._unavailable = 0
        self._set_members(members)

    @property
    def members(self):
        return self._members

    def _set_members(self, members, replaced=None):
        if (type(members) not in (list, tuple) or not members
                or any(type(m) is not str or not m or m.strip() != m for m in members)
                or len(set(members)) != len(members)):
            raise ValueError('expected distinct member labels in roster order')
        self._members = tuple(members)
        roster = set(members)
        for pair in tuple(self._routes):
            if replaced in pair or not set(pair).issubset(roster):
                self._retired.append(self._routes.pop(pair))
        for a, b in combinations(members, 2):
            if (a, b) not in self._routes:
                self._issued += 1
                self._routes[a, b] = Route(self._issued, 0)
                self._routes[b, a] = Route(self._issued, 1)

    def join(self, member):
        self._set_members((*self.members, member))

    def depart(self, member):
        if member not in self.members:
            raise ValueError('unknown member')
        self._set_members(tuple(m for m in self.members if m != member))

    def replace(self, member, successor):
        roster = list(self.members)
        roster[roster.index(member)] = successor
        self._set_members(roster, replaced=member)

    def route(self, sender, recipient):
        return self._routes[sender, recipient]

    def send(self, sender, text, *, unavailable=()):
        if sender not in self.members or len(self.members) < 2:
            raise ValueError('no eligible sender or peers')
        if type(text) is not str or not 1 <= (size := len(text.encode('utf-8'))) <= MAX_PAYLOAD:
            raise ValueError('invalid text')
        if (type(unavailable) not in (set, tuple, list, frozenset)
                or not set(unavailable) <= set(self.members) - {sender}):
            raise ValueError('unknown recipient')
        self._authored += 1
        self._bytes += size
        self._demands += len(self.members) - 1
        outcomes = {}
        for peer in self.members:
            if peer == sender:
                continue
            r = self.route(sender, peer)
            if r.data_bytes + size > self._data:
                outcomes[peer] = 'data exhausted'
            elif r.slots == self._slots:
                outcomes[peer] = 'slots exhausted'
            else:
                self._routes[sender, peer] = Route(r.context, r.direction, r.data_bytes + size, r.slots + 1)
                outcomes[peer] = 'unavailable' if peer in unavailable else 'sent'
                self._unavailable += peer in unavailable
        return outcomes

    def totals(self):
        routes = (*self._routes.values(), *self._retired)
        data = sum(r.data_bytes for r in routes)
        frames = sum(r.slots for r in routes)
        return Totals(self._authored, self._bytes, self._demands, frames, self._unavailable,
                      data, frames * AUTH_SLOT_BYTES, data + frames * OVERHEAD,
                      self._issued, len(self._retired) // 2, self._issued * self._batch)


def small_rd_team(members=None):
    path = Path(__file__).resolve().parents[2] / 'workloads/messages.json'
    profiles = json.loads(path.read_text(encoding='utf-8'))['scenarios']
    p = next(p for p in profiles if p['id'] == 'small_rd_team')
    limits = p['rejection_limits']
    group = Group(p['participants'] if members is None else members,
                  data_bytes=limits['max_data_bytes_per_direction'], slots=limits['max_auth_slots_per_direction'])
    senders = p['senders'] if members is None else group.members
    events = sorted((b['start_seconds'] + i * b['spacing_seconds'], rank, b['payload_bytes'])
                    for b in (p['routine'], p['burst']) for i in range(b['count_per_sender'])
                    for rank in range(len(senders)))
    for day in range(p['distribution']['active_days']):
        for number, (_, rank, size) in enumerate(events, day * len(events)):
            group.send(senders[rank], str(number).ljust(size, '.'))
    return group


if __name__ == '__main__':
    print('small_rd_team', small_rd_team().totals())
