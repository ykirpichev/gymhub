import unittest

from ratelimit import SlidingWindowLimiter


class Smoke(unittest.TestCase):
    def test_first_request_allowed(self):
        self.assertTrue(SlidingWindowLimiter(1, 1.0).allow("a", 0.0))
