"""C3.2 matched synthetic media replay. Times are integer milliseconds."""
from experiments.communications.media_voice import Packet, replay, voice_trace
from workloads.media import direction_counts, read_profiles


def _retries(packets, losses, saved, fresh, retry_ms):
    """Spread repeats over the losses, and fresh allocations over the repeats."""
    repeats = saved + fresh
    if not repeats:
        yield from packets
        return
    lost = retried = 0
    for packet in packets:
        if packet.arrival_ms is None:
            lost += 1
            if lost * repeats // losses > retried:
                retried += 1
                new = retried * fresh // repeats > (retried - 1) * fresh // repeats
                t = packet.generated_ms
                yield Packet(t, t + retry_ms, 'fresh' if new else 'saved')
                continue
        yield packet


def replay_stream(accounting, stream, pools, *, retry_ms=301):
    if type(retry_ms) is not int or retry_ms < 0:
        raise ValueError('invalid generation-to-repeat arrival time')
    counts = direction_counts(accounting, stream)
    losses = stream['initial_lost_packets']
    packets = voice_trace(counts['original_packets'], stream['packet_interval_ms'], losses)
    trace = _retries(packets, losses, stream['saved_retries'], stream['fresh_retries'], retry_ms)
    return replay(trace,
                  object_bytes=counts['payload_bytes_per_packet'] + stream['padding_bytes_per_packet'],
                  abandoned=stream['abandoned_reservations'], deadline_ms=stream['deadline_ms'],
                  max_unrecovered=stream['max_unrecovered_packets'],
                  data_pool=pools['data_bytes_per_direction'],
                  auth_pool=pools['auth_bytes_per_direction'])


def compare(*, retry_ms=301):
    profiles = read_profiles()
    scenarios = {p['id']: p['directions'] for p in profiles['scenarios']}
    return {
        kind: {name: replay_stream(profiles['accounting'], stream, profiles['pools'], retry_ms=retry_ms)
               for name, stream in scenarios[kind].items()}
        for kind in ('voice', 'video')
    }


if __name__ == '__main__':
    for kind, results in compare().items():
        for name, result in results.items():
            print(kind, name, result)
            print('deadline misses', result.deadline_misses, 'within loss limit', result.within_loss_limit)
