"""python3 tests/test_saved.py : answers are kept and read back, bad ones are not kept, the key is not in the file. Offline."""
import io, json, os, sys, tempfile, urllib.request
from pathlib import Path
sys.path[:0] = [str(Path(__file__).parent.parent)]
os.environ['PRODUCK_API_KEY'] = 'secret-test-key'
from tripbill import services as S
S.SAVED = Path(tempfile.mkdtemp()); live = []
def fake(status):
    def f(req, timeout): live.append(1); return io.BytesIO(json.dumps(dict(status=status, body={'results': [{'url': 'https://a.in/x', 'content': 'hi'}]})).encode())
    return f
urllib.request.urlopen = fake(200)
os.environ['TRIPBILL'] = 'save'; a = S.tavily('q')
os.environ['TRIPBILL'] = 'saved'; b, other = S.tavily('q'), S.tavily('another question')
urllib.request.urlopen = fake(404); os.environ['TRIPBILL'] = 'save'; S.tavily('bad')
files = list(S.SAVED.iterdir())
good = a == b == [('https://a.in/x', 'hi')] and other is None and len(live) == 2 and len(files) == 1 and 'secret-test-key' not in files[0].read_text()
# one address of Produck hangs: the other is taken, stays first, and the lookup is done once
import socket
n, tried, dead, true = [], [], {'1.1.1.1'}, (socket.getaddrinfo, socket.create_connection)
class Line:
    def settimeout(self, t): self.t = t
def connect(where, timeout):
    tried.append(where[0])
    if where[0] in dead: raise TimeoutError
    return Line()
socket.getaddrinfo, socket.create_connection = lambda *a: n.append(1) or [(0, 0, 0, '', (x, 443)) for x in ('1.1.1.1', '2.2.2.2')], connect
S._addresses.clear(); one = S._connect(('p.dev', 443), 20); S._connect(('p.dev', 443), 20)
good = good and tried == ['1.1.1.1', '2.2.2.2', '2.2.2.2'] and len(n) == 1 and one.t == 20
dead.add('2.2.2.2')
try: S._connect(('p.dev', 443)); good = False
except TimeoutError: good = good and 'p.dev' not in S._addresses  # both are down: look up again next time
socket.getaddrinfo, socket.create_connection = true
print('saved answers:', 'passed' if good else 'FAILED'); sys.exit(not good)
