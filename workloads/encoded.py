"""B2.3 sender demand. Keep each B2.2 packet as a separate binary/1 object."""
from dataclasses import dataclass

from experiments.communications.codec import OVERHEAD
from experiments.communications.files import CHUNK, chunks
from experiments.communications.media import compare
from reference.authentication.tags import AUTH_SLOT_BYTES
from workloads.media import direction_counts, read_profiles


@dataclass(frozen=True)
class Cost:
    slots: int
    data_bytes: int
    wire_bytes: int

    @property
    def auth_bytes(self):
        return self.slots * AUTH_SLOT_BYTES


def object_cost(length):
    records = chunks(length)
    tail = length - (records - 1) * CHUNK
    data = 64 * records + 4 * ((records - 1) * (CHUNK // 3) + (tail + 2) // 3)
    return Cost(records, data, data + records * OVERHEAD)


def packet_cost(accounting, stream):
    original = direction_counts(accounting, stream)
    unit = object_cost(original['payload_bytes_per_packet'] + stream['padding_bytes_per_packet'])
    if unit.slots != 1:
        raise ValueError('packet must fit one record to preserve retry counts')
    slots = original['fresh_slots_including_abandoned']
    return Cost(slots, slots * unit.data_bytes, original['transmitted_frames'] * unit.wire_bytes)


if __name__ == '__main__':
    profiles = read_profiles()
    traces = compare()
    for profile in profiles['scenarios']:
        name = profile['id']
        for direction, stream in profile['directions'].items():
            old = direction_counts(profiles['accounting'], stream)
            cost = packet_cost(profiles['accounting'], stream)
            if name in traces:
                r = traces[name][direction]
                if (cost != Cost(r.slots, r.data_bytes, r.wire_bytes) or cost.auth_bytes != r.auth_bytes
                        or r.budget_drops or r.network_drops != old['unrecovered_packets']):
                    raise ValueError(f'{name} {direction} trace mismatch')
            print(name, direction, cost, 'auth', cost.auth_bytes,
                  'extra data', cost.data_bytes - old['data_secret_bytes'],
                  'extra wire', cost.wire_bytes - old['wire_bytes'])
            if name == 'file' and old['original_packets']:
                packed = object_cost(old['original_payload_bytes'])
                print('single object without retries', packed, 'auth', packed.auth_bytes)
