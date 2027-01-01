"""Tools that run on Produck's shared account, such as flight search or Google Maps: run('IGNAV_FLIGHTS_SEARCH_ONE_WAY_FARES', {...}, 9).

They are not open to an API key, only to the Produck program on a computer that is linked to an account. So all of this is an extra:
without the program, or when it does not answer in time, run() gives None and the bill is made as it is without it."""
import atexit, hashlib, json, os, queue, re, subprocess, threading, time
from pathlib import Path
from . import services as S

PROGRAM = Path(os.environ.get('PRODUCK_HOME') or '~/.produck').expanduser() / 'bin' / 'produck'
ON = [False]  # the page turns it on. A test never does, so it cannot spend anything
FAILED = {}  # service: (time, whether the account is empty) of its last failed call. So "nothing found" and "could not look" stay two different things
_lock, _wait, _it, _n = threading.Lock(), {}, [None], [0]


def _read(p):
    """Hand every answer to the one who waits for it."""
    for row in p.stdout:
        try: o = json.loads(row)
        except ValueError: continue
        box = _wait.pop(o.get('id'), None) if isinstance(o, dict) else None
        if box: box.put(o)


def _send(p, method, params, seconds=None):
    """seconds: wait so long for the answer. None: a notice, nobody answers."""
    box = queue.Queue()
    with _lock:
        _n[0] += 1; i = _n[0]
        if seconds is not None: _wait[i] = box
        p.stdin.write(json.dumps({'jsonrpc': '2.0', 'method': method, 'params': params, **({} if seconds is None else {'id': i})}) + '\n'); p.stdin.flush()
    if seconds is None: return None
    try: return box.get(timeout=max(.1, seconds))
    except queue.Empty: _wait.pop(i, None); return None


_start = threading.Lock()


def _program(seconds):
    """The running program, started once. None when this computer does not have it."""
    with _start:
        p = _it[0]
        if p and p.poll() is None: return p
        if not PROGRAM.exists(): return None
        p = subprocess.Popen([str(PROGRAM), 'mcp'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        atexit.register(p.terminate); threading.Thread(target=_read, args=(p,), daemon=True).start()
        if not _send(p, 'initialize', dict(protocolVersion='2025-06-18', capabilities={}, clientInfo=dict(name='tripbill', version='1')), seconds): p.terminate(); return None
        _send(p, 'notifications/initialized', {}); _it[0] = p
        return p


def start():
    """Turn it on, and start the program before the first question: that takes a second or two."""
    ON[0] = True
    try: return bool(_program(15))
    except OSError: return False


def _file(tool, args): return S.SAVED / ('app-' + hashlib.sha256(json.dumps([tool, args], sort_keys=True).encode()).hexdigest()[:20] + '.json')


def empty():
    """The linked account had no credits in the last two minutes. Produck asks not to try again at once."""
    return any(hard and time.time() - at < 120 for at, hard in FAILED.values())


def down(service):
    """This service could not be asked just now: 'google', 'ignav', 'serpapi'."""
    return empty() or service in FAILED and time.time() - FAILED[service][0] < 40


def whole(text):
    """The data in an answer. Produck cuts a long one at 50,000 characters: then the entries of its first list that arrived complete, marked as cut."""
    read = json.JSONDecoder().raw_decode
    try: return read(text)[0]
    except ValueError:
        m = re.search(r'"(\w+)":\s*\[(?=\s*\{)', text)
        if not m or 'cut this result' not in text[-200:]: raise
        rows, i = [], m.end()
        while True:
            while text[i:i + 1] in (' ', ',', '\n'): i += 1
            try: row, i = read(text, i)
            except ValueError: break
            rows.append(row)
        if not rows: raise
        return {m[1]: rows, 'cut': True}


def _old(answer, day):
    """An answer from before, with its day on it."""
    return dict(answer, kept=day) if isinstance(answer, dict) and day else answer


def run(tool, args, seconds=9):
    """The answer of a tool as data, or None."""
    file = _file(tool, args)
    kept = lambda: _old(*S.last(file.name)) if not tool.startswith('GOOGLE_MAPS') else None  # places change slowly and Google asks not to store them
    if S.mode() == 'mix' and file.exists(): o = json.loads(file.read_text()); return _old(o['answer'], o['at'][:10])
    if S.mode() == 'saved' and (file.exists() or not (tool.startswith('GOOGLE_MAPS') and S.asks())):
        if not file.exists(): return None
        o = json.loads(file.read_text()); return _old(o['answer'], o.get('at', '')[:10])  # TRIPBILL_ASK=live: places are asked for, prices are not
    if not ON[0]: return None
    if empty(): return kept()
    t0, out, why = time.time(), None, None
    try:
        p = _program(seconds)
        if not p: return kept()  # nobody was asked
        r = _send(p, 'tools/call', dict(name='produck_run_app_tool', arguments=dict(tool=tool, arguments=args)), seconds - (time.time() - t0))
        text = ''.join(c.get('text', '') for c in ((r or {}).get('result') or {}).get('content', []))
        if text.startswith('Produck ran ') and '{' in text: out = whole(text[text.index('{'):])
        else: why = text[:200] or 'no answer in time'
    except (OSError, ValueError) as e: why = type(e).__name__
    if out is None: FAILED[tool.split('_')[0].lower()] = (time.time(), 'out of credits' in (why or '').lower())
    else: FAILED.pop(tool.split('_')[0].lower(), None)
    with S._lock: S.CALLS.append(dict(service=tool.split('_')[0].lower(), seconds=round(time.time() - t0, 1), ok=out is not None, status=200 if out is not None else 0, why=why))
    if out is not None and S.mode() in ('save', 'mix') or out is not None and tool.startswith('GOOGLE_MAPS') and S.mode() == 'saved': S.SAVED.mkdir(exist_ok=True); file.write_text(json.dumps(dict(tool=tool, asked=args, at=time.strftime('%Y-%m-%d %H:%M'), answer=out), ensure_ascii=False))
    if out is None: return kept()
    if not tool.startswith('GOOGLE_MAPS'): S.remember(file.name, dict(tool=tool, asked=args, answer=out))
    return out
