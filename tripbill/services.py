"""Calls to services through Produck. Standard library only. The key never leaves this file."""
import json, os, re, threading, time, urllib.error, urllib.request
from pathlib import Path

BASE = 'https://agentic.tryproduck.com/api/v1/'
KEY_FILE = Path('~/.config/agent-secrets/produck_key').expanduser()
CALLS = []  # one entry per call: service, seconds, ok. The page shows it live, the gate counts it.
_lock = threading.Lock()


def key():
    k = os.environ.get('PRODUCK_API_KEY') or (KEY_FILE.read_text().strip() if KEY_FILE.exists() else '')
    if not k:
        raise SystemExit('Set PRODUCK_API_KEY (create one in the Produck dashboard).')
    return k


def call(route, args, timeout=20):
    """Return the answer of the service, or None. A busy service gets one more try."""
    body = json.dumps({'route_id': route, **args}).encode()
    head = {'Authorization': f'Bearer {key()}', 'Content-Type': 'application/json', 'User-Agent': 'tripbill/0.1'}
    t0, out, status = time.time(), None, 0
    for wait in (0, 1):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(BASE + 'call', body, head), timeout=timeout) as r:
                reply = json.loads(r.read())
            status, out = reply.get('status', 200), reply.get('body')
        except urllib.error.HTTPError as e:
            status, out = e.code, None
        except (OSError, ValueError):
            status, out = 0, None
        if status not in (0, 429, 502, 503, 504):
            break
    good = status == 200 and isinstance(out, (dict, list))
    with _lock:
        CALLS.append(dict(service=route.split(':')[0], seconds=round(time.time() - t0, 1), ok=good, status=status))
    return out if good else None


def _pages(reply, field):
    return [(x['url'], re.sub(r'[ \t\r\n]+', ' ', x.get(field) or '')) for x in (reply or {}).get('results', [])]


def exa(query, n=5, chars=6000, domains=None):
    body = {'query': query, 'numResults': n, 'contents': {'text': {'maxCharacters': chars}}}
    if domains:
        body['includeDomains'] = domains
    return _pages(call('exa:post:/search', {'body': body}), 'text')


def tavily(query, n=8, domains=None):
    body = {'query': query, 'max_results': n}
    if domains:
        body['include_domains'] = domains
    return _pages(call('tavily:post:/search', {'body': body}), 'content')


def rate(cur):
    """Rupees for one unit of `cur`, or None."""
    r = call('frankfurter:get:/rate/{base}/{quote}', {'path_params': {'base': cur, 'quote': 'INR'}})
    return r.get('rate') if isinstance(r, dict) else None


def locate(place):
    """(latitude, longitude) of a place in India, or None."""
    r = call('open-meteo-geocoding:get:/v1/search', {'query': {'name': place, 'count': '5', 'countryCode': 'IN'}})
    hits = [x for x in (r or {}).get('results', []) if x.get('country_code') == 'IN'] if isinstance(r, dict) else []
    return (hits[0]['latitude'], hits[0]['longitude']) if hits else None
