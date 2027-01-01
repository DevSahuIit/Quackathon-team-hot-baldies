"""The page: python3 -m tripbill.serve, then open http://127.0.0.1:8000

TRIPBILL=saved works without credits. "off" in a message switches a service off, to show what the others do then."""
import json
import mimetypes
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from . import apps, around, bill, find, hear, loop, services as S, sights, talk

WEB = Path(__file__).parent.parent / 'web'
CHATS, OFF, one_at_a_time = {}, set(), threading.Lock()
real_call = S.call


def call(route, args, timeout=12):
    name = route.split(':')[0]
    if name in OFF:
        S.CALLS.append(dict(service=name, seconds=0, ok=False, status=0, why='switched off'))
        return None
    return real_call(route, args, timeout)


S.call = call


def answer(m):
    text, chat, off = str(m.get('text', ''))[:300], str(m.get('chat', ''))[:40], {x for x in m.get('off', []) if x in ('exa', 'tavily')}
    with one_at_a_time:
        if off != OFF:
            OFF.clear(); OFF.update(off); bill.MEMO.clear()  # ask again, so that the change can be seen
        if chat not in CHATS:
            if len(CHATS) > 200:
                CHATS.pop(next(iter(CHATS)))
            CHATS[chat] = talk.start()
        CHATS[chat]['first'] = m.get('first') is True  # ask before the search
        S.CALLS.clear(); loop.NOW.clear()
        try:
            choice = m.get('choice')
            r = talk.say(CHATS[chat], text, choice if isinstance(choice, dict) else None)
        except ValueError as e:
            r = dict(text=str(e), question=None, bill=CHATS[chat]['bill'], changed=[], calls=0)
        finally:
            CHATS[chat]['early'] = None  # the full answer is here, or there is none
        r['services'], r['steps'] = tally(), list(loop.NOW)
        open_ = CHATS[chat].get('open')
        r['found'] = find.used(r['bill'] and r['bill']['trip'], bool(open_) and isinstance(open_[2], list) and any(o.get('by') for o in open_[2]))  # which services were found for a need, tried or refused, and why
        t = CHATS[chat]['trip']
        r['known'] = {k: str(t[k]) if k in ('go', 'back') else t[k] for k in ('from', 'to', 'go', 'back', 'people', 'budget', 'style')}; r['told'] = sorted(CHATS[chat]['told'])
        r['choice'], r['unsure'] = CHATS[chat]['choice'], CHATS[chat]['unsure']
        r['saved'] = S.mode() == 'saved'
        r['no_credits'] = S.no_credits() or apps.empty()
        return r


def tally():
    out = {}
    for c in list(S.CALLS):
        x = out.setdefault(c['service'], dict(service=c['service'], answered=0, refused=0, why=None))
        x['answered' if c['ok'] else 'refused'] += 1
        if not c['ok']:
            x['why'] = 'switched off' if c['why'] == 'switched off' else 'no saved answer' if c['why'] == 'not saved' else 'out of credits' if c['status'] == 402 else 'no answer'
    return list(out.values())


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind='application/json'):
        body = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        for k, v in (('Content-Type', kind), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'), ('X-Content-Type-Options', 'nosniff')):
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        return self.headers.get('Host', '').split(':')[0] in ('127.0.0.1', 'localhost')

    def do_GET(self):
        if not self.local():
            return self.send(403, {'error': 'only on this computer'})
        path = self.path.split('?')[0]
        if path == '/progress':
            return self.send(200, dict(services=tally(), steps=list(loop.NOW), early=(CHATS.get(parse_qs(urlsplit(self.path).query).get('chat', [''])[0]) or {}).get('early')))
        if path in ('/ways', '/around'):  # after the bill: other ways to travel, and what is near the hotel
            q = parse_qs(urlsplit(self.path).query); state = CHATS.get(q.get('chat', [''])[0])
            if not state: return self.send(200, [])
            try: return self.send(200, around.ways(dict(state), one_at_a_time) if path == '/ways' else around.near(dict(state), q.get('kind', [''])[0]))
            except (KeyError, TypeError, ValueError, AttributeError): return self.send(200, [])  # the bill stands without them
        if path == '/hear':
            if hear.ready(): threading.Thread(target=hear.load, daemon=True).start()  # so that the first sentence does not wait for the model
            return self.send(200, dict(ready=hear.ready()))
        if path == '/sights':
            to = parse_qs(urlsplit(self.path).query).get('to', [''])[0][:60]
            return self.send(200, sights.look(to))
        file = (WEB / (path.lstrip('/') or 'index.html')).resolve()
        if WEB.resolve() not in file.parents or not file.is_file():
            return self.send(404, {'error': 'not found'})
        self.send(200, file.read_bytes(), {'.woff2': 'font/woff2'}.get(file.suffix) or (mimetypes.guess_type(file.name)[0] or 'text/plain') + '; charset=utf-8')

    def do_POST(self):
        if self.local() and self.path == '/hear' and self.headers.get('Content-Type') == 'audio/l16' and hear.ready():  # this type is stopped by the browser too, when another site sends it
            try: return self.send(200, dict(text=hear.words(self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 2 * hear.RATE * hear.LONGEST)))))
            except Exception as e: print('hear:', type(e).__name__, e, file=sys.stderr); return self.send(500, {'error': 'I could not hear that.'})  # the model can fail to load: the page then says so
        # only this page may ask: a JSON body from another site is stopped by the browser
        if not self.local() or self.path != '/say' or 'application/json' not in self.headers.get('Content-Type', ''):
            return self.send(404, {'error': 'not found'})
        try:
            m = json.loads(self.rfile.read(min(int(self.headers.get('Content-Length', 0)), 5000)))
            self.send(200, answer(m if isinstance(m, dict) else {}))
        except ValueError:
            self.send(400, {'error': 'I could not read that message.'})

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = int(os.environ.get('PORT') or (sys.argv[1] if len(sys.argv) > 1 else 8000))
    if S.mode() != 'saved':
        S.key()
        S.REMEMBER[0] = S.mode() == 'live'; threading.Thread(target=S.warm, daemon=True).start(); threading.Thread(target=apps.start, daemon=True).start()
    print(f'Open http://127.0.0.1:{port}' + ('  (saved answers, not live)' if S.mode() == 'saved' else ''))
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
