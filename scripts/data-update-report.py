"""Offline inventory and before/after diff; never fetches, imports or deploys."""
import argparse
import hashlib
import json
from pathlib import Path


def inventory(data):
    years = sorted(data['years'])
    return {'years': years, 'schools': len(data['schools']), 'groups': len(data['groups']),
        'majors': sum(len(g['majors']) for g in data['groups']), 'ranks': len(data['ranks']),
        'beijing_schools': sum(s['province'] == '北京' for s in data['schools']),
        'missing_scores_500_650': {str(y): [s for s in range(500, 651)
            if not any(r['year'] == y and r['score'] == s for r in data['ranks'])] for y in years},
        'groups_without_majors': [g['id'] for g in data['groups'] if not g['majors']],
        'groups_without_history': [g['id'] for g in data['groups'] if not g['history']],
        'unverified_rules': sum(not g['rules_verified'] for g in data['groups'])}


def index(rows, key):
    result = {}
    for row in rows:
        k = key(row)
        if k in result:
            raise ValueError('Duplicate identity: ' + k)
        result[k] = row
    return result


def changes(old, new, key):
    a, b = index(old, key), index(new, key)
    return {'added': sorted(b.keys() - a.keys()), 'removed': sorted(a.keys() - b.keys()),
        'changed': [{'id': k, 'fields': sorted(f for f in a[k].keys() | b[k].keys()
                    if a[k].get(f) != b[k].get(f))}
                    for k in sorted(a.keys() & b.keys()) if a[k] != b[k]]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', default='public/data/core.json')
    p.add_argument('--baseline')
    p.add_argument('--out', required=True)
    args = p.parse_args()
    target = Path(args.out)
    if target.resolve() in {Path(args.data).resolve(), Path(args.baseline).resolve() if args.baseline else None}:
        p.error('Report output must not overwrite source or baseline')
    d = json.loads(Path(args.data).read_text())
    result = {'sha256': hashlib.sha256(Path(args.data).read_bytes()).hexdigest(),
        'inventory': inventory(d), 'status': 'review_required',
        'note': '离线差异报告不证明来源最新、字段正确或已通过发布门禁。'}
    if args.baseline:
        old = json.loads(Path(args.baseline).read_text())
        result['baseline_sha256'] = hashlib.sha256(Path(args.baseline).read_bytes()).hexdigest()
        result['baseline_inventory'] = inventory(old)
        result['changes'] = {name: changes(old[name], d[name], key) for name, key in [
            ('schools', lambda r: r['id']), ('groups', lambda r: r['id']),
            ('ranks', lambda r: str(r['year']) + ':' + str(r['score']))]}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(result['inventory'], ensure_ascii=False))


if __name__ == '__main__':
    main()
