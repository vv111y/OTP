from dataclasses import dataclass
from fractions import Fraction
from math import ceil

from workloads.encoded import packet_cost
from workloads.media import direction_counts, read_profiles
from workloads.networks import Demand, matched
from workloads.replenishment import replenish


@dataclass(frozen=True)
class Estimate:
    fresh_bytes: int
    visits: int
    labour_seconds: Fraction
    window_seconds: Fraction
    service_seconds: Fraction | None
    units: Fraction | None
    min_entropy_bits_per_second: Fraction | None
    min_copy_bytes_per_second: Fraction | None
    barriers: tuple[str, ...]

    @property
    def within_window(self):
        return self.service_seconds is not None and self.service_seconds <= self.window_seconds

    @property
    def comparable_units(self):
        return self.units if self.within_window and not self.barriers else None


def _check(value):
    if type(value) not in (int, Fraction) or value < 0:
        raise ValueError('expected a nonnegative integer or Fraction')


def _duration(amount, rate):
    if not amount:
        return Fraction(0)
    return Fraction(amount) / rate if rate else None


def _minimum_rate(amount, available, other):
    if not amount:
        return Fraction(0)
    if other is None or available <= other:
        return None
    return amount / (available - other)


@dataclass(frozen=True)
class Workshop:
    entropy_bits_per_second: int | Fraction = 16_000_000
    copy_bytes_per_second: int | Fraction = 100_000_000
    handling_seconds: int | Fraction = 300
    trip_seconds: int | Fraction = 1800
    machine_units_per_second: int | Fraction = Fraction(1, 10)
    labour_units_per_second: int | Fraction = 1

    def __post_init__(self):
        for value in vars(self).values():
            _check(value)

    def _estimate(self, fresh, visits, labour, window, generation, copying, barriers):
        available = window - labour
        service = units = None
        if generation is not None and copying is not None:
            machine = generation + copying
            service = labour + machine
            units = labour * self.labour_units_per_second + machine * self.machine_units_per_second
        return Estimate(fresh, visits, labour, window, service, units,
                        _minimum_rate(8 * fresh, available, copying),
                        _minimum_rate(2 * fresh, available, generation), barriers)

    def media(self, deadline_seconds=33_100, *, pairs=1, stock_days=2, reserve_days=1):
        _check(deadline_seconds)
        profiles = read_profiles()
        accounting = profiles['accounting']
        rows = {}
        for scenario in profiles['scenarios']:
            streams = scenario['directions']
            costs = [packet_cost(accounting, stream) for stream in streams.values()]
            daily = sum(c.data_bytes + c.auth_bytes for c in costs)
            barriers = tuple(f'{name} exceeds loss limit' for name, stream in streams.items()
                             if not direction_counts(accounting, stream)['within_loss_limit'])
            batch = replenish(bytes_per_pair_period=daily, period_seconds=86_400,
                              stock_periods=stock_days, refill_at_periods=reserve_days,
                              pairs=pairs, custody_copies=2,
                              entropy_bits_per_second=self.entropy_bits_per_second,
                              copy_bytes_per_second=self.copy_bytes_per_second,
                              labour_seconds_per_pair=self.handling_seconds,
                              trip_seconds_per_pair=self.trip_seconds)
            window = min(Fraction(deadline_seconds), batch.reserve_seconds, batch.interval_seconds)
            rows[scenario['id']] = self._estimate(batch.fresh_bytes, batch.trips, batch.labour_seconds,
                                                  window, batch.generation_seconds, batch.copy_seconds, barriers)
        return rows

    def network(self, demand: Demand, deadline_seconds=14_400, *, unattended=False):
        _check(deadline_seconds)
        if type(unattended) is not bool:
            raise ValueError('unattended must be boolean')
        barriers = tuple(f'{a} to {b} {reason}' for (a, b), reason in demand.refusals)
        if unattended and any(pair.restart_trips for pair in demand.pairs):
            barriers += ('restart requires reissue',)
        fresh = demand.supply_bytes
        labour = Fraction(demand.trips * (self.handling_seconds + self.trip_seconds))
        generation = _duration(8 * fresh, self.entropy_bits_per_second)
        copying = _duration(2 * fresh, self.copy_bytes_per_second)
        return self._estimate(fresh, demand.trips, labour, Fraction(deadline_seconds), generation, copying, barriers)

    def network_premiums(self, scenario, deadline_seconds=14_400, *, unattended=False, **trace):
        modes = matched(**trace)[scenario]
        costs = {mode: self.network(demand, deadline_seconds, unattended=unattended).comparable_units
                 for mode, demand in modes.items()}
        pad = costs.pop('pad')
        return {mode: None if pad is None or cost is None else pad - cost for mode, cost in costs.items()}


if __name__ == '__main__':
    from decimal import Decimal

    def show(label, row):
        def decimal(x):
            return Decimal(x.numerator) / x.denominator if x is not None else None

        floor = row.min_entropy_bits_per_second
        print(label, 'B', row.fresh_bytes, 'visits', row.visits, 's', decimal(row.service_seconds),
              'units', decimal(row.units), 'min integer bit/s', None if floor is None else ceil(floor),
              'within window', row.within_window, 'barriers', row.barriers)

    shop = Workshop()
    for name, row in shop.media().items():
        show(name, row)
    show('fleet', shop.media(86_400, pairs=2, stock_days=3)['file'])
    for e, w in ((1, 1), (2, 1), (1, 2), (Fraction(1, 2), 1), (1, Fraction(1, 2))):
        show(f'file E×{e} W×{w}', Workshop(14_878_584 * e, 111_589_380 * w).media()['file'])
    for name, modes in matched().items():
        for mode, demand in modes.items():
            show(f'{name} {mode}', shop.network(demand))
        print(name, 'extra non-pair units to tie', shop.network_premiums(name))
