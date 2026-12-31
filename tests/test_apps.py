"""python3 tests/test_apps.py : flights from Ignav as an extra source, and the Produck program that brings them, offline. The rows are written like a real answer of 31 December 2026."""
import copy, datetime as D, json, os, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
from tripbill import apps, bill as B, fares as F, fit, loop, services as S
bad, DAY = [], D.date(2027, 1, 14)


def ok(name, x):
    if not x: bad.append(name); print('FAIL', name)


def row(air, code, no, go, end, rs, stops=0, frm='DEL', to='GOI', day='2027-01-14', **more):
    seg = lambda a, b, x, z: dict(marketing_carrier_code=code, flight_number=no, departure_airport=a, arrival_airport=b, departure_time_local=f'{day}T{x}:00', arrival_time_local=f'{day}T{z}:00')
    legs = [seg(frm, to, go, end)] if not stops else [seg(frm, 'BOM', go, '12:00'), seg('BOM', to, '13:00', end)]
    return dict(dict(bags=None, cabin_class='economy', outbound=dict(carrier=air, duration_minutes=155, segments=legs), price=dict(amount=rs, currency='INR', status='verified'), requires_self_transfer=None), **more)


GOOD = [row('IndiGo', '6E', '357', '19:20', '21:50', 7241), row('Air India', 'AI', '487', '16:00', '18:35', 9540), row('IndiGo', '6E', '320', '08:00', '14:30', 6950, 1)]
page = lambda rows: json.dumps(dict(itineraries=rows))
URL = F.IGNAV + '#DEL-GOI-2027-01-14'
a, fl = F.ignav_table(page(GOOD), 'Delhi', 'Goa', DAY)
ok('every price', [x['rs'] for x in a] == [7241, 9540, 6950])
ok('times only of flights without a stop', [(f['flight'], f['leaves'], f['lands'], f['rs']) for f in fl] == [('6E 357', '19:20', '21:50', 7241), ('AI 487', '16:00', '18:35', 9540)])
one = GOOD[0]
for name, r in {'not verified': dict(one, price=dict(one['price'], status='estimated')), 'dollars': dict(one, price=dict(one['price'], currency='USD')), 'business class': dict(one, cabin_class='business'), 'own change of planes': dict(one, requires_self_transfer=True),
                'another day': row('IndiGo', '6E', '357', '19:20', '21:50', 7241, day='2027-01-15'), 'the other way': row('IndiGo', '6E', '357', '19:20', '21:50', 7241, frm='GOI', to='DEL'), 'another city': row('IndiGo', '6E', '1', '19:20', '21:50', 7241, frm='BOM'),
                'no price': {k: v for k, v in one.items() if k != 'price'}, 'far too low': dict(one, price=dict(one['price'], amount=72))}.items():
    ok(name + ' is refused', F.ignav_table(page([r]), 'Delhi', 'Goa', DAY) == ([], []))
ok('nonsense is refused', F.ignav_table('<html>', 'Delhi', 'Goa', DAY) == ([], []))
c = F.choose([(URL, page(GOOD))], 'Delhi', 'Goa', DAY, 90)
ok('one seller, live, the cheapest first', (c['sellers'], c['likely'], c['live'], c['flights'][0]['flight']) == (1, 6950, True, '6E 357'))
ok('its name in the words', 'at Ignav' in B.deal(c))
both = F.choose([(URL, page(GOOD)), (F.IGNAV + '#DEL-GOX-2027-01-14', page([row('Akasa Air', 'QP', '1', '10:00', '12:30', 7100, to='GOX')]))], 'Delhi', 'Goa', DAY, 90)
ok('both airports of Goa', {f['to'] for f in both['flights']} == {'GOI', 'GOX'} and both['flights'][0]['rs'] == 7100)
p = fit.pick({'out': fl, 'back': [dict(f, frm='GOI', to='DEL') for f in fl]}, 'usual', False, {'GOI': 45})
ok('best value names a real flight with its price', p and p['out']['rs'] in (7241, 9540) and p['out']['name'].startswith(('IndiGo 6E 357', 'Air India AI 487')))

# an extra source: nothing changes when it fails or is slow
CAL = [('https://www.ixigo.com/delhi-goa-flights', 'Delhi to Goa ' + ' '.join(f'{d} Jan ₹{8000 + d}' for d in range(2, 31)))]
S.exa, S.tavily = lambda *a, **k: CAL, lambda *a, **k: CAL
free, real = threading.Event(), F.ignav


def run(ask):
    F.ignav = ask; loop.NOW.clear()
    with ThreadPoolExecutor(9) as pool:
        t = time.time(); r = loop.flight(('Delhi', 'Goa', DAY), lambda: 90, pool.submit); spent = time.time() - t; free.set()
    return r, spent


loop.LIMIT = .5
(pages0, whole0, _), _ = run(real)  # off, as in every test
(pages1, whole1, _), _ = run(lambda *a: None)
free.clear(); (pages2, whole2, _), spent = run(lambda *a: free.wait(5) and None)
ok('off or failed: nothing changes', pages0 == pages1 and whole0 and whole1)
ok('slow: nothing changes, and nobody waits', pages0 == pages2 and whole2 and spent < 2)
(pages3, _, _), _ = run(lambda *a: [(URL, page(GOOD))])
ok('with it there is one seller more', F.choose(pages3, 'Delhi', 'Goa', DAY, 90)['sellers'] == 2)

# the program itself, a small stand-in that speaks the same way
with tempfile.TemporaryDirectory() as d:
    fake = Path(d) / 'produck'; fake.write_text(f'''#!{sys.executable}
import json, sys, time, threading
def tell(i, text): print(json.dumps(dict(jsonrpc='2.0', id=i, result=dict(content=[dict(type='text', text=text)]))), flush=True)
for l in sys.stdin:
    m = json.loads(l); i, a = m.get('id'), (m.get('params') or {{}}).get('arguments', {{}})
    if m['method'] == 'initialize': tell(i, 'hello')
    if m['method'] == 'tools/call':
        n = a['arguments'].get('n')
        if a['tool'] == 'SLOW': continue
        if a['tool'] == 'NO': tell(i, 'Produck could not reach its connection service. Nothing ran.')
        else: threading.Timer(.3 if n == 1 else 0, tell, (i, 'Produck ran X of x on an account.' + json.dumps(dict(n=n)))).start()
'''); fake.chmod(0o755)
    os.environ['TRIPBILL'] = 'live'; apps.PROGRAM = fake
    ok('off: nobody is asked', apps.run('X', dict(n=1)) is None and not apps._it[0])
    ok('it starts', apps.start())
    with ThreadPoolExecutor(3) as pool: ok('each question gets its own answer', [r['n'] for r in pool.map(lambda n: apps.run('X', dict(n=n), 5), (1, 2, 3))] == [1, 2, 3])
    ok('a refusal is no answer', apps.run('NO', {}, 5) is None)
    t = time.time(); ok('a slow one is left', apps.run('SLOW', {}, .4) is None and time.time() - t < 1)
    apps._it[0].terminate(); apps._it[0].wait(); ok('after the program has ended it starts again', (apps.run('X', dict(n=4), 5) or {}).get('n') == 4)
    apps._it[0].terminate(); apps._it[0].wait(); apps._it[0], apps.PROGRAM = None, Path(d) / 'none'
    ok('a computer without it', apps.run('X', dict(n=5)) is None and not apps.start())
print(len(bad), 'wrong'); sys.exit(bool(bad))
