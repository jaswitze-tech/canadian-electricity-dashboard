"""Offline integration checks, not a substitute for Power BI Desktop execution."""
import csv
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ReportingContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = json.loads((ROOT / 'powerbi/Electricity.SemanticModel/model.bim').read_text())['model']
        cls.tables = {t['name']: t for t in cls.model['tables']}
        cls.rows = {}
        for table, filename in [('Monthly', 'monthly_metrics.csv'), ('FuelGeneration', 'generation_by_fuel.csv')]:
            with (ROOT / 'data/processed' / filename).open(newline='') as f:
                cls.rows[table] = list(csv.DictReader(f))

    def test_model_imports_match_actual_csv_columns_and_types(self):
        for name, rows in self.rows.items():
            for col in self.tables[name]['columns']:
                self.assertIn(col['sourceColumn'], rows[0])
                for row in rows:
                    value = row[col['sourceColumn']]
                    if value == '':
                        continue
                    if col['dataType'] == 'dateTime':
                        dt.date.fromisoformat(value)
                    elif col['dataType'] == 'int64':
                        int(value)
                    elif col['dataType'] == 'double':
                        float(value)

    def test_fact_grains_are_unique(self):
        for name, rows in self.rows.items():
            columns = ['month', 'province'] + (['fuel'] if name == 'FuelGeneration' else [])
            keys = [tuple(r[c] for c in columns) for r in rows]
            self.assertEqual(len(keys), len(set(keys)), name)

    def test_all_facts_have_date_and_geography_dimension_keys(self):
        provinces = set(re.findall(r'\{"([^"]+)"\}', self.tables['Province']['partitions'][0]['source']['expression']))
        calendar = self.tables['Date']['partitions'][0]['source']['expression']
        bounds = [dt.date(*map(int, x)) for x in re.findall(r'DATE\((\d+),(\d+),(\d+)\)', calendar)]
        self.assertEqual(len(bounds), 2)
        for rows in self.rows.values():
            for row in rows:
                self.assertIn(row['province'], provinces)
                self.assertTrue(bounds[0] <= dt.date.fromisoformat(row['month']) <= bounds[1])

    def test_visuals_reference_existing_columns_and_measures(self):
        paths = list((ROOT / 'powerbi/Electricity.Report/definition/pages').rglob('visual.json'))
        self.assertGreater(len(paths), 0)
        for path in paths:
            visual = json.loads(path.read_text())['visual']
            for role in visual.get('query', {}).get('queryState', {}).values():
                for projection in role.get('projections', []):
                    kind, field = next(iter(projection['field'].items()))
                    table = field['Expression']['SourceRef']['Entity']
                    self.assertIn(table, self.tables)
                    objects = self.tables[table].get('measures' if kind == 'Measure' else 'columns', [])
                    self.assertIn(field['Property'], {obj['name'] for obj in objects}, str(path))

    def test_project_and_semantic_model_paths_resolve(self):
        pbip = ROOT / 'powerbi/Electricity.pbip'
        project = json.loads(pbip.read_text())
        report = pbip.parent / project['artifacts'][0]['report']['path']
        definition = json.loads((report / 'definition.pbir').read_text())
        semantic = report / definition['datasetReference']['byPath']['path']
        self.assertTrue((semantic / 'model.bim').is_file())
        self.assertTrue((semantic / 'definition.pbism').is_file())

    def test_source_hash_and_official_total_agree_with_exports(self):
        source = ROOT / 'data/source/generation_snapshot.csv.gz'
        provenance = json.loads((source.parent / 'provenance.json').read_text())
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), provenance['snapshot_sha256'])
        with gzip.open(source, 'rt', newline='') as f:
            totals = {(r['REF_DATE'] + '-01', r['GEO']): float(r['VALUE'])
                      for r in csv.DictReader(f)
                      if r['Type of electricity generation'] == 'Total all types of electricity generation' and r['VALUE']}
        for row in self.rows['Monthly']:
            self.assertEqual(float(row['total_mwh']), totals[(row['month'], row['province'])])

    def test_reference_period_kpis_from_exported_inputs(self):
        def period(start, end):
            rows = [r for r in self.rows['Monthly'] if r['province'] == 'Alberta' and start <= r['month'] <= end]
            self.assertEqual(len(rows), 12)
            total = sum(float(r['total_mwh']) for r in rows)
            share = 100 * sum(float(r['wind_mwh']) + float(r['solar_mwh']) for r in rows) / total
            return total, share
        current, share = period('2025-10-01', '2026-09-01')
        prior, prior_share = period('2024-10-01', '2025-09-01')
        self.assertAlmostEqual(current / 1e6, 85.274318)
        self.assertAlmostEqual(share, 23.5709712741)
        self.assertAlmostEqual(100 * (current - prior) / prior, -0.4015272565)
        self.assertAlmostEqual(share - prior_share, 2.9866352381)


if __name__ == '__main__':
    unittest.main()
