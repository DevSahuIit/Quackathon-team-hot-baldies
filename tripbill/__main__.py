"""python3 -m tripbill Delhi Goa 2027-01-08 2027-01-12 2 [budget] [--json]"""
import json, sys
from .bill import make


def show(b):
    t = b['trip']
    print(f"\n{t['from']} to {t['to']}, {t['go']} to {t['back']}, {t['people']} people, {t['rooms']} room(s)")
    group = None
    for x in b['lines']:
        if x['group'] != group:
            group = x['group']; print(' ', group.upper())
        num = f"{x['likely']:>8,}  ({x['low']:,} to {x['high']:,})" if x['likely'] is not None else 'not found'
        print(f"    {x['name']:<38}{num:<34}{x['label']:<11}{'' if x['included'] else '[off] '}{x['note']}")
    s = b['total']
    print(f"  TOTAL{' without ' + ', '.join(b['missing']) if b['missing'] else ''}: {s['likely']:,} ({s['low']:,} to {s['high']:,}). For {b['covers']}, prices with a source.\n  ALSO PLAN FOR: {b['plan']['likely']:,} ({b['plan']['low']:,} to {b['plan']['high']:,}), our own estimates")
    if b['budget']:
        print('  Budget:', {True: 'yes, it fits', False: 'no, it does not fit', None: 'cannot say, a line is missing'}[b['budget']['fits']])


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if x != '--json']
    b = make(*a[:4], int(a[4]), *(int(x) for x in a[5:6]))
    print(json.dumps(b, ensure_ascii=False, indent=1)) if '--json' in sys.argv else show(b)
