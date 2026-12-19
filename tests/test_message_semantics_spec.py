"""C4.5 arithmetic witness only, not a message decoder or clock."""
import unittest

M = (1 << 64) - 1


def deadline_status(expiry, interval, usable=True):
    if expiry is None:
        return "absent"
    if not usable or interval is None:
        return "unknown"
    lo, hi = interval
    if type(lo) is not int or type(hi) is not int or not 0 <= lo <= hi <= M:
        return "unknown"
    if hi <= expiry:
        return "within"
    if lo > expiry:
        return "expired"
    return "unknown"


def inconsistent(creation, sent, interval):
    return ((creation is not None and sent is not None and creation > sent)
            or (interval is not None
                and any(t is not None and t > interval[1] for t in (creation, sent))))


class SemanticsArithmetic(unittest.TestCase):
    def test_small_intervals_against_all_possible_instants(self):
        for expiry in range(6):
            for lo in range(6):
                for hi in range(lo, 6):
                    verdicts = {instant <= expiry for instant in range(lo, hi + 1)}
                    if verdicts == {True}:
                        expected = "within"
                    elif verdicts == {False}:
                        expected = "expired"
                    else:
                        expected = "unknown"
                    with self.subTest(expiry=expiry, lo=lo, hi=hi):
                        self.assertEqual(deadline_status(expiry, (lo, hi)), expected)

    def test_synthetic_decision_table_deadline_cases(self):
        for creation, sent, expiry, interval, expected, conflict in (
            (0, 0, None, None, "absent", False), (0, 0, 90, None, "unknown", False),
            (0, 0, 90, (88, 89), "within", False), (0, 0, 90, (89, 90), "within", False),
            (0, 0, 90, (90, 90), "within", False), (0, 0, 90, (91, 91), "expired", False),
            (0, 0, 90, (90, 91), "unknown", False), (0, 91, 90, (92, 92), "expired", False),
            (2, 1, 90, (80, 80), "within", True), (0, 100, 90, (89, 90), "within", True),
            (2, 1, 90, None, "unknown", True), (0, 90, 90, (89, 90), "within", False),
            (2, 1, None, (80, 80), "absent", True),
            (None, None, 0, (0, 0), "within", False),
            (None, None, M, (M - 1, M), "within", False),
            (None, None, M, (M, M + 1), "unknown", False),
        ):
            with self.subTest(creation=creation, sent=sent, expiry=expiry, interval=interval):
                self.assertEqual(deadline_status(expiry, interval), expected)
                trusted = (interval if interval is not None and interval[1] <= M else None)
                self.assertEqual(inconsistent(creation, sent, trusted), conflict)

    def test_unusable_time_bounds(self):
        for bounds in (None, (-1, 0), (M, M + 1), (90, 89), (True, 90), (89, 90.0)):
            with self.subTest(bounds=bounds):
                self.assertEqual(deadline_status(90, bounds), "unknown")
        self.assertEqual(deadline_status(90, (89, 89), usable=False), "unknown")
        self.assertEqual(deadline_status(None, (M, M + 1), usable=False), "absent")
        r, d_min, d_max, u = 90, -1, 0, 1
        self.assertEqual((r + d_min - u, r + d_max + u), (88, 91))
        self.assertEqual(deadline_status(90, (88, 91)), "unknown")

    def test_response_deadline_independent(self):
        interval = (90, 90)
        self.assertEqual((deadline_status(90, interval), deadline_status(89, interval)),
                         ("within", "expired"))
        self.assertEqual((deadline_status(89, interval), deadline_status(90, interval)),
                         ("expired", "within"))
        self.assertEqual(deadline_status(None, interval), "absent")
