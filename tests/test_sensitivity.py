"""Synthetic smoke tests for operational sensitivity (no EPA values asserted)."""
import unittest
from datetime import date, timedelta
# Load the pure model without initializing the Flask application.
import importlib.util
from pathlib import Path
spec = importlib.util.spec_from_file_location("sensitivity", Path(__file__).resolve().parents[1] / "app" / "sensitivity.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
make_sensitivity = module.make_sensitivity


class SensitivityTests(unittest.TestCase):
    def make_rows(self, days=80):
        start = date(2026, 1, 1)
        return [(start + timedelta(days=i),
                 500 + 20 * (i % 9) + i * .1,
                 6000 + 120 * (i % 11) + i * .2,
                 12 + i % 8,
                 50 + 0.18 * (500 + 20 * (i % 9) + i * .1)
                    + 0.008 * (6000 + 120 * (i % 11) + i * .2)
                    + 0.7 * (12 + i % 8)) for i in range(days)]

    def test_curves_and_holdout(self):
        result = make_sensitivity(self.make_rows())
        self.assertEqual(result['train_days'] + result['test_days'], 80)
        self.assertEqual(len(result['curves']), 3)
        base = result['baseline_prediction']
        for field, curve in result['curves'].items():
            self.assertEqual(len(curve), 13)
            self.assertAlmostEqual(next(p for p in curve if p['percent'] == 0)['prediction'], base, places=3)
            self.assertEqual([p['percent'] for p in result['scenarios'][field]], [-10, 0, 10])
            self.assertTrue(all(p['prediction'] >= 0 for p in curve))

    def test_missing_data(self):
        with self.assertRaisesRegex(ValueError, 'at least 45'):
            make_sensitivity(self.make_rows(30))

    def test_out_of_range(self):
        result = make_sensitivity(self.make_rows())
        self.assertTrue(any(p['out_of_range'] for p in result['curves']['gross_load']))

    def test_zero_baseline_percent_is_undefined(self):
        rows = [(d, g, h, o, 0) for d, g, h, o, _ in self.make_rows()]
        result = make_sensitivity(rows)
        self.assertEqual(result['baseline_prediction'], 0)
        self.assertIsNone(result['curves']['gross_load'][0]['difference_pct'])


if __name__ == '__main__':
    unittest.main()
