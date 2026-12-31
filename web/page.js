// The page only shows what the server sends. All prices, labels and sums come from the bill.
const $ = id => document.getElementById(id);
const chat = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
const GROUPS = { 'must pay': 'Prices we found', 'on the way': 'On the way', 'daily spending': 'Daily spending', 'your choice': 'Your choice' };
const NAMES = { exa: 'Exa', tavily: 'Tavily', frankfurter: 'Frankfurter', 'open-meteo-geocoding': 'Open-Meteo', osrm: 'OpenStreetMap roads' };
const KEYS = ['low', 'likely', 'high'];
let guess = [], bill = null, changed = new Set(), choice = {}, busy = false, unsure = false, saver = false;  // saver: the server can look for savings
const opened = new Set(['must pay']), phone = matchMedia('(max-width: 820px)');
phone.onchange = () => { if (bill) draw(); };

function el(tag, cls, ...kids) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  e.append(...kids.filter(k => k !== null && k !== undefined));
  return e;
}
const taken = l => choice[l.id] ?? l.included;

// Two sums: prices with a source are the total, our own estimates stand beside it. Lines the person takes out or puts in are counted here, without asking the server.
function totals() {
  const total = {}, plan = {};
  for (const k of KEYS) { total[k] = plan[k] = 0; for (const l of bill.lines) if (taken(l) && l.likely !== null) (l.label === 'assumed' ? plan : total)[k] += l[k]; }
  return { total, plan };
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
  if (l.offers?.length > 1) more.append(el('ul', 'offers', ...l.offers.map(o => el('li', '', link(new URL(o.url).hostname.replace('www.', ''), o.url), ` ${rs(o.rs)} a person`))));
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
    b.onchange = () => { choice[l.id] = b.checked; changed = new Set([l.id]); draw(l.id); };
    more.append(el('label', '', b, 'Count this'));
  }
  if (l.id === 'room' && bill.hotels && bill.hotels.all.length) more.append(hotels());
  d.append(more);
  const out = [d];
  if (l.deal) more.prepend(el('p', '', l.deal));
  const early = l.id === 'flight_out' && bill.fit?.sooner;
  if (early) {
    const b = el('button', '', 'Take the morning flight'); b.type = 'button'; b.onclick = () => send('morning flight there');
    out.push(el('p', 'deal', `${early.airline} at ${early.leaves} lands ${early.hours} hours earlier, for ${rs(Math.abs(early.extra))} a person ${early.extra < 0 ? 'less' : 'more'}. `, +early.leaves.slice(0, 2) < 12 ? b : null));
  }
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
  const s = $('bill'), pics = $('sights'), t = bill.trip, { total, plan } = totals();
  const day = (d, o) => new Date(d + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', ...o });
  s.replaceChildren(
    el('h2', '', guess.length ? el('b', '', 'First guess for ') : null, `${t.from} to ${t.to}, ${day(t.go)} to ${day(t.back, { year: 'numeric' })}`),
    el('p', 'sum', total.likely ? rs(total.likely) : 'No price found'),
    el('p', 'between', (total.likely ? `For ${bill.covers}. Every price here has its page, found through Produck.` : 'No page gave a price.') + (guess.length ? ` Say ${guess.map(g => ({ dates: 'your dates', people: 'who travels' })[g]).filter(Boolean).join(' and ')}, and it gets closer.` : '')),
    dials(t), budget(total, plan));
  if (phone.matches) s.append(pics); else s.before(pics);  // on a phone the price comes first
  const none = [...bill.missing, ...(bill.unpriced || [])];
  if (saver && total.likely) { const b = el('button', 'cut', 'Make it cheaper'); b.type = 'button'; b.onclick = () => send('Can we make it cheaper?'); s.querySelector('.dials').append(b); }
  if (none.length) s.append(el('p', 'gap', 'No price for: ' + bill.lines.filter(l => none.includes(l.id)).map(l => l.name).join(', ') + '. Open the line to see why.'));
  const box = el('div', 'lines');
  for (const [g, name] of Object.entries(GROUPS)) {
    const ls = bill.lines.filter(l => l.group === g);
    const sum = ls.filter(l => taken(l) && l.likely !== null).reduce((a, l) => a + l.likely, 0);
    const d = el('details', 'group', el('summary', '', el('span', 'name', name), el('span', 'num', el('span', ls.some(l => changed.has(l.id)) ? 'new' : '', rs(sum)))));
    d.open = opened.has(g);
    d.ontoggle = () => d.open ? opened.add(g) : opened.delete(g);
    for (const l of ls) d.append(...line(l, l).map((n, i) => { if (!i && l.id === open) n.open = true; return n; }));
    box.append(d);
  }
  s.append(box, el('p', 'foot', bill.not_checked.join('. ') + '. Prices move, so look again before you book.'));
  const left = bill.budget && !bill.missing.length ? bill.budget.amount - total.likely - plan.likely : null;
  if (!busy) Bot.set(left === null ? 'idle' : left < 0 ? 'worry' : 'happy');
  Bot.facts(() => facts(total, plan, left));
}

