"""C3.5 synthetic packet timing and binary/1 costs, one direction per replay."""
from dataclasses import dataclass

from experiments.communications.codec import HEADER, TAG_SIZE
from experiments.communications.files import CHUNK
from reference.authentication.tags import AUTH_SLOT_BYTES
from workloads.media import direction_counts, read_profiles


MAX_PACKETS = 2_000_000


@dataclass(frozen=True)
class Packet:
    generated_ms: int
    arrival_ms: int | None
    repeat: str | None = None


@dataclass(frozen=True)
class Report:
    generated: int
    sent: int
    initial_loss: int
    saved: int
    fresh: int
    network_drops: int
    budget_drops: int
    late: int
    reordered: int
    peak_jitter_ms: int
    first_depletion_ms: int | None
    abandoned: int
    slots: int
    data_bytes: int
    auth_bytes: int
    wire_bytes: int
    attempts: int
    deadline_ms: int
    max_unrecovered: int

    @property
    def deadline_misses(self):
        return self.network_drops + self.budget_drops + self.late

    @property
    def within_loss_limit(self):
        return self.network_drops + self.budget_drops <= self.max_unrecovered


def _natural(number):
    return type(number) is int and number >= 0


def replay(packets, *, object_bytes, deadline_ms, max_unrecovered, data_pool, auth_pool, abandoned=0):
    """Each fixed-size binary object fits one record. A repeat denotes initial loss."""
    if (not all(_natural(n) for n in (object_bytes, deadline_ms, max_unrecovered,
                                      data_pool, auth_pool, abandoned))
            or not 1 <= object_bytes <= CHUNK or abandoned > MAX_PACKETS):
        raise ValueError('invalid replay parameters')
    protected = 64 + 4 * ((object_bytes + 2) // 3)
    capacity = min(data_pool // protected, auth_pool // AUTH_SLOT_BYTES)
    if abandoned > capacity:
        raise ValueError('cannot reserve the specified abandonment prefix')
    slots = abandoned
    generated = sent = lost = saved = fresh = dropped = blocked = 0
    late = reordered = peak = 0
    previous_time = latest_arrival = -1
    first_depletion = previous_delay = None
    for packet in packets:
        if generated >= MAX_PACKETS:
            raise ValueError('trace exceeds replay bound')
        if type(packet) is not Packet:
            raise ValueError('expected a packet')
        t, arrival, repeat = packet.generated_ms, packet.arrival_ms, packet.repeat
        if (not _natural(t) or t < previous_time
                or arrival is not None and (not _natural(arrival) or arrival < t)
                or repeat is not None and (type(repeat) is not str or repeat not in ('saved', 'fresh')
                                           or arrival is None)):
            raise ValueError('invalid trace')
        previous_time = t
        generated += 1
        if slots == capacity:
            blocked += 1
            if first_depletion is None:
                first_depletion = t
            continue
        slots += 1
        sent += 1
        if arrival is None or repeat is not None:
            lost += 1
        if arrival is None:
            dropped += 1
            continue
        if repeat == 'fresh':
            if slots == capacity:
                blocked += 1
                if first_depletion is None:
                    first_depletion = t
                continue
            slots += 1
            fresh += 1
        if repeat == 'saved':
            saved += 1
        delay = arrival - t
        late += delay > deadline_ms
        reordered += arrival < latest_arrival
        latest_arrival = max(latest_arrival, arrival)
        if previous_delay is not None:
            peak = max(peak, abs(delay - previous_delay))
        previous_delay = delay
    return Report(generated, sent, lost, saved, fresh, dropped, blocked, late, reordered, peak,
                  first_depletion, abandoned, slots, slots * protected, slots * AUTH_SLOT_BYTES,
                  (sent + saved + fresh) * (protected + HEADER.size + TAG_SIZE),
                  generated - dropped - blocked, deadline_ms, max_unrecovered)


def voice_trace(count, interval_ms, losses):
    if (not all(_natural(n) for n in (count, interval_ms, losses))
            or not losses <= count <= MAX_PACKETS or not interval_ms):
        raise ValueError('invalid voice schedule')
    for i in range(count):
        t = i * interval_ms
        if (i + 1) * losses // count != i * losses // count:
            yield Packet(t, None)
        else:
            delay = {0: 90, 2: 150, 4: 151}.get(i % 1000, 40)
            yield Packet(t, t + delay)


def voice():
    profiles = read_profiles()
    streams = next(p for p in profiles['scenarios'] if p['id'] == 'voice')['directions']
    pools = profiles['pools']
    results = {}
    for name, stream in streams.items():
        counts = direction_counts(profiles['accounting'], stream)
        if stream['saved_retries'] or stream['fresh_retries']:
            raise ValueError('voice schedule assumes no retries')
        trace = voice_trace(counts['original_packets'], stream['packet_interval_ms'],
                            stream['initial_lost_packets'])
        results[name] = replay(trace,
                               object_bytes=counts['payload_bytes_per_packet'] + stream['padding_bytes_per_packet'],
                               abandoned=stream['abandoned_reservations'], deadline_ms=stream['deadline_ms'],
                               max_unrecovered=stream['max_unrecovered_packets'],
                               data_pool=pools['data_bytes_per_direction'],
                               auth_pool=pools['auth_bytes_per_direction'])
    return results


if __name__ == '__main__':
    for name, result in voice().items():
        print(name, result)
        print('deadline misses', result.deadline_misses, 'within loss limit', result.within_loss_limit)
