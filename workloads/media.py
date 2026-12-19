"""Synthetic count-only media workloads. No codec, authentication or transport."""
import json
from pathlib import Path

from capacity import Direction, complete_days

PROFILE_PATH = Path(__file__).with_name("media.json")


def read_profiles(path=PROFILE_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _integer(obj, key, *, minimum=0):
    value = obj[key]
    if type(value) is not int or value < minimum:
        raise ValueError(f"{key} must be an integer >= {minimum}")
    return value


def direction_counts(accounting, stream):
    """Count a day of fixed-size packets, with at most one retry per loss."""
    header = _integer(accounting, "public_header_bytes")
    wire_tag = _integer(accounting, "wire_tag_bytes")
    auth_slot = _integer(accounting, "auth_secret_bytes_per_fresh_slot", minimum=1)
    framing = _integer(accounting, "encrypted_framing_bytes_per_packet")
    max_protected = _integer(accounting, "max_protected_packet_bytes", minimum=1)
    duration = _integer(stream, "duration_ms")
    rate = _integer(stream, "coded_bits_per_second")
    interval = _integer(stream, "packet_interval_ms", minimum=1)
    padding = _integer(stream, "padding_bytes_per_packet")
    lost = _integer(stream, "initial_lost_packets")
    saved = _integer(stream, "saved_retries")
    fresh = _integer(stream, "fresh_retries")
    abandoned = _integer(stream, "abandoned_reservations")
    deadline = _integer(stream, "deadline_ms")
    quality_limit = _integer(stream, "max_unrecovered_packets")
    if duration > 86_400_000:
        raise ValueError("active duration cannot exceed one day")
    if bool(duration) != bool(rate):
        raise ValueError("active duration and coding rate must both be positive or both zero")
    packets, leftover_ms = divmod(duration, interval)
    payload, fractional = divmod(rate * interval, 8000)
    if leftover_ms or fractional or (duration and not payload):
        raise ValueError("fixture must contain integral full packets and payload bytes")
    if not duration and (lost or saved or fresh or abandoned or padding or deadline or quality_limit):
        raise ValueError("inactive direction must have no activity")
    if duration and not deadline:
        raise ValueError("active direction requires a positive deadline")
    if lost > packets or saved + fresh > lost or quality_limit > packets:
        raise ValueError("loss, retry or quality counts exceed packet opportunities")
    protected_size = payload + framing + padding
    if protected_size > max_protected:
        raise ValueError("packet exceeds the accounting size cap")

    fresh_frames = packets + fresh
    transmissions = fresh_frames + saved
    slots = fresh_frames + abandoned
    remaining_loss = lost - saved - fresh
    return {
        "original_packets": packets,
        "payload_bytes_per_packet": payload,
        "fresh_frames": fresh_frames,
        "transmitted_frames": transmissions,
        "original_payload_bytes": packets * payload,
        "public_header_bytes": transmissions * header,
        "wire_tag_bytes": transmissions * wire_tag,
        "wire_bytes": transmissions * (header + protected_size + wire_tag),
        "fresh_slots_including_abandoned": slots,
        "data_secret_bytes": slots * protected_size,
        "auth_secret_bytes": slots * auth_slot,
        "unrecovered_packets": remaining_loss,
        "within_loss_limit": remaining_loss <= quality_limit,
    }


def calculator_direction(accounting, stream, pools):
    """Map the same assumptions to the existing steady-day capacity model."""
    counts = direction_counts(accounting, stream)
    fresh = counts["fresh_frames"]
    abandoned = stream["abandoned_reservations"]
    payload = counts["payload_bytes_per_packet"]
    framing = accounting["encrypted_framing_bytes_per_packet"]
    padding = stream["padding_bytes_per_packet"]
    slot = accounting["auth_secret_bytes_per_fresh_slot"]
    return Direction(
        data_pool=_integer(pools, "data_bytes_per_direction"),
        auth_pool=_integer(pools, "auth_bytes_per_direction"),
        payload=fresh * payload,
        framing=fresh * framing,
        padding=fresh * padding,
        authentication=fresh * slot,
        discarded_data=abandoned * (payload + framing + padding),
        discarded_auth=abandoned * slot,
    )


def profile_counts(accounting, pools, profile):
    streams = profile["directions"]
    if set(streams) != {"a_to_b", "b_to_a"}:
        raise ValueError("each profile must explicitly specify both directions")
    counts = {name: direction_counts(accounting, stream) for name, stream in streams.items()}
    directions = [calculator_direction(accounting, stream, pools) for stream in streams.values()]
    usable = 2 * (pools["data_bytes_per_direction"] + pools["auth_bytes_per_direction"])
    return {
        "directions": counts,
        "complete_days": complete_days(usable, *directions),
    }


if __name__ == "__main__":
    profiles = read_profiles()
    for profile in profiles["scenarios"]:
        print(profile["id"])
        print(json.dumps(profile_counts(profiles["accounting"], profiles["pools"], profile), indent=2))