// What Bill says when he is pressed: only things that stand in the bill.
function facts(total, plan, left) {
  const t = bill.trip, nights = Math.round((new Date(t.back) - new Date(t.go)) / 864e5), top = bill.lines.filter(l => taken(l) && l.likely && l.label !== 'assumed').sort((a, b) => b.likely - a.likely)[0];
  return [
    left === null ? '' : left < 0 ? `${rs(-left)} over your budget, with our estimate. One night less or another hotel can help.` : `${rs(left)} of your budget is left, with our estimate counted.`,
    total.likely ? `That is ${rs((total.likely + plan.likely) / t.people)} a person, with our estimate for ${nights} ${nights === 1 ? 'night' : 'nights'}.` : '',
    top ? `The biggest part is ${top.name}: ${rs(top.likely)}.` : '',
  ].filter(Boolean);
}

// People and nights: each press sends the same words that a person would type.
function dials(t) {
  const nights = Math.round((new Date(t.back) - new Date(t.go)) / 864e5);
  const dial = (n, one, many, less, more, least) => {
    const b = (sign, label, text, off) => { const x = el('button', '', sign); x.type = 'button'; x.disabled = off; x.setAttribute('aria-label', label); x.onclick = () => send(text); return x; };
    return el('div', 'dial', b('\u2212', `One ${one} less`, less, n <= least), el('span', '', el('b', '', String(n)), ' ' + (n === 1 ? one : many)), b('+', `One ${one} more`, more, false));
  };
  return el('div', 'dials', dial(t.people, 'person', 'people', `What if we are ${t.people - 1}?`, `What if we are ${t.people + 1}?`, 1), dial(nights, 'night', 'nights', 'One night less', 'One more night', 1));
}

// The budget as a bar: prices with a page, our estimate beside them, and the mark that the person can move.
function budget(total, plan) {
  const all = total.likely + plan.likely, has = bill.budget?.amount, top = Math.ceil(Math.max(all, has || 0) * 1.35 / 5000) * 5000, part = v => (v / top * 100).toFixed(2) + '%';
  const real = el('i', 'real'), ours = el('i', 'ours'), text = el('p', 'budget'), mark = el('input', 'mark');
  real.style.width = part(total.likely); ours.style.width = part(plan.likely);
  const write = v => {
    const left = v - all; text.className = 'budget' + (v && left < 0 && !bill.missing.length ? ' over' : '');
    mark.classList.toggle('unset', !v); text.textContent = !v ? 'What can you spend? Move the mark.' : bill.missing.length ? `Budget ${rs(v)}: a price is missing, so I cannot say` : left < 0 ? `${rs(-left)} over your budget of ${rs(v)}` : `${unsure ? 'Would fit' : 'Fits'} your budget of ${rs(v)}, ${rs(left)} left${unsure ? ', if these prices hold' : ''}`;
  };
  Object.assign(mark, { type: 'range', min: 0, max: top, step: 1000, value: has || top });
  mark.setAttribute('aria-label', 'Your budget');
  mark.oninput = () => { write(+mark.value); mark.setAttribute('aria-valuetext', rs(+mark.value)); };
  mark.onchange = () => { if (+mark.value >= 1000) send(`My budget is ${mark.value}`); };
  write(has);
  return el('div', 'money', text, el('div', 'bar', real, ours, mark),
    el('p', 'key', el('span', 'real', `Prices found on web pages ${rs(total.likely)}`), el('span', 'ours', `Our own estimate ${rs(plan.likely)} (${rs(plan.low)} to ${rs(plan.high)}), not in the price`)));
}

