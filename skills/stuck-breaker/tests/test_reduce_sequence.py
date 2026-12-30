import unittest
from reduce_sequence import fails, reduce_sequence


class ReductionTests(unittest.TestCase):
    def test_two_earlier_steps_required(self):
        original = ["noise", "configure", "open", "noise", "read", "reset"]
        minimum = reduce_sequence(original)
        self.assertEqual(minimum, ["configure", "open", "read"])
        self.assertTrue(fails(minimum))
        for i in range(len(minimum)):
            self.assertFalse(fails(minimum[:i] + minimum[i+1:]))
        self.assertEqual(original, ["noise", "configure", "open", "noise", "read", "reset"])

    def test_order_and_reset(self):
        self.assertIsNone(reduce_sequence(["configure", "open", "reset", "read"]))
        self.assertIsNone(reduce_sequence(["open", "configure", "read"]))
        self.assertIsNone(reduce_sequence([]))

    def test_second_reproduction(self):
        sequence = ["configure", "open", "reset", "configure", "open", "read"]
        self.assertEqual(reduce_sequence(sequence), ["configure", "open", "read"])
