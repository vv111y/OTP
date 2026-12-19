import unittest

from capacity import Direction, complete_days
from workloads.media import read_profiles, direction_counts, calculator_direction, profile_counts


class MediaWorkloadTests(unittest.TestCase):
    def setUp(self):
        self.fixtures = read_profiles()
        self.accounting = self.fixtures["accounting"]
        self.pools = self.fixtures["pools"]
        self.profiles = {p["id"]: p for p in self.fixtures["scenarios"]}

    def test_profile_accounting_and_calculator(self):
        self.assertIs(self.fixtures["synthetic"], True)
        self.assertCountEqual([p["id"] for p in self.fixtures["scenarios"]],
                              ["file", "voice", "video"])
        daily_baselines = {
            "file": [10_000_000_000, 0],
            "voice": [14_400_000, 14_400_000],
            "video": [2_250_000_000, 900_000_000],
        }
        expected_days = {"file": 1, "voice": 66, "video": 6}
        for profile_id, profile in self.profiles.items():
            summary = profile_counts(self.accounting, self.pools, profile)
            self.assertEqual(summary["complete_days"], expected_days[profile_id])
            models = []
            for name, baseline in zip(("a_to_b", "b_to_a"), daily_baselines[profile_id]):
                with self.subTest(profile=profile_id, direction=name):
                    stream = profile["directions"][name]
                    counts = summary["directions"][name]
                    # Derive payload directly from coding rate and active time;
                    # do not use the reporting model's packet-size computation.
                    bits_ms = stream["coded_bits_per_second"] * stream["duration_ms"]
                    self.assertEqual(bits_ms, baseline * 8000)
                    originals = stream["duration_ms"] // stream["packet_interval_ms"]
                    payload_size = baseline // originals if originals else 0
                    saved, retry = stream["saved_retries"], stream["fresh_retries"]
                    discarded = stream["abandoned_reservations"]
                    framing = self.accounting["encrypted_framing_bytes_per_packet"]
                    padding = stream["padding_bytes_per_packet"]
                    protected = payload_size + framing + padding
                    auth_slot = self.accounting["auth_secret_bytes_per_fresh_slot"]
                    ref = Direction(
                        data_pool=self.pools["data_bytes_per_direction"],
                        auth_pool=self.pools["auth_bytes_per_direction"],
                        payload=baseline + retry * payload_size,
                        framing=(originals + retry) * framing,
                        padding=(originals + retry) * padding,
                        authentication=(originals + retry) * auth_slot,
                        discarded_data=discarded * protected,
                        discarded_auth=discarded * auth_slot,
                    )
                    models.append(ref)
                    self.assertEqual(calculator_direction(self.accounting, stream, self.pools), ref)
                    self.assertEqual(counts["original_payload_bytes"], baseline)
                    self.assertEqual(counts["payload_bytes_per_packet"], payload_size)
                    self.assertEqual(counts["original_packets"], originals)
                    self.assertEqual(counts["fresh_frames"], originals + retry)
                    wire_frames = originals + retry + saved
                    self.assertEqual(counts["transmitted_frames"], wire_frames)
                    self.assertEqual(counts["fresh_slots_including_abandoned"], originals + retry + discarded)
                    self.assertEqual(counts["data_secret_bytes"], ref.daily_data)
                    self.assertEqual(counts["auth_secret_bytes"], ref.daily_auth)
                    self.assertEqual(counts["public_header_bytes"], wire_frames * self.accounting["public_header_bytes"])
                    self.assertEqual(counts["wire_tag_bytes"], wire_frames * self.accounting["wire_tag_bytes"])
                    self.assertEqual(counts["wire_bytes"], wire_frames * protected +
                                     counts["public_header_bytes"] + counts["wire_tag_bytes"])
                    expected_loss = stream["initial_lost_packets"] - saved - retry
                    self.assertEqual(counts["unrecovered_packets"], expected_loss)
                    self.assertEqual(counts["within_loss_limit"], expected_loss <= stream["max_unrecovered_packets"])
            usable = sum(d.data_pool + d.auth_pool for d in models)
            self.assertEqual(summary["complete_days"], complete_days(usable, *models))
            # For each profile, the byte-aligned fresh-auth cost limits capacity.
            auth_days = min(d.auth_pool // d.daily_auth for d in models if d.daily_auth)
            self.assertEqual(summary["complete_days"], auth_days)

    def test_saved_vs_fresh_retry(self):
        stream = self.profiles["file"]["directions"]["a_to_b"]
        original = direction_counts(self.accounting, stream)
        changed = {**stream, "saved_retries": stream["saved_retries"] - 1,
                   "fresh_retries": stream["fresh_retries"] + 1}
        retried = direction_counts(self.accounting, changed)
        self.assertEqual(retried["wire_bytes"], original["wire_bytes"])
        self.assertEqual(retried["data_secret_bytes"] - original["data_secret_bytes"],
                         original["payload_bytes_per_packet"] +
                         self.accounting["encrypted_framing_bytes_per_packet"] + stream["padding_bytes_per_packet"])
        self.assertEqual(retried["auth_secret_bytes"] - original["auth_secret_bytes"],
                         self.accounting["auth_secret_bytes_per_fresh_slot"])
        self.assertEqual(retried["unrecovered_packets"], original["unrecovered_packets"])

    def test_abandonment_and_quality_negative_control(self):
        stream = self.profiles["voice"]["directions"]["b_to_a"]
        counts = direction_counts(self.accounting, stream)
        self.assertFalse(counts["within_loss_limit"])
        no_abandon = direction_counts(self.accounting, {**stream, "abandoned_reservations": 0})
        self.assertEqual(counts["wire_bytes"], no_abandon["wire_bytes"])
        self.assertGreater(counts["data_secret_bytes"], no_abandon["data_secret_bytes"])
        self.assertGreater(counts["auth_secret_bytes"], no_abandon["auth_secret_bytes"])
        self.assertEqual(counts["unrecovered_packets"], 3600)
        # A less lossy fixture can pass; the test isn't hardcoded to the direction.
        self.assertTrue(direction_counts(self.accounting, {**stream, "initial_lost_packets": 1800})["within_loss_limit"])

    def test_reject_nonintegral_or_impossible_inputs(self):
        stream = self.profiles["voice"]["directions"]["a_to_b"]
        for invalid in (
            {"packet_interval_ms": 0}, {"duration_ms": 3_600_001},
            {"coded_bits_per_second": 32001}, {"initial_lost_packets": 180001},
            {"fresh_retries": 1801}, {"padding_bytes_per_packet": 4096},
            {"abandoned_reservations": -1}, {"duration_ms": 86_400_020},
            {"deadline_ms": 0}, {"saved_retries": True},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                direction_counts(self.accounting, {**stream, **invalid})