// Places and dishes with free pictures, first on the page. One appears when it has loaded, so there are no empty boxes. Pressing one opens it large, with its author and licence.
let shown = null;
const link = (text, href) => { const a = el('a', '', text); a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer'; return a; };
const large = src => src.replace(/\/\d+px-/, '/960px-');
async function look(to) { try { const r = await (await fetch('/sights?to=' + encodeURIComponent(to))).json(), first = r.see.findIndex(c => / beach$/i.test(c.name)); if (first > 0) r.see.unshift(...r.see.splice(first, 1)); return r; } catch { return { see: [], eat: [] }; } }
function picture(c, src, ready) {
  const i = el('img'); i.alt = ''; i.referrerPolicy = 'no-referrer'; i.onload = ready;
  i.onerror = () => { if (i.src !== c.img) i.src = c.img; };
  i.src = src; return i;
}
function open(list, k) {
  const v = $('view'), c = list[k = (k + list.length) % list.length], b = (cls, label, text, f) => { const x = el('button', cls, text); x.type = 'button'; x.setAttribute('aria-label', label); x.onclick = f; return x; };
  const near = c.near ? b('near', c.near, 'Find a hotel near here', () => { v.close(); send(c.near); }) : null;
  v.replaceChildren(el('div', 'frame', picture(c, large(c.img)), b('prev', 'Picture before', '\u2039', () => open(list, k - 1)), b('next', 'Next picture', '\u203a', () => open(list, k + 1)), b('shut', 'Close', '\u00d7', () => v.close())),
    el('div', 'about', el('b', '', c.name), el('p', '', c.what), c.fee ? el('p', '', 'Entry: ' + c.fee) : null, near,
      el('p', 'credit', 'Picture: ', link(c.author, c.file), ', ', c.licence_url ? link(c.licence, c.licence_url) : c.licence, '. Texts from ', link('Wikivoyage', 'https://en.wikivoyage.org/wiki/' + encodeURIComponent(shown || c.to)), ' and Wikidata.')));
  v.onkeydown = e => { if (e.key === 'ArrowRight') open(list, k + 1); if (e.key === 'ArrowLeft') open(list, k - 1); };
  v.onclick = e => { if (e.target === v) v.close(); };
  if (!v.open) v.showModal();
}
async function sights(to) {
  if (to === shown) return;
  shown = to; $('sights').replaceChildren();
  const r = await look(to), list = [];
  if (to !== shown) return;
  for (let i = 0; i < Math.max(r.see.length, r.eat.length); i++) { if (r.see[i]) list.push(r.see[i]); if (r.eat[i] && i < 4) list.push({ ...r.eat[i], dish: true }); }  // places and dishes by turns
  const row = el('div', 'strip'); $('sights').append(row);
  list.forEach((c, k) => {
    const b = el('button', 'pic', picture(c, c.img, e => { b.hidden = false; const small = e.target; if (!k && small.src === c.img) { const big = picture(c, large(c.img), () => { if (big.src !== c.img) small.replaceWith(big); }); } }), el('span', '', c.name)); b.type = 'button'; b.hidden = true; b.onclick = () => open(list, k);
    row.append(b);
  });
}
// Four places to begin with, each with its own picture.
async function ideas() {
  const all = await Promise.all(['Goa', 'Jaipur', 'Srinagar', 'Kochi'].map(async to => [to, (await look(to)).see[0]]));
  for (const [to, c] of all) if (c) {
    const b = el('button', 'pic', picture(c, c.img, () => { b.hidden = false; }), el('span', '', to)); b.type = 'button'; b.hidden = true; b.title = `${c.name}. Picture: ${c.author}, ${c.licence}`; b.onclick = () => send(`I'm planning ${to}`);
    $('ideas').append(b);
  }
  const by = all.filter(x => x[1]).map(([, c]) => [link(c.author, c.file), ', ']).flat().slice(0, -1);
  if (by.length) $('ideas').append(el('p', 'credit', 'Pictures from Wikimedia Commons: ', ...by));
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
  $('tips').replaceChildren(...list.map(t => { const b = el('button', '', /^\d{4,}$/.test(t) ? rs(+t) : t); b.type = 'button'; b.onclick = () => send(t); return b; }));
}
// The kinds of trip with their real prices, as buttons. The names are what the person would type.
function kinds(list) {
  const box = el('div', 'kinds');
  for (const x of list) {
    const same = x.same_as && list.find(y => y.style === x.same_as);
    const b = el('button', '', el('b', '', x.name[0].toUpperCase() + x.name.slice(1)), el('span', '', same ? `same as ${same.name}` : x.total === null ? x.why || 'no price yet' : rs(x.total)),
      el('span', x.over ? 'over' : '', same || x.fits === null ? '' : x.fits ? 'fits, with our estimate' : `${rs(x.over)} over, with our estimate`));
    b.type = 'button'; b.title = x.why; b.onclick = () => send(x.name); box.append(b);
  }
  $('tips').replaceChildren(box);
}
// Ways to spend less, each with what it really saves. The words come from the server, a press sends them.
function cheaper(list) {
  const now = totals().total.likely;
  $('tips').replaceChildren(el('div', 'save', ...list.map((x, i) => {
    const b = el('button', '', el('b', '', `${i + 1}. ${x.label[0].toUpperCase()}${x.label.slice(1)}`), el('span', 'less', `${rs(x.saves)} less`),
      el('span', 'note', (x.total < now ? `${rs(x.total)} in all` : `${rs(x.total)} in all, but no car to pay`) + (x.note ? `. ${x.note[0].toUpperCase()}${x.note.slice(1)}` : '')));
    b.type = 'button'; b.title = x.note || ''; b.onclick = () => send(x.say); return b;
  })));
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

const ASK = { dates: ['8 to 12 January', 'Next weekend'], people: ['Just me', 'A couple', 'Family of 4', '3 friends'], elder: ['Yes', 'No'], budget: ['50000', '80000', '150000', 'Not sure'],
  wish: ['No early flight', 'Evening flight back', 'No wishes'] };
let opening = null;
let early = null, next = null;  // the first question, shown while the search still runs, and an answer typed before the search is over
async function send(text) {
  text = text.trim();
  if (text && busy && early && !next) { next = { text, bubble: say('me', text) }; $('text').value = ''; tips([]); $('form').querySelector('button').disabled = true; return; }
  if (!text || busy) return;
  busy = true; $('form').querySelector('button').disabled = true; tips([]); document.body.classList.add('busy'); Bot.set('look');
  if ($('text').value.trim() === text || !next) $('text').value = '';  // keep what was typed after an early answer
  if (next) { $('log').append(next.bubble); next = null; } else say('me', text);  // typed early: its bubble is already there
  early = null;
  const box = el('details', 'steps'); box.hidden = true; $('log').append(box);
  $('work').textContent = 'Searching';
  const look = setInterval(async () => {
    try { const p = await (await fetch('/progress?chat=' + chat)).json(); if (busy && p.early && !early) { early = say('it', p.early); tips(ASK.budget); $('form').querySelector('button').disabled = false; }
      if (busy && p.services.length) { $('work').textContent = progress(p.services); Bot.write(p.services.reduce((a, x) => a + x.answered, 0) / 3); steps(box, p.steps, false); $('log').scrollTop = 1e9; } } catch { /* the answer itself will say what is wrong */ }
  }, 700);
  try {
    const res = await fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ chat, text, off: [...off], choice }) });
    if (!res.ok) throw new Error();
    const r = await res.json();
    clearInterval(look); steps(box, r.steps, true);
    changed = new Set(r.changed.map(c => c.id));
    choice = r.choice; unsure = r.unsure; saver = Array.isArray(r.cheaper); guess = r.guess || [];
    if (r.bill) { bill = r.bill; draw(); sights(bill.trip.to); $('text').placeholder = 'Answer, or ask "what if"'; }
    if (r.afresh) { bill = null; choice = {}; $('bill').replaceChildren(); }
    const words = r.cheaper?.length ? r.text.replace(/^\d\. .*\n/gm, '') : r.text;  // the numbered ways stand on the buttons
    if (early) early.textContent = words; else early = say('it', words);  // the full reply takes the place of the early question
    if (r.sort) { order = r.sort; opening = 'room'; }
    if (r.no_credits) say('bad', 'Produck says the credits are used up, so some prices could not be searched.');
    $('work').textContent = done(r);
    if (r.services.length) rows(r.services);
    found(r.found || []);
    tips(!r.bill ? [] : (r.question === 'hotel' ? [...(r.pair || []), 'No preference'] : ASK[r.question]) || [`What if we are ${r.bill.trip.people + 1}?`, 'One more night', r.bill.trip.hotel ? 'Another hotel' : r.bill.trip.style === 'comfort' ? 'Usual trip' : 'Comfort trip']);
    if (r.choices?.length) kinds(r.choices);
    if (r.cheaper?.length) cheaper(r.cheaper);
    $('log').scrollTop = 1e9;
  } catch {
    clearInterval(look);
    say('bad', 'The answer did not arrive. Check that the program is running, then send it again.');
    early?.remove();
    if (next) { next.bubble.remove(); next = null; }  // an early answer makes no sense without the trip
    $('text').value = text; $('work').textContent = '';
  }
  busy = false; early = null; document.body.classList.remove('busy'); if (bill) draw(opening); else Bot.set('idle'); opening = null; $('form').querySelector('button').disabled = false; $('text').focus({ preventScroll: true });
  if (next) send(next.text);
}

$('form').onsubmit = e => { e.preventDefault(); send($('text').value); };
ideas();
rows([]);
