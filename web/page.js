// The page only shows what the server sends. All prices, labels and sums come from the bill.
const $ = id => document.getElementById(id);
const chat = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
const GROUPS = { 'must pay': 'Must pay', 'daily spending': 'Daily spending', 'your choice': 'Your choice', reserve: 'Reserve' };
const NAMES = { exa: 'Exa', tavily: 'Tavily', frankfurter: 'Frankfurter', 'open-meteo-geocoding': 'Open-Meteo', osrm: 'OpenStreetMap roads' };
const KEYS = ['low', 'likely', 'high'];
let guess = [], bill = null, changed = new Set(), choice = {}, busy = false, unsure = false;
const opened = new Set(['must pay']);

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter(k => k !== null && k !== undefined));
  return e;
}
const taken = l => choice[l.id] ?? l.included;

// Lines the person takes out or puts in change the total and the 10% reserve here, without asking the server.
function totals() {
  const on = bill.lines.filter(l => l.id !== 'reserve' && taken(l) && l.likely !== null);
  const reserve = {}, total = {};
  for (const k of KEYS) { const s = on.reduce((a, l) => a + l[k], 0); reserve[k] = Math.floor((s + 5) / 10); total[k] = s + reserve[k]; }
  return { reserve, total };
}

function line(l, v) {
  const d = el('details', 'line'), found = l.likely !== null, on = taken(l);
  if (!on) d.classList.add('out');
  const num = el('span', 'num', el('span', changed.has(l.id) ? 'new' : '', found ? rs(v.likely) : '\u2013'));
  d.append(el('summary', '', el('span', 'name', l.name), el('span', 'how ' + (found ? l.label : 'none'), found ? l.label : 'no price'), num));

  const more = el('div', 'more');
  if (found) more.append(el('p', '', `Between ${rs(v.low)} and ${rs(v.high)}.`));
  const [note, airport] = l.note.split('DIFFERENT AIRPORT: ');
  more.append(el('p', '', note));
  if (l.quote) more.append(el('p', '', 'The page says: ', el('q', '', l.quote)));
  if (/^https?:\/\//.test(l.source || '')) {
    const a = el('a', '', 'Open the page at ' + new URL(l.source).hostname.replace('www.', ''));
    a.href = l.source; a.target = '_blank'; a.rel = 'noopener noreferrer';
    more.append(el('p', '', a));
  }
  const fit = bill.fit && (l.id === 'flight_out' ? bill.fit.out : l.id === 'flight_back' ? bill.fit.back : null);
  if (fit) more.append(el('p', 'fit', `For ${bill.fit.who} I would take ${fit.name}` + (fit.why.length ? `: ${fit.why.join(', ')}.` : '.')), el('p', '', bill.fit.ask[0]));
  const times = l.id === 'flight_out' ? bill.flight_times.out : l.id === 'flight_back' ? bill.flight_times.back : [];
  if (times.length) more.append(el('p', '', 'Some direct flights that day:'), el('ul', '', ...times.map(f => el('li', '', `${f.leaves} ${f.frm} to ${f.lands} ${f.to}, ${f.airline}`))));
  if (l.group === 'your choice') {
    const b = el('input', 'switch'); b.type = 'checkbox'; b.checked = on;
    b.onchange = () => { choice[l.id] = b.checked; changed = new Set(['reserve']); draw(l.id); };
    more.append(el('label', '', b, 'Count this in the total'));
  }
  if (l.id === 'room' && bill.hotels && bill.hotels.all.length) more.append(hotels());
  d.append(more);
  const out = [d];
  if (l.nearby) {
    const date = /^\d{4}-/.test(l.nearby) ? new Date(l.nearby + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long' }) : null;
    out.push(el('p', date ? 'warn' : 'warn near', date ? `Not your day: this price is for ${date}.` : `Prices from other nights, ${l.nearby}.`));
  }
  if (airport) out.push(el('p', 'warn', airport.trim()));
  return out;
}

// The hotels this price could be read for, in the order the person wants. Taking one sends its name as a message.
let order = 'price';
const ORDER = { price: h => h.rs, distance: h => h.away ? h.away.km : 1e9, rating: h => -(h.rating || 0) };
function hotels() {
  const box = el('div', 'hotels'), by = el('div', 'by', 'Sort by '), { sight, all } = bill.hotels;
  for (const k of Object.keys(ORDER)) { const b = el('button', k === order ? 'on' : '', k); b.type = 'button'; b.onclick = () => { order = k; draw('room'); }; by.append(b, ' '); }
  box.append(by);
  for (const h of [...all].sort((a, b) => ORDER[order](a) - ORDER[order](b))) {
    const take = el('button', '', h.name === bill.trip.hotel ? 'Taken' : 'Take'); take.type = 'button'; take.disabled = h.name === bill.trip.hotel; take.onclick = () => send('Take ' + h.name);
    const facts = [`${rs(h.rs)} a night on ${new Date(h.day + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long' })}`, h.away ? `${h.away.km} km from ${sight}, ${h.away.minutes} min ${h.away.by}` : '', h.rating ? `${h.rating} out of 10 on Expedia` : 'no rating'].filter(Boolean).join(', ');
    box.append(el('div', 'hotel', el('span', '', el('b', '', h.name), el('br'), facts), take));
  }
  return box;
}

function draw(open) {
  document.body.classList.remove('start');
  const s = $('bill'), t = bill.trip, { reserve, total } = totals();
  const day = (d, o) => new Date(d + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', ...o });
  s.replaceChildren(
    el('h2', '', guess.length ? el('b', '', 'First guess for ') : null, `${t.from} to ${t.to}, ${day(t.go)} to ${day(t.back, { year: 'numeric' })}, ${t.people} ${t.people === 1 ? 'person' : 'people'}`),
    guess.length ? el('p', 'sum range', `${rs(Math.floor(total.low / 1000) * 1000)} to ${rs(Math.ceil(total.high / 1000) * 1000)}`) : el('p', 'sum', rs(total.likely)),
    el('p', 'between', guess.length ? `Most likely ${rs(total.likely)}. Say your dates and who travels, and it gets closer.` : `Likely total. It could be ${rs(total.low)} to ${rs(total.high)}.`));
  if (bill.missing.length) s.append(el('p', 'gap', 'No price found, so not in this total: ' + bill.lines.filter(l => bill.missing.includes(l.id)).map(l => l.name).join(', ') + '.'));
  if (bill.unpriced?.length) s.append(el('p', 'gap', 'Not in this total: ' + bill.lines.filter(l => bill.unpriced.includes(l.id)).map(l => l.name).join(', ') + '. Open the line to see why.'));
  const part = bill.flights_and_room;
  if (!['flight_out', 'flight_back', 'room'].some(x => bill.missing.includes(x))) {
    const i = el('i'); i.style.width = 100 * part / total.likely + '%';
    const bar = el('div', 'split', i); bar.setAttribute('aria-hidden', 'true');
    const read = bill.lines.every(l => !['flight_out', 'flight_back', 'road_out', 'road_back', 'room'].includes(l.id) || l.label !== 'assumed');  // with a service off, the room can be a guess
    s.append(bar, el('p', 'halves', el('span', '', `${bill.trip.road ? 'Road and room' : 'Flights and room'} ${rs(part)}${read ? ', from web prices' : ''}`), el('span', '', `The rest ${rs(total.likely - part)}, mostly our estimates`)));
  }
  if (bill.budget) {
    const left = bill.budget.amount - total.likely;
    s.append(el('p', 'budget' + (left < 0 ? ' over' : ''), bill.missing.length ? `Budget ${rs(bill.budget.amount)}: a price is missing, so I cannot say` : left < 0 ? `${rs(-left)} over your budget of ${rs(bill.budget.amount)}` : `${unsure ? 'Would fit' : 'Fits'} your budget of ${rs(bill.budget.amount)}, ${rs(left)} left${unsure ? ', if these prices hold' : ''}`));
  }
  const box = el('div', 'lines');
  for (const [g, name] of Object.entries(GROUPS)) {
    const ls = bill.lines.filter(l => l.group === g), v = l => l.id === 'reserve' ? reserve : l;
    const sum = ls.filter(l => taken(l) && l.likely !== null).reduce((a, l) => a + v(l).likely, 0);
    const d = el('details', 'group', el('summary', '', el('span', 'name', name), el('span', 'num', el('span', ls.some(l => changed.has(l.id)) ? 'new' : '', rs(sum)))));
    d.open = opened.has(g);
    d.ontoggle = () => d.open ? opened.add(g) : opened.delete(g);
    for (const l of ls) d.append(...line(l, v(l)).map((n, i) => { if (!i && l.id === open) n.open = true; return n; }));
    box.append(d);
  }
  jump();
  s.append(box, el('p', 'foot', bill.not_checked.join('. ') + '. Prices move, so look again before you book.'));
}

// Places and dishes with free pictures. They come after the bill. A card appears when its picture has loaded, so there are no empty boxes.
let shown = null;
const link = (text, href) => { const a = el('a', '', text); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; };
// The cards are below the bill, so one small link next to the total leads to them once there is something to see.
function jump() {
  if ($('jump') || !document.querySelector('#sights .card')) return;
  const b = el('button', '', 'Places and food'); b.id = 'jump'; b.type = 'button';
  b.onclick = () => $('sights').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  document.querySelector('.between').after(b);
}
async function sights(to) {
  if (to === shown) return;
  shown = to; $('sights').replaceChildren();
  let r;
  try { r = await (await fetch('/sights?to=' + encodeURIComponent(to))).json(); } catch { return; }
  if (to !== shown) return;
  const foot = el('p', 'foot', 'Places and texts from ', link('Wikivoyage', 'https://en.wikivoyage.org/wiki/' + encodeURIComponent(to)), ' and Wikidata, pictures from Wikimedia Commons, some cropped.');
  foot.hidden = true;
  for (const [title, list] of [[`See in ${to}`, r.see], [`Eat in ${to}`, r.eat]]) {
    const row = el('div', 'cards'), part = el('section', '', el('h3', '', title), row);
    part.hidden = true;
    list.forEach((c, i) => {
      const pic = el('img'), what = el('p', 'what', c.what);
      pic.alt = c.name; pic.referrerPolicy = 'no-referrer'; what.title = c.what;
      const card = el('figure', 'card', pic, el('figcaption', '', el('b', '', c.name), what, c.fee ? el('p', 'what', 'Entry: ' + c.fee) : null));
      if (c.near) { const b = el('button', '', 'Stay near here'); b.type = 'button'; b.onclick = () => { send(c.near); $('form').scrollIntoView({ block: 'center' }); };  // on a phone the chat is far above the cards
        card.lastChild.append(b); }
      card.lastChild.append(el('p', 'credit', link(c.author, c.file), ', ', c.licence_url ? link(c.licence, c.licence_url) : c.licence));
      card.style.order = i;
      pic.onload = () => { row.append(card); part.hidden = foot.hidden = false; jump(); };
      pic.src = c.img;
    });
    $('sights').append(part);
  }
  $('sights').append(foot);
}

// One row for each service: what it answered last time, and a switch for the two that search.
const off = new Set();
function rows(list) {
  $('services').replaceChildren(...Object.entries(NAMES).map(([id, name]) => {
    const x = list.find(x => x.service === id);
    const text = off.has(id) ? 'off' : !x ? '' : `${x.answered} answered` + (x.refused ? `, ${x.refused} not (${x.why})` : '');
    if (id !== 'exa' && id !== 'tavily') return el('div', 'row', el('span', '', name), el('span', '', text));
    const b = el('input', 'switch'); b.type = 'checkbox'; b.value = id; b.checked = !off.has(id);
    b.onchange = () => { b.checked ? off.delete(id) : off.add(id); b.previousSibling.textContent = b.checked ? 'on from your next message' : 'off from your next message'; };
    return el('label', '', el('span', '', name), el('span', '', text), b);
  }));
}

// Services the program did not know before: it told Produck what it needs and tried what came back. The newest answer of each service counts.
const STATE = { chosen: 'Chosen', failed: 'Tried, not used', refused: 'Not tried', fallback: 'Our own fallback' };
function found(list) {
  const box = $('found'), needs = [...new Set(list.filter(x => x.state !== 'refused').map(x => x.need))], good = [], none = [];
  const parts = needs.map(need => {
    const last = [...new Map(list.filter(x => x.need === need).map(x => [x.service, x])).values()];
    const newest = list.filter(x => x.need === need && (x.state === 'chosen' || x.state === 'fallback')).pop();
    // two services can answer the same need, such as two exchange rates that agree
    if (newest && newest.state === 'chosen') good.push(`${last.filter(x => x.state === 'chosen').map(x => x.service).join(' and ')} for ${need}`);
    else none.push(`Nothing usable found through Produck for ${need}` + (newest ? `, so our fallback ${newest.service} answered` : ''));
    const order = Object.keys(STATE);
    last.sort((a, b) => order.indexOf(a.state) - order.indexOf(b.state));
    return el('div', '', el('b', '', `Needed: ${need}`), ...last.map(x => el('p', x.state,
      el('span', '', x.service), el('span', '', STATE[x.state] || x.state), el('span', '', x.why + (x.seconds && x.state !== 'refused' ? ` (${x.seconds} s)` : '')))));
  });
  box.replaceChildren(el('summary', '', [...(good.length ? ['Found through Produck: ' + good.join(', ')] : []), ...none].join('. ')), ...parts);
  box.hidden = !needs.length;
}

function tips(list) {
  $('tips').replaceChildren(...list.map(t => { const b = el('button', '', t); b.type = 'button'; b.onclick = () => send(t); return b; }));
}
function say(cls, text) { const p = el('p', cls, text); $('log').append(p); $('log').scrollTop = 1e9; return p; }
// What was asked for the flights, and why it stopped. Open while it searches, folded afterwards.
function steps(box, list, over) {
  const n = list.filter(x => x.stopped).reduce((a, x) => [a[0] + x.searches, a[1] + x.of], [0, 0]);
  const rows = [...new Set(list.map(x => x.leg))].map(leg => el('div', '', el('b', '', leg), ...list.filter(x => x.leg === leg).map(x =>
    el('p', x.stopped ? 'stop' : '', x.stopped ? `Stopped: ${x.stopped}.` : `${x.service}, ${x.asked}: ${x.found ? x.found + '.' : 'asking'}`))));
  const got = list.filter(x => x.answered).length;
  box.replaceChildren(el('summary', '', over ? (got < n[0] ? `Through Produck, ${got} of ${n[1]} flight searches answered` : n[0] < n[1] ? `Through Produck, ${n[0]} of ${n[1]} flight searches were enough` : `Through Produck, all ${n[1]} flight searches were used`) : 'Looking for flights through Produck'), ...rows);
  box.open = !over;
  box.hidden = !list.length;
}
function progress(list) {
  const n = list.reduce((a, x) => a + x.answered, 0);
  return n ? `Searching, ${n} ${n === 1 ? 'answer' : 'answers'} so far` : 'Searching';
}
function done(r) {
  const bad = r.services.filter(x => x.refused && x.why !== 'no saved answer').map(x => (NAMES[x.service] || x.service) + (x.why === 'switched off' ? ' is off' : ' did not always answer'));
  return [r.saved ? 'Saved answers, not live' : '', ...bad].filter(Boolean).join('. ');
}

async function send(text) {
  text = text.trim();
  if (!text || busy) return;
  busy = true; $('form').querySelector('button').disabled = true; $('text').value = ''; tips([]);
  say('me', text);
  const box = el('details', 'steps'); box.hidden = true; $('log').append(box);
  $('work').textContent = 'Searching';
  const look = setInterval(async () => {
    try { const p = await (await fetch('/progress')).json(); if (busy && p.services.length) { $('work').textContent = progress(p.services); steps(box, p.steps, false); $('log').scrollTop = 1e9; } } catch { /* the answer itself will say what is wrong */ }
  }, 700);
  try {
    const res = await fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ chat, text, off: [...off], choice }) });
    if (!res.ok) throw new Error();
    const r = await res.json();
    clearInterval(look); steps(box, r.steps, true);
    changed = new Set(r.changed.map(c => c.id));
    choice = r.choice; unsure = r.unsure; guess = r.guess || [];
    if (r.bill) { bill = r.bill; draw(); sights(bill.trip.to); $('text').placeholder = 'Answer, or ask "what if"'; }
    say('it', r.text);
    if (r.sort) { order = r.sort; draw('room'); }
    if (r.no_credits) say('bad', 'Produck says the credits are used up, so some prices could not be searched.');
    $('work').textContent = done(r);
    if (r.services.length) rows(r.services);
    found(r.found || []);
    const ASK = { dates: ['8 to 12 January', 'Next weekend'], people: ['Just me', 'A couple', 'Family of 4', '3 friends'], elder: ['Yes', 'No'], aim: ['Comfort', 'Low price', 'Both within a budget', 'Business trip'], budget: ['80000', 'No budget'], hotel: [...(r.pair || []), 'No preference'] };
    tips(!r.bill ? ["I'm planning Goa"] : ASK[r.question] || [`What if we are ${r.bill.trip.people + 1}?`, 'One more night', r.bill.trip.hotel ? 'Another hotel' : r.bill.trip.style === 'comfort' ? 'Usual trip' : 'Comfort trip']);
    $('log').scrollTop = 1e9;
  } catch {
    clearInterval(look);
    say('bad', 'The answer did not arrive. Check that the program is running, then send it again.');
    $('text').value = text; $('work').textContent = '';
  }
  busy = false; $('form').querySelector('button').disabled = false; $('text').focus({ preventScroll: true });
}

$('form').onsubmit = e => { e.preventDefault(); send($('text').value); };
tips(["I'm planning Goa"]);
rows([]);
