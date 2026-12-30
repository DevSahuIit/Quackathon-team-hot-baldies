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
print('saved answers:', 'passed' if good else 'FAILED'); sys.exit(not good)
