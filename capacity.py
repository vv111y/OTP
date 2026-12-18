from dataclasses import dataclass, fields

TB = 10**12
GB = 10**9
IDEAL = (
    ("100 messages of 1 kB", 100 * 1_000),
    ("10 MB of text", 10_000_000),
    ("1 h voice at 32 kbit/s", 32_000 * 3_600 // 8),
    ("1 h video at 5 Mbit/s", 5_000_000 * 3_600 // 8),
    ("10 GB file transfer", 10 * GB),
)


@dataclass(frozen=True)
class Direction:
    data_pool: int
    auth_pool: int
    payload: int
    framing: int = 0
    padding: int = 0
    cover: int = 0
    authentication: int = 0
    discarded_data: int = 0
    discarded_auth: int = 0

    def __post_init__(self):
        for field in fields(self):
            value = getattr(self, field.name)
            if type(value) is not int or value < 0:
                raise ValueError(f"{field.name} must be a nonnegative integer byte count")

    @property
    def daily_data(self):
        return self.payload + self.framing + self.padding + self.cover + self.discarded_data

    @property
    def daily_auth(self):
        return self.authentication + self.discarded_auth


def complete_days(usable: int, *directions: Direction) -> int | None:
    if type(usable) is not int or usable < 0:
        raise ValueError("usable capacity must be a nonnegative integer byte count")
    if sum(d.data_pool + d.auth_pool for d in directions) > usable:
        raise ValueError("assigned pools exceed usable capacity")
    limits = []
    for d in directions:
        if d.daily_data:
            limits.append(d.data_pool // d.daily_data)
        if d.daily_auth:
            limits.append(d.auth_pool // d.daily_auth)
    return min(limits, default=None)


def voice_example() -> Direction:
    packets, cover, discarded = 180_000, 18_000, 2_000
    return Direction(
        data_pool=400 * GB, auth_pool=50 * GB,
        payload=packets * 80, framing=packets * 8, padding=packets * 8,
        cover=cover * 96, authentication=(packets + cover) * 16,
        discarded_data=discarded * 96, discarded_auth=discarded * 16,
    )


if __name__ == "__main__":
    print(f"{'Ideal one-way workload':<28}{'B/day':>15}{'Full days':>14}")
    for label, payload in IDEAL:
        print(f"{label:<28}{payload:>15,}{complete_days(TB, Direction(TB, 0, payload)):>14,}")
    voice = voice_example()
    print(f"Voice per direction per day: {voice.daily_data:,} data B and {voice.daily_auth:,} authentication B")
    print(f"Two-way voice with 900 GB usable: {complete_days(900 * GB, voice, voice):,} full days")
