"""Validate a public StatCan snapshot, analyze it in SQLite, and export report data."""
from __future__ import annotations

import argparse
import csv
import hashlib
import gzip
import json
from pathlib import Path
import sqlite3
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GEOGRAPHIES = ('Canada', 'Alberta', 'Saskatchewan', 'British Columbia', 'Ontario')
FUELS = {
    'Total all types of electricity generation': 'Total',
    'Hydraulic turbine': 'Hydro',
    'Nuclear steam turbine': 'Nuclear',
    'Total electricity production from combustible fuels': 'Combustible',
    'Wind power turbine': 'Wind', 'Solar': 'Solar',
    'Tidal power turbine': 'Tidal', 'Other types of electricity generation': 'Other',
}
SOURCE_COLUMNS = ['REF_DATE', 'GEO', 'Class of electricity producer',
                  'Type of electricity generation', 'UOM', 'SCALAR_FACTOR',
                  'VALUE', 'STATUS', 'VECTOR']


def write_csv(path, rows, columns=None):
    rows = list(rows)
    if not columns:
        columns = list(rows[0])
    path.parent.mkdir(parents=True, exist_ok=True)
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'wt' if path.suffix == '.gz' else 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=columns, lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def select_snapshot(full_table):
    """Retain source fields verbatim; exclude producer subclasses and overlapping fuels."""
    return [{k: r[k] for k in SOURCE_COLUMNS} for r in full_table
            if r['REF_DATE'] >= '2016-01' and r['GEO'] in GEOGRAPHIES
            and r['Class of electricity producer'] == 'Total all classes of electricity producer'
            and r['Type of electricity generation'] in FUELS]


def normalize(rows):
    seen, output = set(), []
    for r in rows:
        month, province, fuel = r['REF_DATE'], r['GEO'], FUELS[r['Type of electricity generation']]
        key = (month, province, fuel)
        if key in seen:
            raise ValueError(f'Duplicate observation: {key}')
        seen.add(key)
        if r['UOM'] != 'Megawatt hours' or r['SCALAR_FACTOR'] != 'units':
            raise ValueError(f'Unexpected unit or multiplier: {key}')
        status, raw = r['STATUS'], r['VALUE']
        # Suppression and unavailable values remain null, not zero.
        value = None if status in ('x', '..') or raw == '' else float(raw)
        if value is not None and value < 0:
            raise ValueError(f'Negative generation: {key}')
        output.append({'month': month + '-01', 'province': province, 'fuel': fuel,
                       'generation_mwh': value, 'status': status, 'vector': r['VECTOR']})
    if not output:
        raise ValueError('Empty snapshot')
    return output


def build(snapshot=None):
    snapshot = snapshot or ROOT / 'data/source/generation_snapshot.csv.gz'
    opener = gzip.open if snapshot.suffix == '.gz' else open
    with opener(snapshot, 'rt' if snapshot.suffix == '.gz' else 'r', encoding='utf-8-sig', newline='') as f:
        observations = normalize(csv.DictReader(f))
    out = ROOT / 'data/processed'
    out.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(out / 'electricity.sqlite')
    db.row_factory = sqlite3.Row
    db.executescript('DROP TABLE IF EXISTS generation; CREATE TABLE generation '
                     '(month TEXT, province TEXT, fuel TEXT, generation_mwh REAL, '
                     'status TEXT, vector TEXT, PRIMARY KEY(month,province,fuel));')
    db.executemany('INSERT INTO generation VALUES (:month,:province,:fuel,:generation_mwh,:status,:vector)', observations)
    db.executescript((ROOT / 'sql/analysis.sql').read_text())
    db.commit()
    monthly = [dict(r) for r in db.execute('SELECT * FROM monthly_metrics ORDER BY province, month')]
    fuel = [dict(r) for r in db.execute("SELECT * FROM generation WHERE fuel != 'Total' ORDER BY province,month,fuel")]
    quality = [dict(r) for r in db.execute('SELECT * FROM reconciliation ORDER BY province,month')]
    if any(r['reported_components'] != r['expected_components'] for r in quality):
        raise ValueError('Missing expected component observations; inspect data quality')
    # Values are rounded to whole MWh by the provider; allow a small rounding residual.
    # Provider totals and components occasionally differ. Preserve both and flag
    # the discrepancy; never silently overwrite official values to force a match.
    for row in quality:
        row['reconciliation_flag'] = int(row['residual_mwh'] is None or abs(row['residual_mwh']) > 10)
    write_csv(out / 'monthly_metrics.csv', monthly)
    write_csv(out / 'generation_by_fuel.csv', fuel)
    write_csv(out / 'data_quality.csv', quality)
    write_csv(out / 'observations.csv', observations)
    metadata = {'table': '25-10-0015-01', 'first_month': min(r['month'] for r in monthly),
                'last_month': max(r['month'] for r in monthly), 'geographies': list(GEOGRAPHIES),
                'observations': len(observations), 'monthly_rows': len(monthly),
                'missing_values': sum(r['generation_mwh'] is None for r in observations),
                'flagged_province_months': sum(r['reconciliation_flag'] for r in quality),
                'max_reconciliation_residual_mwh': max(abs(r['residual_mwh']) for r in quality),
                'snapshot_sha256': hashlib.sha256(snapshot.read_bytes()).hexdigest()}
    (out / 'quality_summary.json').write_text(json.dumps(metadata, indent=2) + '\n')
    db.close()
    payload = {'metadata': metadata, 'monthly': monthly, 'fuel': fuel}
    docs = ROOT / 'docs'
    docs.mkdir(exist_ok=True)
    compact = {'metadata': metadata, 'monthly_columns': list(monthly[0]),
               'monthly_rows': [list(r.values()) for r in monthly],
               'fuel_columns': ['month', 'province', 'fuel', 'generation_mwh'],
               'fuel_rows': [[r[k] for k in ['month', 'province', 'fuel', 'generation_mwh']] for r in fuel]}
    (docs / 'data.json').write_text(json.dumps(compact, separators=(',', ':'), allow_nan=False))
    template = (ROOT / 'src/dashboard.html').read_text()
    (docs / 'index.html').write_text(template.replace('__DASHBOARD_DATA__', json.dumps(compact, separators=(',', ':'), allow_nan=False)))
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--official-zip', type=Path, help='Optionally replace the snapshot from the official StatCan download')
    args = parser.parse_args()
    if args.official_zip:
        with zipfile.ZipFile(args.official_zip) as z:
            import io
            rows = csv.DictReader(io.StringIO(z.read('25100015.csv').decode('utf-8-sig')))
            write_csv(ROOT / 'data/source/generation_snapshot.csv.gz', select_snapshot(rows), SOURCE_COLUMNS)
    print(json.dumps(build(), indent=2))
