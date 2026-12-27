"""Optional exercise: run this file directly, not through test discovery."""
import argparse
import unittest


ORDERS = {
    "alone": ("test_uses_default",),
    "affected-first": ("test_uses_default", "test_changes_setting"),
    "polluter-first": ("test_changes_setting", "test_uses_default"),
}


def run(order, fixed=False, stream=None):
    # A fresh fictional setting for each invocation; shared by just these tests.
    settings = {"layout": "standard"}

    class LayoutTests(unittest.TestCase):
        def test_changes_setting(self):
            if fixed:
                self.addCleanup(settings.__setitem__, "layout", settings["layout"])
            settings["layout"] = "compact"
            self.assertEqual(settings["layout"], "compact")

        def test_uses_default(self):
            self.assertEqual(settings["layout"], "standard")

    suite = unittest.TestSuite(LayoutTests(name) for name in ORDERS[order])
    return unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("order", choices=ORDERS)
    parser.add_argument("--fixed", action="store_true", help="Restore the prior setting")
    args = parser.parse_args()
    result = run(args.order, fixed=args.fixed)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
