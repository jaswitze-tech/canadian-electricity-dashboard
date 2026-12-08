import csv
from pathlib import Path
import sqlite3
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from pipeline import normalize


class SourceValidation(unittest.TestCase):
    def row(self, **updates):
        r = {'REF_DATE':'2026-09','GEO':'Alberta','Type of electricity generation':'Solar',
             'UOM':'Megawatt hours','SCALAR_FACTOR':'units','VALUE':'0','STATUS':'','VECTOR':'test'}
        r.update(updates)
        return r

    def test_real_zero_remains_zero(self):
        self.assertEqual(normalize([self.row()])[0]['generation_mwh'], 0)

    def test_suppression_is_not_zero(self):
        self.assertIsNone(normalize([self.row(STATUS='x', VALUE='')])[0]['generation_mwh'])
        self.assertIsNone(normalize([self.row(STATUS='..', VALUE='')])[0]['generation_mwh'])

    def test_duplicate_grain_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            normalize([self.row(), self.row()])

    def test_unit_and_negative_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unexpected unit'):
            normalize([self.row(UOM='Kilowatt hours')])
        with self.assertRaisesRegex(ValueError, 'Negative'):
            normalize([self.row(VALUE='-1')])


class AnalyticalChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(ROOT / 'data/processed/electricity.sqlite')

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def test_published_latest_alberta_total_retained(self):
        self.assertEqual(self.db.execute("SELECT total_mwh FROM monthly_metrics WHERE province='Alberta' AND month='2026-09-01'").fetchone()[0], 6909693)

    def test_sql_yoy_is_same_month_not_previous_row(self):
        rows = self.db.execute("SELECT a.month,a.province,a.prior_year_mwh,b.total_mwh FROM monthly_metrics a JOIN monthly_metrics b ON b.province=a.province AND b.month=date(a.month,'-1 year')").fetchall()
        self.assertGreater(len(rows), 500)
        self.assertTrue(all(r[2] == r[3] for r in rows))

    def test_no_total_in_fuel_export(self):
        with (ROOT / 'data/processed/generation_by_fuel.csv').open() as f:
            rows = list(csv.DictReader(f))
        self.assertTrue(all(r['fuel'] != 'Total' for r in rows))

    def test_source_discrepancies_are_visible_not_corrected(self):
        with (ROOT / 'data/processed/data_quality.csv').open() as f:
            flagged = [r for r in csv.DictReader(f) if r['reconciliation_flag'] == '1']
        self.assertEqual(len(flagged), 4)
        self.assertEqual(max(abs(float(r['residual_mwh'])) for r in flagged), 2389)

    def test_weighted_share_within_bounds(self):
        rows = self.db.execute('SELECT wind_solar_share_pct FROM monthly_metrics').fetchall()
        self.assertTrue(all(r[0] is None or 0 <= r[0] <= 100 for r in rows))


if __name__ == '__main__':
    unittest.main()
