"""I2.4 offline workload between two site gateways."""
from workloads.network_admin import Event, Hop, compare


def site_tunnel(forward_unit=1_000_000, reverse_unit=1_000_000, *, offline=True, verified=True):
    if any(type(n) is not int or n < 0 for n in (forward_unit, reverse_unit)):
        raise ValueError('use nonnegative integer byte units')
    return Hop('west gateway', 'east gateway', (
        Event('start', 2 * forward_unit, reverse_unit),
        Event('restart', forward_unit, 2 * reverse_unit),
        Event('loss', forward_unit, 3 * reverse_unit),
        Event('change', 2 * forward_unit, reverse_unit),
        Event('rollback', forward_unit, reverse_unit),
    ), offline=offline, verified=verified)


if __name__ == '__main__':
    for slots in (512, 1024):
        for mode, c in compare(site_tunnel(), slots_per_direction=slots).items():
            print(slots, mode, c.application_bytes, 'trips', c.trips, 'refills', c.refill_trips,
                  'pad supply', c.pad_supply_bytes, 'PSK', c.psk_bytes)
