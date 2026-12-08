"""Validate editable PBIR JSON against Microsoft's published schemas.

Requires network on first run. This does not replace Power BI Desktop validation.
"""
import json
from pathlib import Path
import urllib.request
import warnings
import jsonschema

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'tools/schema_cache'
CACHE.mkdir(exist_ok=True)


def load_schema(url):
    import hashlib
    path = CACHE / (hashlib.sha256(url.encode()).hexdigest() + '.json')
    if path.exists():
        return json.loads(path.read_text())
    data = json.load(urllib.request.urlopen(url.replace('schema.embedded.json', 'schema-embedded.json'), timeout=30))
    path.write_text(json.dumps(data))
    return data


def main():
    paths = list((ROOT / 'powerbi/Electricity.Report').rglob('*.json')) + list((ROOT / 'powerbi/Electricity.Report').rglob('*.pbir'))
    for path in paths:
        value = json.loads(path.read_text())
        if '$schema' not in value:
            continue
        schema = load_schema(value['$schema'])
        with warnings.catch_warnings():
            warnings.simplefilter('ignore', DeprecationWarning)
            resolver = jsonschema.RefResolver(base_uri=value['$schema'], referrer=schema,
                                              handlers={'https':load_schema})
        jsonschema.Draft7Validator(schema, resolver=resolver).validate(value)
        print('PASS',path.relative_to(ROOT))
    model = json.loads((ROOT / 'powerbi/Electricity.SemanticModel/model.bim').read_text())['model']
    names = {t['name']: {c['name'] for c in t['columns']} for t in model['tables']}
    for r in model['relationships']:
        assert r['fromColumn'] in names[r['fromTable']]
        assert r['toColumn'] in names[r['toTable']]
    print('PASS model relationships and JSON structure; Desktop load/refresh still required')


if __name__ == '__main__':
    main()
