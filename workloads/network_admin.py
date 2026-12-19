"""I2.3 offline counts for one protected hop. No network, keys or traffic."""
from dataclasses import dataclass


PAYLOAD = 4088
FRAMING = 8
AUTH = 4165
MODES = ('pad', 'hybrid-ssh', 'wireguard', 'wireguard-psk')


@dataclass(frozen=True)
class Event:
    kind: str
    forward: int = 0
    reverse: int = 0


@dataclass(frozen=True)
class Hop:
    source: str
    destination: str
    events: tuple[Event, ...]
    offline: bool = True
    verified: bool = True


@dataclass(frozen=True)
class Counts:
    endpoints: tuple[str, str]
    application_bytes: tuple[int, int]
    peer_changes: int
    restarts: int
    lost_devices: int
    state_losses: int
    pad_records: tuple[int, int]
    pad_data_bytes: tuple[int, int]
    pad_auth_bytes: tuple[int, int]
    pad_supply_bytes: int
    psk_bytes: int
    pairing_trips: int
    refill_trips: int
    restart_trips: int
    refusal: str | None

    @property
    def trips(self):
        return self.pairing_trips + self.refill_trips + self.restart_trips


def _ceil(n, size):
    return (n + size - 1) // size


def count(hop: Hop, mode: str, *, slots_per_direction=64) -> Counts:
    """Demand and required trips, including unmet demand when refusal is set."""
    if type(hop) is not Hop or type(mode) is not str or mode not in MODES:
        raise ValueError('unknown hop or mode')
    if (any(type(x) is not str or not x.strip() for x in (hop.source, hop.destination))
            or hop.source == hop.destination or type(hop.events) is not tuple
            or type(hop.offline) is not bool or type(hop.verified) is not bool):
        raise ValueError('invalid endpoints, trace or provisioning flags')
    if type(slots_per_direction) is not int or slots_per_direction < 1:
        raise ValueError('positive integer slot capacity required')

    pad, psk = mode == 'pad', mode == 'wireguard-psk'
    traffic, records, current = [0, 0], [0, 0], [0, 0]
    changes = restarts = losses = rollbacks = pairings = refills = reissues = 0
    packs = 0
    for i, event in enumerate(hop.events):
        if (type(event) is not Event or type(event.kind) is not str or
                any(type(n) is not int or n < 0 for n in (event.forward, event.reverse))):
            raise ValueError('invalid event or byte count')
        kind = event.kind
        if kind not in ('start', 'traffic', 'change', 'restart', 'rollback', 'loss') or (i == 0) != (kind == 'start'):
            raise ValueError('expected one initial start followed by known events')
        changes += kind in ('change', 'loss')
        restarts += kind in ('restart', 'rollback')
        losses += kind == 'loss'
        rollbacks += kind == 'rollback'
        if kind in ('start', 'change', 'loss') or (kind == 'rollback' and pad):
            if kind == 'rollback':
                reissues += 1
            elif pad or psk:
                pairings += 1
            current, packs = [0, 0], 1
        for d, size in enumerate((event.forward, event.reverse)):
            traffic[d] += size
            if pad:
                fresh = _ceil(size, PAYLOAD)
                records[d] += fresh
                current[d] += fresh
        required = _ceil(max(current), slots_per_direction)
        if required > packs:
            refills += required - packs
            packs = required

    refusal = None
    if hop.events and not hop.verified:
        refusal = 'unverified identity'
    elif pairings and not hop.offline:
        refusal = 'offline provisioning unavailable'
    return Counts((hop.source, hop.destination), tuple(traffic), changes, restarts, losses, rollbacks,
                  tuple(records), tuple(n + FRAMING * r for n, r in zip(traffic, records)) if pad else (0, 0),
                  tuple(AUTH * r for r in records),
                  (pairings + refills + reissues) * 2 * slots_per_direction * (PAYLOAD + FRAMING + AUTH) if pad else 0,
                  32 * pairings if psk else 0,
                  pairings, refills, reissues, refusal)


def compare(hop: Hop, *, slots_per_direction=64):
    return {mode: count(hop, mode, slots_per_direction=slots_per_direction) for mode in MODES}


ADMIN = Hop('admin client', 'managed host', (
    Event('start', 128, 8176),
    Event('restart', 64, 4096),
    Event('change', 256, 4088),
    Event('rollback', 32, 512),
))


if __name__ == '__main__':
    for name, result in compare(ADMIN, slots_per_direction=3).items():
        print(name, result, 'required trips', result.trips)
