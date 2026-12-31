"""Place and dish cards for an Indian destination. Standard library only, no keys."""
import difflib, gzip, html, json, math, re, sys, time, urllib.error, urllib.parse, urllib.request
UA = "trip-page-test/0.1"
CALLS = []
def get(url, **p):
    u = url + "?" + urllib.parse.urlencode(p)
    r = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    t = time.time()
    for tries in range(5):
        try:
            with urllib.request.urlopen(r, timeout=20) as f:
                b = f.read(); b = gzip.decompress(b) if f.headers.get("Content-Encoding") == "gzip" else b
            break
        except urllib.error.HTTPError as e:      # obey the server, never retry early
            wait = int(e.headers.get("Retry-After") or 5 * (tries + 1)); print("HTTP", e.code, "Retry-After", e.headers.get("Retry-After"), e.read()[:300], file=sys.stderr)
            if e.code not in (429, 503) or tries == 4 or wait > 180: raise
            time.sleep(wait + 1)
    CALLS.append((urllib.parse.urlparse(url).netloc, round(time.time() - t, 2))); time.sleep(6)
    return json.loads(b)
def api(host, **p):
    return get(f"https://{host}/w/api.php", action="query", format="json", formatversion=2, redirects=1, **p)
WV, WP, CO = "en.wikivoyage.org", "en.wikipedia.org", "commons.wikimedia.org"

def wikitext(title):
    d = api(WV, titles=title, prop="revisions|pageprops|coordinates", rvprop="content", rvslots="main", ppprop="wikibase_item")
    p = d["query"]["pages"][0]
    if p.get("missing"): return None
    c = (p.get("coordinates") or [{}])[0]
    return {"title": p["title"], "text": p["revisions"][0]["slots"]["main"]["content"],
            "qid": p.get("pageprops", {}).get("wikibase_item"), "lat": c.get("lat"), "lon": c.get("lon")}
def section(t, name):
    m = re.search(r"^==\s*%s\s*==\s*$(.*?)(?=^==[^=]|\Z)" % name, t, re.S | re.M)
    return m[1] if m else ""
def templates(t, names):
    for m in re.finditer(r"\{\{\s*(%s)\s*(?=\|)" % "|".join(names), t, re.I):
        d, i = 0, m.start()
        while i < len(t):                       # balanced braces
            if t[i:i+2] == "{{": d += 1; i += 2
            elif t[i:i+2] == "}}":
                d -= 1; i += 2
                if d == 0: break
            else: i += 1
        body, parts, depth, cur = t[m.end():i-2], [], 0, ""
        for tok in re.split(r"(\{\{|\}\}|\[\[|\]\]|\|)", body):
            if tok in ("{{", "[["): depth += 1
            if tok in ("}}", "]]"): depth -= 1
            if tok == "|" and depth == 0: parts.append(cur); cur = ""
            else: cur += tok
        parts.append(cur)
        yield {k.strip().lower(): v.strip() for k, _, v in (x.partition("=") for x in parts) if v.strip()}
