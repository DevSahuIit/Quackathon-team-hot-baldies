// The page only shows what the server sends. All prices, labels and sums come from the bill.
const $ = id => document.getElementById(id);
const chat = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
const GROUPS = { 'must pay': 'Prices we found', 'on the way': 'On the way', 'daily spending': 'Daily spending', 'your choice': 'Your choice' };
const NAMES = { exa: 'Exa', tavily: 'Tavily', frankfurter: 'Frankfurter', 'open-meteo-geocoding': 'Open-Meteo', osrm: 'OpenStreetMap roads' };
const KEYS = ['low', 'likely', 'high'];
let bill = null, changed = new Set(), choice = {}, busy = false, unsure = false, saver = false;  // saver: the server can look for savings
const opened = new Set(['must pay']);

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

const day = (d, o) => new Date(d + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', ...o });
// Everything: each price with its page, our estimates, pictures, people, nights and the budget. One press away from the result.
function draw(open) {
  const s = $('bill'), t = bill.trip, { total, plan } = totals(), pics = $('sights') || el('div');
  pics.id = 'sights';
  s.replaceChildren(
    el('h2', '', `${t.from} to ${t.to}, ${day(t.go)} to ${day(t.back, { year: 'numeric' })}`),
    el('p', 'sum', total.likely ? rs(total.likely) : 'No price found'),
    el('p', 'between', total.likely ? `For ${bill.covers}. Every price here has its page, found through Produck.` : 'No page gave a price.'),
    dials(t), budget(total, plan), pics);
  const none = [...bill.missing, ...(bill.unpriced || [])];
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
  result();
  const left = bill.budget && !bill.missing.length ? bill.budget.amount - total.likely - plan.likely : null;
  Bot.set(left === null ? 'idle' : left < 0 ? 'worry' : 'happy');
  Bot.facts(() => facts(total, plan, left));
}

// What Bille says when pressed: only things that stand in the bill.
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

// What was asked for the flights, and why it stopped.
function steps(box, list) {
  box.replaceChildren(...[...new Set(list.map(x => x.leg))].map(leg => el('div', '', el('b', '', leg), ...list.filter(x => x.leg === leg).map(x =>
    el('p', x.stopped ? 'stop' : '', x.stopped ? `Stopped: ${x.stopped}.` : `${x.service}, ${x.asked}: ${x.found ? x.found + '.' : 'asking'}`)))));
}
function progress(list) {
  const n = list.reduce((a, x) => a + x.answered, 0);
  return n ? `Searching, ${n} ${n === 1 ? 'answer' : 'answers'} so far` : 'Searching';
}
function done(r) {
  const bad = r.services.filter(x => x.refused && x.why !== 'no saved answer').map(x => (NAMES[x.service] || x.service) + (x.why === 'switched off' ? ' is off' : ' did not always answer'));
  return [r.saved ? 'Saved answers, not live' : '', ...bad].filter(Boolean).join('. ');
}


// ---- One thing at a time. A view is one screen: start, ask, wait, result, ways or full.
const view = () => document.body.dataset.view;
const tried = new Set();
let picked = '';  // the note of the saving that was chosen, shown with the new total
const cap = x => x && x[0].toUpperCase() + x.slice(1);
let asking = null, known = null, told = [], last = null, reply = '';
function show(v) {
  if (view() !== v && v !== 'full' && view() !== 'full') { const s = $('stage'); s.classList.remove('in'); void s.offsetWidth; s.classList.add('in'); }
  document.body.dataset.view = v; $('result').hidden = v !== 'result'; scrollTo(0, 0);
}
const button = (cls, text, f, ...kids) => { const b = el('button', cls, text, ...kids); b.type = 'button'; b.onclick = f; return b; };
// At most two short sentences of the reply. All of it stands under "More".
function short(text) { return text.replace(/^\d\. .*$/gm, '').trim().split(/(?<=[.!?])\s+(?=[A-Z\u20b9])/).slice(0, 2).join(' '); }

function weekends(month) {  // the next four long weekends that are at least six days away, or those of one month
  const d = new Date(); d.setHours(12); d.setDate(d.getDate() + 6);
  if (month && month !== d.getMonth() + 1) { d.setFullYear(d.getFullYear() + (month < d.getMonth() + 1), month - 1, 1); }
  while (d.getDay() !== 5) d.setDate(d.getDate() + 1);
  return [0, 1, 2, 3].map(() => { const a = new Date(d), b = new Date(d); b.setDate(b.getDate() + 3); d.setDate(d.getDate() + 7);
    const m = x => x.toLocaleDateString('en-GB', { month: 'long' }); return `${a.getDate()}${m(a) === m(b) ? '' : ' ' + m(a)} to ${b.getDate()} ${m(b)}`; });
}
// The question, its buttons as [what stands on it, what it sends], and how a bare answer is written out when a value is changed later.
const ASKS = {
  to: { q: 'Where do you want to go?', a: () => [], hint: 'Goa, Tokyo, Ooty', full: x => 'to ' + x },
  from: { q: 'Where do you start?', a: () => ['Delhi', 'Mumbai', 'Bengaluru', 'Hyderabad'].filter(x => x !== known?.to).map(x => [x, 'from ' + x]), hint: 'or type your city', full: x => /\bfrom\b/i.test(x) ? x : 'from ' + x },
  dates: { q: 'When?', a: m => weekends(m).map(x => [x, x]), hint: 'or type your dates', full: x => x },
  people: { q: 'Who is going?', a: () => ['Just me', 'A couple', '3 friends', 'Family of 4'].map(x => [x, x]), hint: 'or type how many', full: x => /^\d+$/.test(x) ? `We are ${x}` : x },
  budget: { q: 'What can you spend in all?', a: () => [50000, 80000, 150000].map(x => [rs(x), String(x)]).concat([['Not sure', 'Not sure']]), hint: 'or type an amount', full: x => /^[\d,. ]+$/.test(x) ? 'My budget is ' + x : x },
  elder: { q: 'Is an elder with you?', a: () => [['Yes', 'Yes'], ['No', 'No']], hint: 'or type it', full: x => x },
  aim: { q: 'What kind of trip?', a: () => [], hint: 'or say it in your words', full: x => x },
  wish: { q: 'Any wish?', a: () => ['No early flight', 'Evening flight back', 'Direct flights only', 'No wishes'].map(x => [x, x]), hint: 'a hotel near Baga, only IndiGo', full: x => x },
  hotel: { q: 'Which hotel?', a: () => [], hint: 'or type it', full: x => x },
};
function ask(key, lead, r) {
  asking = key; const k = ASKS[key], t = $('tips'); show('ask');
  $('ask').textContent = k.q; $('lead').textContent = lead || (key === 'aim' ? `For ${bill?.covers || 'flights, room and tax'}` : key === 'hotel' ? 'A night, before tax' : ''); $('text').placeholder = k.hint; t.className = 'tips';
  if (key === 'aim' && r?.choices?.length) { t.classList.add('wide'); t.replaceChildren(...r.choices.filter(x => !x.same_as).map(kind)); }
  else if (key === 'hotel') { t.classList.add('wide'); t.replaceChildren(...r.pair.map(stay), button('plain', 'No preference', () => send('No preference'))); }
  else if (key === 'aim') t.replaceChildren(...['Best value', 'Cheapest', 'Comfort', 'Luxury'].map(x => button('', x, () => send(x))));
  else t.replaceChildren(...k.a(r?.month).map(([x, words]) => button('', x, () => send(words))));
}
function kind(x) {
  return button('card', '', () => send(x.name), el('b', '', x.name[0].toUpperCase() + x.name.slice(1)), el('span', 'price', x.total === null ? '' : rs(x.total)),
    el('span', 'note' + (x.over ? ' over' : ''), x.total === null ? x.why || 'no price yet' : x.fits === null ? '' : x.fits ? 'Fits your budget' : `${rs(x.over)} over your budget, with food and rides`));
}
function stay(name) {
  const h = bill.hotels.all.find(h => h.name === name) || {};
  const facts = [h.rating ? `${h.rating} out of 10` : 'no rating', h.away ? `${h.away.km} km from ${bill.hotels.sight}` : h.area ? `in ${h.area}` : '', h.day ? `price of ${day(h.day)}` : ''].filter(Boolean).join(', ');
  return button('card', '', () => send('Take ' + name), el('b', '', name), el('span', 'price', h.rs ? rs(h.rs) : ''), el('span', 'note', facts));
}

// What is known, in one small row. A press on one of them asks that question again.
function row() {
  const k = known, has = x => told.includes(x) || !!bill, chips = [];
  if (k?.to) {
    chips.push(['to', k.to]);
    if (has('from')) chips.push(['from', 'from ' + k.from]);
    if (has('dates')) chips.push(['dates', `${k.go.slice(0, 7) === k.back.slice(0, 7) ? +k.go.slice(8) : day(k.go)} to ${day(k.back)}`]);
    if (has('people')) chips.push(['people', `${k.people} ${k.people === 1 ? 'person' : 'people'}`]);
    if (k.budget) chips.push(['budget', rs(k.budget)]);
  }
  $('known').replaceChildren(...chips.map(([key, text]) => { const b = button('', text, () => { if (!busy) ask(key, '', last); }); b.setAttribute('aria-label', `${text}. Change it`); return b; }));
}

// The large picture of the place.
let heroOf = null;
async function hero(to) {
  if (to === heroOf) return;
  heroOf = to; $('hero').hidden = true; $('credit').replaceChildren();
  const c = (await look(to)).see[0];
  if (!c || to !== heroOf) return;
  const i = picture(c, large(c.img), () => { if (to === heroOf) { $('hero').replaceChildren(i); $('credit').replaceChildren(el('span', '', `Picture: ${c.name}, `, link(c.author, c.file), ', ', c.licence_url ? link(c.licence, c.licence_url) : c.licence)); $('hero').hidden = false; } });
}

// The answer: one number, one line, three rows, two buttons.
function result() {
  const { total, plan } = totals(), b = bill.budget, left = b ? b.amount - total.likely - plan.likely : 0, at = id => bill.lines.filter(l => id.test(l.id));
  const from = l => { if (!l || !/^https/.test(l.source || '')) return null; const d = /read (\d{4}-\d\d-\d\d)/.exec(l.note); return el('small', 'page', link(new URL(l.source).hostname.replace('www.', ''), l.source), d ? `, read ${day(d[1])}` : ''); };
  const part = (name, ls, small) => {
    if (!ls.length) return null;
    const none = ls.some(l => l.likely === null), sum = ls.reduce((a, l) => a + (l.likely || 0), 0), guess = ls.some(l => l.label === 'assumed');
    return el('div', 'part', el('span', 'name', name, small ? el('small', '', small) : null, name === 'Tax' ? null : from(ls.find(l => l.source))), el('span', 'num', none ? 'no price found' : rs(sum), guess && !none ? el('small', '', 'our estimate') : null));
  };
  const room = at(/^room$/)[0], ground = at(/^ride_(out|back)_/), date = room && /^\d{4}-/.test(room.nearby || '') ? `, price of ${day(room.nearby)}` : room?.nearby ? ', prices of other nights' : '';
  const fit = bill.missing.length ? 'A price is missing, so this is not the whole trip' : !b ? '' : total.likely > b.amount ? `${rs(total.likely - b.amount)} over your ${rs(b.amount)}` : left < 0 ? `${rs(b.amount - total.likely)} left for food and rides, about ${rs(plan.likely)} needed` : `${unsure ? 'Would fit' : 'Fits'} your budget, ${rs(left)} left`;
  const bag = bill.unpriced?.length ? ' No price is known for ' + bill.lines.filter(l => bill.unpriced.includes(l.id)).map(l => l.name[0].toLowerCase() + l.name.slice(1)).join(', ') + '.' : '';
  $('result').replaceChildren(
    el('p', total.likely ? 'sum' : 'sum none', total.likely ? rs(total.likely) : 'No price found'), fit ? el('p', 'fits' + (left < 0 || bill.missing.length ? ' over' : ''), fit) : '',
    el('div', 'parts', part('Flights', at(/^flight_/)), ground.length ? part(ground[0].name.split(',')[0], ground, 'lowest fares, without a date') : null, room ? part('Room', [room], room.name + date) : null, room && bill.hotels?.all.length > 1 ? button('plain others', `See ${bill.hotels.all.length} hotels`, () => { draw('room'); show('full'); $('bill').querySelector('.hotels')?.scrollIntoView({ block: 'center' }); }) : null, part('Tax', at(/^room_tax$/))),
    el('p', 'small', `Food and rides are our estimate, about ${rs(plan.likely)}, and not in this price.${bag} Prices move, so open the page before you book.`),
    el('div', 'acts', saver && total.likely ? b && total.likely > b.amount ? button('main', 'Find a way', () => send(`Find a way for ${rs(b.amount)}`)) : button('main', 'Make it cheaper', () => send('Can we make it cheaper?')) : null, button('', 'See every price', () => show('full'))),
    b && total.likely > b.amount ? el('div', 'acts less-room', button('plain', 'Another place', () => ask('to')), button('plain', 'Change the budget', () => ask('budget'))) : bill.trip.road ? '' : button('plain', 'Any wish?', () => ask('wish')));
}
// The free hours: up to three places that lie close together, with their pictures.
function guide(r) {
  show('ask'); asking = null; const n = r.places.length, web = r.pages?.length, first = s => s.split(' (')[0];
  $('ask').textContent = web || !n ? `In ${bill.trip.to}` : `${['', 'One place', 'Two places', 'Three places'][n]} ${/half a day/.test(r.text) ? 'to see' : 'close together'}`;
  $('lead').textContent = web || !n ? r.text : r.text.slice(r.text.indexOf('. ', r.text.indexOf(first(r.places.at(-1).name))) + 2); $('text').placeholder = 'Ask more about ' + bill.trip.to;
  const pics = el('div', 'ideas spots', ...r.places.map(c => el('div', 'pic', picture(c, c.img, () => {}), el('span', '', first(c.name)), c.fee ? el('small', '', c.fee) : '')), n ? el('p', 'credit', 'Pictures from Wikimedia Commons: ', ...r.places.flatMap(c => [link(c.author, c.file), ', ']).slice(0, -1)) : '');
  if (web) $('work').textContent = r.by ? `From ${r.by}, just now` : 'Read from web pages just now';
  $('tips').className = 'tips wide'; $('tips').replaceChildren(web ? el('p', 'small read', r.by ? `On ${r.by}: ` : 'Read on ', ...r.pages.flatMap(p => [link(p.name, p.url), ', ']).slice(0, -1), '. Hours can change, so check before you go.') : '', n ? pics : '', el('div', 'acts', button('', 'Other places', () => send('other places to see')), button('plain', 'Back to the price', () => answer(''))));
}
function answer(text) { show('result'); asking = null; $('ask').textContent = ''; $('lead').textContent = text || ''; $('tips').replaceChildren(); $('text').placeholder = 'Ask or change anything'; }

// Over the budget: the plan that comes closest, what changes for it, and what must stay. A press on a part looks again.
const STAY = { dates: ['My dates', 'My dates are fixed', 'My dates can change'], nights: ['The nights', 'Keep the nights', 'The nights can change'], way: ['The flight', 'Keep the flight', 'The flight can change'], room: ['The hotel', 'Keep the hotel', 'The hotel can change'] };
function plan(r) {
  asking = null; show('ways'); const x = r.cheaper[0], t = $('tips'), b = rs(bill.budget.amount), now = rs(totals().total.likely);
  $('ask').textContent = !x ? `${now} is the lowest with these fixed` : x.level === 2 ? `The closest I get to ${b}` : x.level === 1 ? `Travel and room fit ${b}` : `A way for ${b}`; Bot.set(x && x.level < 2 ? 'happy' : 'worry'); Bot.act(x && x.level < 2 ? 'clap' : 'bow');
  $('lead').textContent = !x ? 'What could change?' : x.level === 1 ? `Food and rides come on top, about ${rs(x.plan)}, our estimate.` : `Now it is ${now}.`;
  if (r.must) $('lead').textContent += ` You are there on ${day(r.must)}.`;
  $('text').placeholder = 'or say what must stay'; t.className = 'tips wide';
  const keep = Object.entries(STAY).filter(([k]) => k === 'way' ? !bill.trip.road && !bill.trip.ground : k === 'room' ? bill.trip.style !== 'saving' : true).map(([k, [name, on, off]]) => { const c = button('stay' + (r.keep.includes(k) ? ' on' : ''), name, () => send(r.keep.includes(k) ? off : on)); c.setAttribute('aria-pressed', r.keep.includes(k)); return c; });
  t.replaceChildren(
    x ? el('div', 'plan', el('p', 'sum', rs(x.total)), el('p', 'what', 'What changes'), ...x.gives.map(g => el('div', 'part', el('span', 'name', g.what, g.more ? el('small', '', g.more[0].toUpperCase() + g.more.slice(1)) : null), el('span', 'num', g.less)))) : '',
    x ? el('div', 'acts', button('main', 'Take this plan', () => { picked = x.note || ''; send(x.say); }), button('', 'Other ways', () => send('cheaper'))) : el('div', 'acts', button('', 'Change the budget', () => ask('budget')), button('', 'Other ways', () => send('cheaper'))),
    r.cheaper[1] ? button('card', '', () => { picked = r.cheaper[1].note || ''; send(r.cheaper[1].say); }, el('b', '', `Or ${r.cheaper[1].say[0].toLowerCase() + r.cheaper[1].say.slice(1)}`), el('span', 'price', rs(r.cheaper[1].total)), el('span', 'note', cap(r.cheaper[1].label)), r.cheaper[1].over ? el('span', 'less over', `${rs(r.cheaper[1].over)} over`) : null) : '',
    el('p', 'what', 'What must stay?'), el('div', 'stays', ...keep),
    x && x.gives.some(g => g.part === 'way') ? el('p', 'small', 'Train and bus fares have no date. Free seats are not checked.') : '', r.gap ? el('p', 'small', r.gap) : '',
    button('plain', 'Keep it as it is', () => answer('')));
}

// Ways to spend less, each with what it really saves. The words come from the server, a press sends them.
function ways(r) {
  asking = null; show('ways'); const now = totals().total.likely, n = r.cheaper.length, t = $('tips');
  $('ask').textContent = n ? (n === 1 ? 'One way to spend less' : `${n} ways to spend less`) : 'Nothing cheaper yet'; $('lead').textContent = n ? `Now it is ${rs(now)}.${bill.budget && r.cheaper.every(x => x.total > bill.budget.amount) ? ` None of these fits ${rs(bill.budget.amount)}.` : ''}` : short(r.text); $('text').placeholder = 'or say what you want'; t.className = 'tips wide';
  const cards = r.cheaper.map(x => {
    const b = button('card', '', () => { picked = x.note || ''; send(x.say); }, el('b', '', x.label[0].toUpperCase() + x.label.slice(1)), el('span', 'price', rs(x.total)), el('span', 'note', cap(x.brief ?? x.note ?? '')), el('span', 'less', `${rs(x.saves)} less${x.total < now ? '' : ', no car to pay'}`));
    b.title = x.note || ''; return b;
  });
  const rest = cards.slice(3);  // three at once are enough
  const road = r.cheaper.some(x => /\b(bus|train)\b/i.test(x.label));
  t.replaceChildren(...cards.slice(0, 3), road ? el('p', 'small', 'Train and bus fares have no date. Free seats are not checked. A night on the way can take one night of your stay.') : '', r.gap ? el('p', 'small', r.gap) : '', el('div', 'acts', rest.length ? button('', `${rest.length} more ${rest.length === 1 ? 'way' : 'ways'}`, e => { t.children[2].after(...rest); e.target.replaceWith(button('', 'Look further', () => send('cheaper'))); }) : button('', 'Look further', () => send('cheaper')), button('plain', 'Keep it as it is', () => answer(''))));
}

function log(cls, text) { const p = el('p', cls, text); $('log').append(p); $('more').hidden = false; return p; }
async function send(text) {
  text = text.trim();
  if (!text || busy) return;
  const from = view(), key = asking, note = picked, less = !!bill && /cheap|find a way|fixed|keep the|can change|expensive|less money|save/i.test(text) && !note; picked = '';
  if (key && bill) text = ASKS[key].full(text);  // a value that is changed later: "Mumbai" becomes "from Mumbai"
  busy = true; document.body.classList.add('busy'); $('text').value = ''; $('text').readOnly = true; $('send').disabled = true; log('me', text);
  const wait = setTimeout(() => { if (from !== 'full') { show('wait'); $('ask').textContent = less && bill.budget && totals().total.likely > bill.budget.amount ? `Looking for a way for ${rs(bill.budget.amount)}` : less ? 'Looking for savings' : 'Looking for real prices'; $('lead').textContent = less ? 'Looking at other days, trains, buses and rooms' : 'on ticket and hotel pages, through Produck'; } Bot.set('look'); }, 350);
  const poll = setInterval(async () => {
    try { const p = await (await fetch('/progress?chat=' + chat)).json(); if (busy && p.services.length) { if (from !== 'full' && !less) $('lead').textContent = progress(p.services); Bot.write(p.services.reduce((a, x) => a + x.answered, 0) / 3); steps($('steps'), p.steps); } } catch { /* the answer itself will say what is wrong */ }
  }, 700);
  let r = null;
  try {
    const res = await fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ chat, text, off: [...off], choice, first: true }) });
    if (res.ok) r = await res.json();
  } catch { /* told below */ }
  clearTimeout(wait); clearInterval(poll);
  busy = false; document.body.classList.remove('busy'); $('text').readOnly = false; $('send').disabled = false;
  if (!r) {
    Bot.set('worry'); Bot.act('bow'); $('log').lastChild.remove(); $('text').value = text;
    if (from !== 'full') { show(from === 'start' ? 'start' : 'ask'); $('ask').textContent = key ? ASKS[key].q : 'That did not work'; }
    $('lead').textContent = 'The answer did not arrive. Check that the program is running, then send it again.'; return;
  }
  reply = r.text; log('it', r.text); last = r; const was = known?.to, before = bill && JSON.stringify(totals().total);
  known = r.known; told = r.told; choice = r.choice; unsure = r.unsure; saver = Array.isArray(r.cheaper); changed = new Set(r.changed.map(c => c.id));
  if (r.afresh) { bill = null; choice = {}; known = null; heroOf = null; $('hero').hidden = true; $('credit').replaceChildren(); $('bill').replaceChildren(); }
  if (known?.to) hero(known.to);
  if (r.sort) order = r.sort;
  if (r.bill) { bill = r.bill; if (r.steps.length) steps($('steps'), r.steps); draw(r.sort ? 'room' : undefined); sights(bill.trip.to); } else Bot.set('idle');
  if (r.services.length) rows(r.services);
  found(r.found || []); row();
  $('work').textContent = r.no_credits ? 'Produck says the credits are used up, so some prices could not be searched.' : done(r) || 'Prices found through Produck';
  const whole = r.bill && !r.bill.missing.length && JSON.stringify(totals().total) !== before;
  Bot.act(was && known?.to && was !== known.to ? 'show' : whole ? Bot.mood === 'worry' ? 'bow' : 'clap' : 'nod');  // another place, a new price, or just an answer
  const q = r.question; document.body.classList.toggle('low', !!r.bill);
  // Over the budget: nobody has to press for a way. The page looks for one itself, once for each trip.
  const trip = JSON.stringify([known?.from, known?.to, known?.go, known?.back, known?.people, known?.budget]);
  if (r.bill?.budget && !r.bill.missing.length && r.bill.total.likely > r.bill.budget.amount && from !== 'ways' && from !== 'full' && q !== 'cheaper' && !tried.has(trip)) { tried.add(trip); return send(`Find a way for ${rs(r.bill.budget.amount)}`); }
  if (!r.bill) { ask(ASKS[q] ? q : 'to', r.month ? '' : q === key && key || !ASKS[q] ? short(r.text) : '', r); if (known?.to && !was) $('ask').textContent = `${known.to}, nice. ${$('ask').textContent}`; }
  else if (r.guide) guide(r);
  else if (q === 'cheaper' && (r.cheaper[0]?.gives || !r.cheaper.length)) plan(r);
  else if (q === 'cheaper') ways(r);
  else if (r.month) ask('dates', '', r);
  else if (q === 'aim' || q === 'elder' || q === 'people' && !told.includes('people')) ask(q, '', r);
  else if (q === 'hotel' && r.pair?.length && key === 'wish') ask('hotel', '', r);
  else if (from === 'full' || r.view === 'full') show('full');
  else if (note) { answer(''); $('result').querySelector('.parts').after(el('p', 'small', cap(note) + '.')); }
  else answer(bill.missing.length || !was || key && key !== 'wish' ? '' : short(r.text));
  $('text').focus({ preventScroll: true });
}

