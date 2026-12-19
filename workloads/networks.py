"""I2.2 matched requirements for one hop or the I2.5 terminating proxy."""
from dataclasses import dataclass

from workloads.network_admin import ADMIN, Counts, MODES, compare
from workloads.onward_web import onward_web
from workloads.site_tunnel import site_tunnel


@dataclass(frozen=True)
class Demand:
    pairs: tuple[Counts, ...]

    @property
    def application_bytes(self):
        return self.pairs[0].application_bytes

    @property
    def byte_hops(self):
        return sum(sum(c.application_bytes) for c in self.pairs)

    @property
    def trips(self):
        return sum(c.trips for c in self.pairs)

    @property
    def supply_bytes(self):
        return sum(c.pad_supply_bytes + c.psk_bytes for c in self.pairs)

    @property
    def refusals(self):
        return tuple((c.endpoints, c.refusal) for c in self.pairs if c.refusal)


def matched(slots_per_direction=512, *, b_offline=False, b_verified=True, web_restart='restart'):
    """The access hop carries the complete user demand in each built-in trace."""
    scenarios = {'admin': (ADMIN,), 'site': (site_tunnel(),),
                 'web': onward_web(b_offline=b_offline, b_verified=b_verified, restart=web_restart)}
    rows = {}
    for case, hops in scenarios.items():
        results = [compare(h, slots_per_direction=slots_per_direction) for h in hops]
        rows[case] = {mode: Demand(tuple(r[mode] for r in results)) for mode in MODES}
    return rows


if __name__ == '__main__':
    for name, modes in matched().items():
        for mode, d in modes.items():
            print(name, mode, 'application F/R', d.application_bytes, 'byte-hops', d.byte_hops,
                  'pair trips', d.trips, 'unique bytes', d.supply_bytes, 'refusals', d.refusals)
    for size in (3, 4, 8, 512, 734, 735, 1024):
        print('slots', size, 'pad trips', {k: v['pad'].trips for k, v in matched(size).items()})
