"""I2.5 synthetic demand for a terminating gateway and two web origins."""
from workloads.network_admin import Event, Hop, compare


VISITS = (
    ('origin A', 1000, 8176),
    ('origin A', 2000, 4089),
    ('origin B', 3000, 8177),
    ('origin A', 4089, 4088),
)


def onward_web(*, b_offline=False, b_verified=True, restart='restart'):
    if restart not in ('restart', 'rollback'):
        raise ValueError('expected a clean or uncertain gateway restart')
    access = []
    origins = {}
    for i, (origin, request, response) in enumerate(VISITS):
        kind = restart if i == 1 else 'traffic'
        access.append(Event(kind if i else 'start', request, response))
        events = origins.setdefault(origin, [])
        events.append(Event(kind if events else 'start', request, response))
    return (Hop('user', 'gateway', tuple(access)),
            Hop('gateway', 'origin A', tuple(origins['origin A'])),
            Hop('gateway', 'origin B', tuple(origins['origin B']), offline=b_offline, verified=b_verified))


if __name__ == '__main__':
    for hop in onward_web():
        for mode, c in compare(hop, slots_per_direction=4).items():
            print(*c.endpoints, mode, c.application_bytes, c.pad_records, c.pad_data_bytes,
                  c.pad_auth_bytes, c.trips, c.pad_supply_bytes, c.psk_bytes, c.refusal)
