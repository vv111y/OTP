from dataclasses import dataclass
from fractions import Fraction


@dataclass(frozen=True)
class Refill:
    fresh_bytes: int
    copied_bytes: int
    trips: int
    generation_seconds: Fraction | None
    copy_seconds: Fraction | None
    handling_seconds: Fraction
    travel_seconds: Fraction
    reserve_seconds: Fraction
    interval_seconds: Fraction

    @property
    def labour_seconds(self):
        return self.handling_seconds + self.travel_seconds

    @property
    def service_seconds(self):
        if self.generation_seconds is None or self.copy_seconds is None:
            return None
        return self.generation_seconds + self.copy_seconds + self.labour_seconds

    @property
    def meets_reserve(self):
        duration = self.service_seconds
        return duration is not None and duration <= self.reserve_seconds

    @property
    def keeps_pace(self):
        duration = self.service_seconds
        return duration is not None and duration <= self.interval_seconds

    @property
    def feasible(self):
        return self.meets_reserve and self.keeps_pace


def _exact(value, name):
    if type(value) not in (int, Fraction) or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer or Fraction')
    return Fraction(value)


def replenish(*, bytes_per_pair_period, period_seconds, stock_periods, refill_at_periods,
              pairs, custody_copies, entropy_bits_per_second, copy_bytes_per_second,
              labour_seconds_per_pair, trip_seconds_per_pair):
    for name, count, minimum in (
        ('bytes_per_pair_period', bytes_per_pair_period, 1),
        ('stock_periods', stock_periods, 1),
        ('refill_at_periods', refill_at_periods, 0),
        ('pairs', pairs, 1),
        ('custody_copies', custody_copies, 2),
    ):
        if type(count) is not int or count < minimum:
            raise ValueError(f'{name} must be an integer >= {minimum}')
    if refill_at_periods >= stock_periods:
        raise ValueError('refill threshold must be below full stock')
    period = _exact(period_seconds, 'period_seconds')
    if not period:
        raise ValueError('period_seconds must be positive')
    entropy = _exact(entropy_bits_per_second, 'entropy_bits_per_second')
    copying = _exact(copy_bytes_per_second, 'copy_bytes_per_second')
    handling = _exact(labour_seconds_per_pair, 'labour_seconds_per_pair')
    travel = _exact(trip_seconds_per_pair, 'trip_seconds_per_pair')

    periods = stock_periods - refill_at_periods
    fresh = periods * pairs * bytes_per_pair_period
    copied = fresh * custody_copies
    return Refill(
        fresh_bytes=fresh,
        copied_bytes=copied,
        trips=pairs,
        generation_seconds=8 * fresh / entropy if entropy else None,
        copy_seconds=copied / copying if copying else None,
        handling_seconds=pairs * handling,
        travel_seconds=pairs * travel,
        reserve_seconds=refill_at_periods * period,
        interval_seconds=periods * period,
    )


if __name__ == '__main__':
    from workloads.media import profile_counts, read_profiles

    fixtures = read_profiles()
    for scenario in fixtures['scenarios']:
        counts = profile_counts(fixtures['accounting'], fixtures['pools'], scenario)
        daily = sum(d['data_secret_bytes'] + d['auth_secret_bytes']
                    for d in counts['directions'].values())
        result = replenish(bytes_per_pair_period=daily, period_seconds=86_400,
                           stock_periods=3, refill_at_periods=1, pairs=2, custody_copies=2,
                           entropy_bits_per_second=16_000_000, copy_bytes_per_second=100_000_000,
                           labour_seconds_per_pair=300, trip_seconds_per_pair=1800)
        print('Synthetic', scenario['id'], 'B/pair/day', daily, result)
        print('Service s', result.service_seconds, 'meets reserve', result.meets_reserve,
              'keeps pace', result.keeps_pace, 'feasible', result.feasible)