def plain(s):
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s); s = re.sub(r"\[\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"\{\{[^{}]*\}\}|<!--.*?-->|<[^>]+>|'{2,}", "", s, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(s)).strip()
def short(s, n=170):
    s = plain(s)
    if len(s) <= n: return s
    c = s[:n]; e = c.rfind(". ")
    return c[:e+1] if e > 50 else c.rsplit(" ", 1)[0] + "..."
norm = lambda s: re.sub(r"[^a-z0-9]", "", re.sub(r"\(.*?\)|,.*", "", s.lower()))

SKIP = re.compile(r"\b(city|town|state|district|division|tehsil|railway|station|airport|constituency|university|college|school|institute|hospital|stadium|company|bank|festival|village|suburb|neighbou?rhood|port in|river|dynasty|kingdom|tv|organi[sz]ation|court|refinery|shipyard|mall|metro|diocese|archdiocese|battle|siege|coast|coastline|catholic|denomination|region|municipal|metropolitan|hotel|theatre|cinema|residential|locality|human settlement|earthquake|attack|bombing)\b", re.I)
def nearby(page, area):
    where = (f"?item wdt:P131* wd:{page['qid']} . VALUES ?cls {{ wd:Q570116 wd:Q40080 wd:Q57821 wd:Q1785071 wd:Q16970 wd:Q33506 wd:Q23397 wd:Q16560 wd:Q44539 wd:Q34038 wd:Q46169 wd:Q839954 wd:Q2977 wd:Q22698 wd:Q17715832 }} ?item wdt:P31 ?cls ."
             if area else
             f"SERVICE wikibase:around {{ ?item wdt:P625 ?loc . bd:serviceParam wikibase:center \"Point({page['lon']} {page['lat']})\"^^geo:wktLiteral ; wikibase:radius \"15\" . }}")
    q = f"""SELECT ?item ?itemLabel ?itemDescription ?links (SAMPLE(?img) AS ?image) (SAMPLE(?c) AS ?coord) (SAMPLE(?t) AS ?title) WHERE {{
 {where} ?item wdt:P18 ?img ; wikibase:sitelinks ?links . OPTIONAL {{ ?item wdt:P625 ?c }}
 OPTIONAL {{ ?a schema:about ?item ; schema:isPartOf <https://en.wikipedia.org/> ; schema:name ?t }}
 SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}
 GROUP BY ?item ?itemLabel ?itemDescription ?links ORDER BY DESC(?links) LIMIT 60"""
    out = []
    for b in get("https://query.wikidata.org/sparql", format="json", query=q)["results"]["bindings"]:
        v = {k: x["value"] for k, x in b.items()}
        m = re.match(r"Point\((\S+) (\S+)\)", v.get("coord", ""))
        out.append({"qid": v["item"].rsplit("/", 1)[1], "name": v["itemLabel"], "desc": v.get("itemDescription", ""), "links": int(v["links"]),
                    "file": urllib.parse.unquote(v["image"].rsplit("/", 1)[1]).replace("_", " "), "title": v.get("title"),
                    "lat": float(m[2]) if m else None, "lon": float(m[1]) if m else None})
    return out
def wp_pages(titles):
    """title -> page (follows redirects and spelling variants); 50 titles in one request"""
    if not titles: return {}
    d = api(WP, titles="|".join(titles[:50]), prop="pageimages|description|pageprops|extracts|coordinates", colimit=50, piprop="name", pilicense="free", pilimit=50,
            ppprop="wikibase_item|disambiguation", exintro=1, explaintext=1, exsentences=2, exlimit=20)["query"]
    back = {}
    for r in d.get("normalized", []) + d.get("redirects", []): back[r["from"]] = r["to"]
    pages = {p["title"]: p for p in d.get("pages", []) if not p.get("missing") and "disambiguation" not in p.get("pageprops", {})}
    out = {}
    for t in titles:
        x = t
        for _ in range(3): x = back.get(x, x)
        if x in pages: out[t] = pages[x]
    return out
BADPIC = re.compile(r"\b(map|sign|logo|flag|locator|plan|ticket|board|plaque|coat of arms|seal|diagram|stamp|portrait)\b", re.I)
KIND = re.compile(r"\b(beach|church|cathedral|basilica|temple|mosque|fort|palace|museum|lake|garden|park|sanctuary|waterfall|falls|island|stepwell|cenotaph|tomb|gurdwara|market|dam|zoo)", re.I)
def with_districts(page):
    """Big cities keep their listings in sub-pages linked from the Regionlist template, such as Kochi/Fort Kochi."""
    if len(re.findall(r"\{\{\s*see\b", page["text"], re.I)) >= 4: return
    names = list(dict.fromkeys(re.findall(r"region\d+name\s*=\s*\[\[([^|\]]+)", page["text"])))
    if not names: return
    d = api(WV, titles="|".join(names[:12]), prop="revisions", rvprop="content", rvslots="main")
    for p in d.get("query", {}).get("pages", []):
        if p.get("revisions"): page["see"] = page.get("see", "") + section(p["revisions"][0]["slots"]["main"]["content"], "See") + "\n"
def places(page, area, n=6):
    if not area: with_districts(page)
    cand = nearby(page, area); byq = {c["qid"]: c for c in cand}; byn = {norm(c["name"]): c for c in reversed(cand)}
    byn.update({norm(c["title"]): c for c in reversed(cand) if c["title"]})
    ls = list(templates(section(page["text"], "See") + "\n" + page.get("see", "") + section(page["text"], "Do"), ["see", "do", "listing", "marker"]))
    found = {}; rest = []
    for i, l in enumerate(ls):
        nm = plain(l.get("name", ""));  c = byq.get(l.get("wikidata")) or byn.get(norm(nm))
        if not c and nm:                         # spelling variants, safe because all candidates are close by
            k = difflib.get_close_matches(norm(nm), list(byn), 1, 0.84); c = byn[k[0]] if k else None
        if c: found.setdefault(c["qid"], (i, l, c))
        elif nm: rest.append((i, l, nm))
    pg = wp_pages([x for _, l, nm in rest for x in ([l["wikipedia"]] if l.get("wikipedia") else [nm, f"{nm}, {page['title']}"])][:50])
    city = page["title"].split("/")[0].lower()
    for i, l, nm in rest:
        p = pg.get(l.get("wikipedia", "")) or pg.get(f"{nm}, {page['title']}") or pg.get(nm)
        # a bare name match must mention the city or state, else it can be another place with the same name
        co = (p or {}).get("coordinates")
        if p and page["lat"] and not (co and abs(co[0]["lat"] - page["lat"]) < 0.4 and abs(co[0]["lon"] - page["lon"]) < 0.4): continue   # else a Mysuru statue shows up for Hampi
        if p and (l.get("wikipedia") or city in (p.get("extract", "") + p.get("description", "")).lower()):
            q = p.get("pageprops", {}).get("wikibase_item"); c = byq.get(q) or {"qid": q, "name": p["title"], "desc": p.get("description", ""), "links": 1, "file": p.get("pageimage"), "title": p["title"], "lat": l.get("lat"), "lon": l.get("long")}
            found.setdefault(q, (i, l, c))
    pool = []
    for i, l, c in found.values():
        f = l.get("image") or c["file"]
        if f and c["qid"] != page["qid"]: pool.append((3 + math.log2(1 + c["links"]) - 0.04 * i, c, l, f))
    for c in cand:
        if c["qid"] not in found and c["qid"] != page["qid"] and c["desc"] and (area or not SKIP.search(c["name"] + " " + re.split(r"\b(?:in|near|located|situated|on|at)\b", c["desc"])[0])):
            pool.append((math.log2(1 + c["links"]), c, {}, c["file"]))
    pool.sort(key=lambda x: -x[0]); out = []; seen = set(); kinds = {}
    for s, c, l, f in pool:
        if f in seen or not re.search(r"\.(jpe?g|png|webp)$", f, re.I): continue
        if BADPIC.search(re.sub(r"[_\-.]", " ", f)): continue
        k = KIND.search(c["name"] + " " + c["desc"]); k = k[1].lower() if k else c["name"]; k = {"cathedral": "church", "basilica": "church"}.get(k, k)
        if kinds.get(k, 0) >= 2: continue        # variety: at most two of one kind
        kinds[k] = kinds.get(k, 0) + 1
        seen.add(f); out.append({"name": plain(l.get("name", "")) or c["name"], "fact": short(l["content"]) if l.get("content") else c["desc"], "price": plain(l.get("price", "")) or None,
            "price_seen": l.get("lastedit"), "lat": l.get("lat") or c["lat"], "lon": l.get("long") or c["lon"], "file": f, "from": "wikivoyage" if l else "wikidata", "links": c["links"], "score": round(s, 1)})
        if len(out) == n: break
    return out

CUISINE = {"Goa": "Goan", "Rajasthan": "Rajasthani", "Kerala": "Kerala", "Jammu and Kashmir": "Kashmiri", "Punjab": "Punjabi", "Gujarat": "Gujarati", "Maharashtra": "Maharashtrian", "Karnataka": "Karnataka", "Tamil Nadu": "Tamil", "West Bengal": "Bengali", "Odisha": "Odia", "Assam": "Assamese", "Bihar": "Bihari", "Sikkim": "Sikkimese", "Telangana": "Telangana", "Andhra Pradesh": "Telugu", "Uttar Pradesh": "Uttar Pradeshi"}
FOOD = re.compile(r"\b(dish|dessert|bread|flatbread|snack|curry|stew|pudding|sweet|dumpling|pancake|cake|soup|pastry|meatball|meatballs|kebab|sausage|biryani|noodle|breakfast|street food|delicacy|meal|confection|rice|lentil|lamb|chicken|fish|food)s?\b", re.I)
NOTDISH = re.compile(r"\b(cuisine|culinary|surname|species|genus|plant|restaurant|city|spice|condiment|drink|liquor|grain|pulse|animal|brand|people|staple|seafood|preparation|taxon|seed|family)s?\b", re.I)
def dishes(page, state, n=4):
    texts = [section(page["text"], "Eat")]
    if state and state != page["title"]:
        s = wikitext(state)
        if s: texts.append(section(s["text"], "Eat"))
    names = []; region = "|".join({re.escape(x) for x in (state, CUISINE.get(state, state), state.split()[-1])})
    for t in texts:
        prose = re.sub(r"\{\{\s*eat.*?\n\}\}", "", t, flags=re.S | re.I)
        for m in re.finditer(r"'''?([^'\n]{3,40}?)'''?|\[\[(?!File|Image)([^|\]]{3,40})", prose):
            x = plain(m[1] or m[2]).strip(" .,:;"); x = x[:1].upper() + x[1:]
            if x and x not in names: names.append(x)
    cat = CUISINE.get(state, state)
    d = api(WP, generator="search", gsrsearch=f'incategory:"{cat} cuisine"', gsrlimit=50, gsrnamespace=0, prop="pageimages|description|extracts", exintro=1, explaintext=1, exsentences=2, exlimit=20, piprop="name", pilicense="free", pilimit=50)
    incat = {p["title"]: p for p in d.get("query", {}).get("pages", [])}
    low = " ".join(plain(t) for t in texts).lower(); order = {}
    for t in incat:                                  # category dish named in the Eat text
        b = re.sub(r" \(.*\)", "", t).lower(); m = re.search(r"\b%s\b" % re.escape(b), low)
        if m: order[t] = m.start()
    got = wp_pages(names[:20]); out = []; seen = set()
    def add(p, why):
        ds = p.get("description") or ""; f = p.get("pageimage")
        first = p.get("extract", "")
        if not re.search("India|" + region, ds) and not re.search(region, first): return   # Yahni -> Macedonian stew
        if not f or not f.isascii() and not re.search(region, f): return
        if p["title"] in seen or not FOOD.search(ds) or NOTDISH.search(ds) or not re.search(r"\.(jpe?g|png|webp)$", f, re.I): return
        seen.add(p["title"]); out.append({"name": re.sub(r" \(.*\)", "", p["title"]), "fact": ds, "file": f.replace("_", " "), "why": why})
    for x in names:
        if x in got: add(got[x], "named in Wikivoyage Eat text")
    for t in sorted(order, key=order.get): add(incat[t], "category + Eat text")
    if len(out) < n and d.get("query"):
        for p in sorted(incat.values(), key=lambda p: p.get("index", 99)):
            if re.search(state.split()[0][:5] + "|" + cat[:5], p.get("description") or "", re.I): add(p, "category + region in description")
    return out[:n]

FREE = re.compile(r"^(CC BY(-SA)? \d|CC0|Public domain|PDM|No restrictions|CC-BY|FAL)", re.I)
def credit(cards):
    files = ["File:" + c["file"] for c in cards]
    d = api(CO, titles="|".join(files), prop="imageinfo", iiprop="url|extmetadata|mime|size", iiurlwidth=330, iiextmetadatalanguage="en",
            iiextmetadatafilter="Artist|Attribution|LicenseShortName|LicenseUrl|AttributionRequired")["query"]
    back = {r["from"]: r["to"] for r in d.get("normalized", []) + d.get("redirects", [])}; pg = {p["title"]: p for p in d["pages"]}
    ok = []
    for c, f in zip(cards, files):
        for _ in range(2): f = back.get(f, f)
        ii = (pg.get(f, {}).get("imageinfo") or [None])[0]
        if not ii: continue                       # not on Commons: may be local fair use, drop
        m = {k: v["value"] for k, v in ii["extmetadata"].items()}; lic = m.get("LicenseShortName", "")
        if not FREE.match(lic): continue
        who = plain(m.get("Attribution") or m.get("Artist") or "") or ""
        if not who and not re.match(r"CC0|Public|PDM|No restr", lic): continue   # cannot credit it, so do not use it
        who = who or "Wikimedia Commons"
        c.update(img=ii["thumburl"], w=ii["thumbwidth"], h=ii["thumbheight"], page=ii["descriptionurl"], licence=lic, licence_url=m.get("LicenseUrl"), credit=f"{who[:60]} / {lic}")
        ok.append(c)
    return ok
def trip(dest):
    page = wikitext(dest)
    if not page: 
        s = api(WV, list="search", srsearch=dest, srlimit=1)["query"]["search"]; page = wikitext(s[0]["title"]) if s else None
        if not page: return None
    q = f"""SELECT ?s ?sLabel ?self WHERE {{ VALUES ?k {{ wd:Q12443800 wd:Q467745 }} wd:{page['qid']} wdt:P131* ?s . ?s wdt:P31 ?k .
      BIND(?s = wd:{page['qid']} AS ?self) SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }} LIMIT 1"""
    b = get("https://query.wikidata.org/sparql", format="json", query=q)["results"]["bindings"]
    state = b[0]["sLabel"]["value"] if b else ""; area = bool(b) and b[0]["self"]["value"] == "true"
    pl = places(page, area, 8); di = dishes(page, state, 6) if state else []
    ok = credit(pl + di)
    return {"title": page["title"], "state": state, "places": [c for c in ok if "from" in c][:6], "dishes": [c for c in ok if "why" in c][:4]}
if __name__ == "__main__":
    # python3 tools/make_cards.py Goa Udaipur ... : add these destinations to tripbill/cards.json
    import pathlib
    out = pathlib.Path(__file__).parent.parent / "tripbill" / "cards.json"
    # The cards were corrected by hand afterwards, so a place that is already there is left alone. Take it out of cards.json first to renew it.
    for x in sys.argv[1:]:
        if out.exists() and x in json.loads(out.read_text()): print(x, 'is there already, left alone'); continue
        try: r = trip(x)
        except Exception as e: print(x, "failed:", type(e).__name__, e, flush=True); continue
        if not r: print(x, "no page", flush=True); continue
        keep = lambda c: {"name": c["name"], "what": c["fact"], "price": c.get("price"), "price_seen": c.get("price_seen"), "img": c["img"].split("?")[0], "file": c["page"], "author": c["credit"].rsplit(" / ", 1)[0], "licence": c["licence"], "licence_url": c.get("licence_url"), "lat": c.get("lat"), "lon": c.get("lon")}
        d = json.loads(out.read_text()) if out.exists() else {}
        d[x] = {"see": [keep(c) for c in r["places"]], "eat": [keep(c) for c in r["dishes"]]}
        out.write_text(json.dumps(d, ensure_ascii=False, indent=1))
        print(x, len(d[x]["see"]), len(d[x]["eat"]), flush=True)