// Four places to begin with, each with its own picture.
async function ideas() {
  const all = (await Promise.all(['Goa', 'Jaipur', 'Srinagar', 'Kochi'].map(async to => [to, (await look(to)).see[0]]))).filter(x => x[1]);
  for (const [to, c] of all) { const b = button('pic', '', () => send(`I'm planning ${to}`), picture(c, c.img, () => { b.hidden = false; }), el('span', '', to)); b.hidden = true; $('ideas').append(b); }
  $('ideas').append(el('p', 'credit', 'Pictures from Wikimedia Commons: ', ...all.flatMap(([, c]) => [link(c.author, c.file), ', ']).slice(0, -1)));
}
// Speaking. The browser turns the voice into text. The text stays in the field, so that a wrong word is seen before it is sent.
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
if (Speech) {
  const mic = $('mic'); let ear = null; mic.hidden = false; mic.title = 'Speak. Your browser turns it into text; in Chrome, Google does this.';
  mic.onclick = () => {
    if (ear) { ear.stop(); return; }
    if (busy) return;
    const hint = $('text').placeholder; ear = new Speech(); ear.lang = 'en-IN'; ear.interimResults = true;
    ear.onresult = e => { $('text').value = [...e.results].map(r => r[0].transcript).join(' ').trim(); };
    ear.onerror = e => { $('lead').textContent = e.error === 'not-allowed' ? 'The browser does not allow the microphone here. You can type instead.' : e.error === 'no-speech' ? 'I heard nothing. Press the microphone and speak.' : 'Speaking does not work now. You can type instead.'; };
    ear.onend = () => { ear = null; mic.classList.remove('on'); mic.setAttribute('aria-label', 'Speak'); $('text').placeholder = hint; $('text').focus({ preventScroll: true }); };
    mic.classList.add('on'); mic.setAttribute('aria-label', 'Stop'); $('text').value = ''; $('text').placeholder = 'Listening'; ear.start();
  };
}
$('form').onsubmit = e => { e.preventDefault(); send($('text').value); };
$('close').onclick = () => answer('');
ideas();
rows([]);
