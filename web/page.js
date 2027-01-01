// The page only shows what the server sends. All prices, labels and sums come from the bill.
const $ = id => document.getElementById(id);
const chat = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
const GROUPS = { 'must pay': 'Travel and room', 'on the way': 'On the way', 'daily spending': 'Daily spending', 'your choice': 'Your choice' };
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
  if (l.offers?.length > 1) more.append(el('ul', 'offers', ...l.offers.map(o => el('li', '', link(new URL(o.url).hostname.replace('www.', ''), o.url), ` ${rs(o.rs)} a person${o.fresh ? ', ' + o.fresh : ''}`))));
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
  s.append(box, el('p', 'foot', 'Prices move, so look again before you book.'));
  result();
  const left = bill.budget && !bill.missing.length ? bill.budget.amount - total.likely - plan.likely : null;
  Bot.set(left === null || left < 0 && totals().total.likely <= bill.budget.amount ? 'idle' : left < 0 ? 'worry' : 'happy');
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
// The small curtain: while it is closed the page behind it changes, so one screen becomes the next.
const Curtain = { now: null, swap(change) { document.body.classList.add('dim'); this.now = Bot.swap(() => { change(); document.body.classList.remove('dim'); }).finally(() => { this.now = null; }); return this.now; } };
const view = () => document.body.dataset.view;
const tried = new Set();
let picked = '';  // the note of the saving that was chosen, shown with the new total
const cap = x => x && x[0].toUpperCase() + x.slice(1);
let asking = null, known = null, told = [], last = null, reply = '';
function show(v) {
  if (view() !== v && v !== 'full' && view() !== 'full') { const s = $('stage'); s.classList.remove('in'); void s.offsetWidth; s.classList.add('in'); }
  document.body.dataset.view = v; $('result').hidden = v !== 'result'; scrollTo(0, 0); seat(v !== 'start');
}
// Bille stands large above the first question. Then he sits at the field where the person writes, small.
function seat(small) {
  const b = $('bot'), from = b.getBoundingClientRect(); if ((b.parentNode === $('seat')) === small) return;
  const hidden = small && Curtain.now; small ? $('seat').prepend(b) : $('ask').before(b); Bot.size(small);
  if (hidden) return b.animate([{ transform: 'translateY(70%)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 520, delay: 120, fill: 'backwards', easing: 'cubic-bezier(.2, .8, .2, 1)' });  // behind the curtain he went to his next place
  const to = b.getBoundingClientRect(); if (!matchMedia('(prefers-reduced-motion: reduce)').matches) b.animate([{ transformOrigin: '0 0', transform: `translate(${from.left - to.left}px, ${from.top - to.top}px) scale(${from.width / to.width})` }, { transformOrigin: '0 0', transform: 'none' }], { duration: 620, easing: 'cubic-bezier(.3, 0, .15, 1)' });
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
  dates: { q: 'When?', a: m => weekends(m).filter(x => !known || !told.includes('dates') || !x.startsWith(`${+known.go.slice(8)} to ${+known.back.slice(8)} `)).map(x => [x, x]), hint: 'or type your dates', full: x => x },
  people: { q: 'Who is going?', a: () => ['Just me', 'A couple', '3 friends', 'Family of 4'].map(x => [x, x]), hint: 'or type how many', full: x => /^\d+$/.test(x) ? `We are ${x}` : x },
  budget: { q: 'What can you spend in all?', a: () => [50000, 80000, 150000].map(x => [rs(x), String(x)]).concat([['Not sure', 'Not sure']]), hint: 'or type an amount', full: x => /^[\d,. ]+$/.test(x) ? 'My budget is ' + x : x },
  elder: { q: 'Is an elder with you?', a: () => [['Yes', 'Yes'], ['No', 'No']], hint: 'or type it', full: x => x },
  aim: { q: 'What kind of trip?', a: () => [], hint: 'or say it in your words', full: x => x },
  wish: { q: 'Any wish?', a: () => ['No early flight', 'Evening flight back', 'Direct flights only', 'No wishes'].map(x => [x, x]), hint: 'a hotel near Baga, only IndiGo', full: x => x },
  hotel: { q: 'Which hotel?', a: () => [], hint: 'or type it', full: x => x },
};
function ask(key, lead, r) {
  asking = key; const k = ASKS[key], t = $('tips'); show('ask');
  $('ask').textContent = k.q; $('lead').textContent = lead || ({ to: 'A city, a beach, a mountain. I price it.', from: 'So I can look for your way there.', dates: 'A day either way can change the price.', people: 'I count rooms and seats for you.', budget: 'For everything together. A rough number is fine.', wish: 'Tell me what matters, and I look again.' })[key] || (key === 'aim' ? `Which one suits you? The prices are for ${bill?.covers || 'flights, room and tax'}` : key === 'hotel' ? 'A night, before tax' : ''); $('text').placeholder = k.hint; t.className = 'tips';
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

// The trip as Bille builds it, beside the conversation: the way on a small drawing, and a line for everything that is known. A press on a line: he asks what should change.
const KIND = { usual: 'Best value', saving: 'Cheapest', comfort: 'Comfort', luxury: 'Luxury', business: 'Business' };
let wrote = {}, picks = [];  // picks: places the person wants to see, or the plan for the days. They stand on the same list
const cross = (label, f) => { const b = button('cross', '×', () => { if (!busy) f(); }); b.setAttribute('aria-label', label); b.title = label; return b; };
// Write on the line itself. Enter takes it, Escape leaves it. The words go the same way as spoken ones.
function write(at, key, value) {
  if (busy) return; const i = el('input', 'write'); i.value = value ?? ''; i.setAttribute('aria-label', ASKS[key].q); i.placeholder = ASKS[key].hint; let done = false;
  const end = ok => { if (done) return; done = true; const x = i.value.trim(); i.replaceWith(at); if (ok && x && x !== String(value ?? '')) { asking = null; send(ASKS[key].full(x)); } };
  i.onkeydown = e => { if (e.key === 'Enter') end(true); if (e.key === 'Escape') end(false); }; i.onblur = () => end(true); at.replaceWith(i); i.focus(); i.select();
}
function choose(d, list, on) { if (d.querySelector('.pills')) return d.querySelector('.pills').remove(); d.append(el('div', 'pills', ...list.map(x => button(x === on ? 'on' : '', x, () => { if (x !== on) { asking = null; send(x); } })))); }
function count(d, n) {
  if (d.querySelector('.pills')) return d.querySelector('.pills').remove(); let now = n; const b = el('b', '', n), ok = button('on', 'Change', () => { if (now !== n) { asking = null; send(`We are ${now}`); } });
  d.append(el('div', 'pills', button('', '−', () => { b.textContent = now = Math.max(1, now - 1); }), b, button('', '+', () => { b.textContent = now = Math.min(9, now + 1); }), ok));
}
function dates(d, k) {
  if (d.querySelector('.pills')) return d.querySelector('.pills').remove(); const [a, b] = [k.go, k.back].map((v, i) => { const x = el('input'); x.type = 'date'; x.value = v; x.min = new Date().toISOString().slice(0, 10); x.setAttribute('aria-label', i ? 'Back on' : 'There on'); return x; });
  a.onchange = () => { b.min = a.value; if (b.value <= a.value) { const n = new Date(a.value); n.setDate(n.getDate() + Math.max(1, Math.round((new Date(k.back) - new Date(k.go)) / 864e5))); b.value = n.toISOString().slice(0, 10); } };
  d.append(el('div', 'pills', a, b, button('on', 'Change', () => { if (a.value && b.value > a.value && (a.value !== k.go || b.value !== k.back)) { asking = null; send(`${day(a.value)} ${a.value.slice(0, 4)} to ${day(b.value)} ${b.value.slice(0, 4)}`); } })));
}
// "Add Fort Aguada" and "take out Fort Aguada" change the list of places. Everything else goes to the program. True when it was about the list.
let near = [];  // the places that were shown last
const plain = x => x.toLowerCase().replace(/\([^)]*\)/g, '').replace(/[^a-z0-9 ]/g, '').replace(/\b(the|to|my|our|list|plan|please|from|trip|a|an)\b/g, ' ').replace(/ +/g, ' ').trim();
const same = (name, words) => { const a = plain(name), b = plain(words); return b.length > 3 && (a.includes(b) || b.includes(a)); };
function pick(p) { if (!picks.some(x => x.to === known.to && x.name === p.name)) picks.push({ ...p, to: known.to, fresh: true }); sheet(); Bot.act('nod'); }
function local(text) {
  const m = text.match(/^\W*(?:(?:please|can you|and|also|ok|okay|no|yes|then) )*(add|put|include|keep|remove|drop|delete|skip|take out|leave out) (.+)$/i); if (!m || !known?.to || busy) return false;
  const out = /remove|drop|delete|skip|out/i.test(m[1]), p = (out ? picks.filter(x => x.to === known.to) : near).find(p => same(p.name, m[2])); if (!p) return false;
  log('me', text); if (out) { picks = picks.filter(x => x !== p); sheet(); Bot.act('bow'); } else pick(p);
  $('lead').textContent = out ? `${p.name} is off your list.` : `${p.name} is on your list.`; log('it', $('lead').textContent); $('text').value = ''; Voice.reply($('lead').textContent); return true;
}
function sheet() {
  const k = known, box = $('sheet'), has = x => told.includes(x) || !!bill; box.hidden = !k?.to; document.body.classList.toggle('planned', !!k?.to); if (!k?.to) { wrote = {}; return; }
  const g = bill?.trip.ground?.kind, mode = bill?.trip.road ? 'car' : g ? g === 'bus' ? 'bus' : 'train' : 'plane', ls = bill ? bill.lines.filter(l => /^(flight|ride_(out|back)|road)_/.test(l.id)) : [], room = bill?.lines.find(l => l.id === 'room'), tax = bill?.lines.find(l => l.id === 'room_tax');
  const t = bill && totals(), sum = ls.length && ls.every(l => l.likely !== null) ? ls.reduce((a, l) => a + l.likely, 0) : null, nights = has('dates') ? Math.round((new Date(k.back) - new Date(k.go)) / 864e5) : 0, high = mode === 'plane' ? 4 : 40;
  const part = where => () => { if (!busy) { asking = null; show('result'); $('tips').replaceChildren(); $('ask').textContent = ''; $('lead').textContent = 'Choose another way, and I add it up again.'; $('result').querySelector(where)?.scrollIntoView({ block: 'center', behavior: 'smooth' }); } };
  // id, name, value, price, what a press does: 'text' writes on the line itself, a list shows the choices, a function opens the part; then the value to begin with, and what × sends
  const rows = [
    has('dates') && ['dates', 'Dates', `${k.go.slice(0, 7) === k.back.slice(0, 7) ? +k.go.slice(8) : day(k.go)} to ${day(k.back)}`, `${nights} ${nights === 1 ? 'night' : 'nights'}`, 'dates'],
    has('people') && ['people', 'People', k.people === 1 ? 'Just you' : `${k.people} people`, '', 'people'],
    (k.budget || bill) && ['budget', 'Budget', k.budget ? rs(k.budget) : 'Open', t && k.budget && t.total.likely ? (left => `${rs(Math.abs(left))} ${left < 0 ? 'over' : 'left'}`)(k.budget - t.total.likely - t.plan.likely) : '', 'text', k.budget || '', k.budget ? 'No budget' : ''],
    bill && ['aim', 'Kind of trip', KIND[bill.trip.style] || 'Best value', '', ['Best value', 'Cheapest', 'Comfort', 'Luxury']],
    bill && ['way', { plane: 'Flights', train: 'Train', bus: 'Bus', car: 'Car' }[mode], (g !== 'bus' && bill.trip.ground?.name?.replace(/^AC train, /, 'AC, ').replace(/ \([^)]*\)$/, '')) || [...new Set([bill.fit?.out?.airline, bill.fit?.back?.airline].filter(Boolean))].join(', ') || (mode === 'car' ? 'With driver' : 'There and back'), sum !== null ? (ls[0].label === 'assumed' ? 'about ' : '') + rs(sum) : mode === 'car' ? 'our estimate' : 'no price', part('.travel')],
    room && ['room', 'Room', room.name.replace(/, \d+ nights?.*$/, ''), room.likely ? `${room.label === 'assumed' ? 'about ' : ''}${rs(room.likely + (room.label === 'assumed' ? 0 : tax?.likely || 0))}` : '', bill.hotels?.all.length > 1 ? () => { if (!busy) { draw('room'); show('full'); $('bill').querySelector('.hotels')?.scrollIntoView({ block: 'center' }); } } : part('.room')],
    t && ['extra', 'Food and rides', 'Our estimate', `about ${rs(t.plan.likely)}`, null],
  ].filter(Boolean);
  const now = Object.fromEntries(rows.map(([id, , v, p]) => [id, v + p])), fresh = id => now[id] && wrote[id] !== undefined && wrote[id] !== now[id] ? ' fresh' : now[id] && !wrote[id] ? ' fresh' : '';
  const way = el('div', 'route-map' + (has('from') ? ' set' : '') + (bill ? ' priced' : '')); way.innerHTML = `<svg viewBox="0 0 280 74" aria-hidden="true"><path class="path" d="M16 58Q140 ${high} 264 58"/><circle cx="16" cy="58" r="5"/><circle cx="264" cy="58" r="5"/><g class="rider" style="offset-path:path('M16 58Q140 ${high} 264 58')"><circle r="15"/><path transform="translate(-10 -10) scale(.83)" d="${ICONS[mode]}"/></g></svg>`;
  const ends = el('div', 'ends', ...[['from', has('from') ? k.from : 'From where?'], ['to', k.to]].map(([key, text]) => { const b = button('', text, () => write(b, key, has(key) || key === 'to' ? text : '')); b.title = 'Change it'; return b; }));
  const modes = el('div', 'quick'), mine = bill;
  if (bill && !bill.missing.includes('x')) fetched('/ways').then(r => { if (bill !== mine) return; const all = Object.keys(MODE).filter(m => r.some(x => x.icon === m)); if (all.length > 1) modes.replaceChildren(...all.map(m => { const b = button(m === mode ? 'on' : '', '', () => { if (m !== mode) send((r.find(x => x.icon === m && x.kind === 'train') || r.find(x => x.icon === m)).say); }, icon(m)); b.title = b.ariaLabel = `${MODE[m]}${m === mode ? ', in your plan' : ''}`; return b; })); });
  const line = ([id, name, v, p, f, from, off]) => {
    const d = el('div', 'item' + fresh(id)), value = f ? button('value', v, () => { if (busy) return; if (typeof f === 'function') f(); else if (Array.isArray(f)) choose(d, f, v); else if (f === 'dates') dates(d, k); else if (f === 'people') count(d, k.people); else write(value, id, from); }) : el('span', 'value', v);
    if (f) value.title = 'Change it'; d.append(el('span', 'label', name), value, el('span', 'price', p)); if (off) d.append(cross(`Take out the ${name.toLowerCase()}`, () => send(off))); return d;
  };
  const mine_ = picks.filter(p => p.to === k.to), days = [...new Set(mine_.map(p => p.day || ''))];
  const extra = el('input', 'more-in'); extra.placeholder = bill ? 'Add a wish or a place' : 'Add your dates, people or budget'; extra.maxLength = 200; extra.setAttribute('aria-label', extra.placeholder); extra.onkeydown = e => { if (e.key === 'Enter' && extra.value.trim()) { const x = extra.value.trim(); extra.value = ''; if (!local('add ' + x)) { asking = null; send(x); } } };
  box.replaceChildren(way, ends, modes, el('div', 'list', ...rows.map(line)),
    t?.total.likely ? el('div', 'whole', el('span', '', 'Whole trip, about'), el('b', '', rs(t.total.likely + t.plan.likely)), el('small', '', `${rs(t.total.likely)} has a page with the price, the rest is our estimate`)) : '',
    mine_.length ? el('div', 'list days', ...days.flatMap(d => [el('p', 'label', d || `To see in ${k.to}`), ...mine_.filter(p => (p.day || '') === d).map(p => { const r = el('div', 'item pick' + (p.fresh ? ' fresh' : '')); p.fresh = false; r.append(p.route ? link(p.name, p.route) : el('span', '', p.name), el('span', 'price', p.eat ? 'to eat' : ''), cross(`Take out ${p.name}`, () => { picks = picks.filter(x => x !== p); sheet(); })); return r; })])) : '',
    el('label', 'item add', el('span', 'plus', '+'), extra));
  wrote = now; marks();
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

// How a price is known: a small text, and the page behind it for whoever points at it or presses it.
function why(text, url, says, note) {
  const d = el('span', 'why'), b = button('', text, () => d.classList.toggle('open')); b.setAttribute('aria-label', `${text}. How we know this price`);
  d.append(b, el('span', 'tell', says ? el('q', '', says) : null, note ? el('span', '', note) : null, url ? link(`Open ${new URL(url).hostname.replace('www.', '')}`, url) : null)); return d;
}
document.addEventListener('click', e => { for (const d of document.querySelectorAll('.why.open')) if (!d.contains(e.target)) d.classList.remove('open'); });

const ICONS = {
  plane: 'M10.500 13.500L3 11.500l1.500-1.500 7 .5L16 5.500c1-1 2.800-1.700 3.500-1s0 2.500-1 3.500l-5 4.500.5 7-1.500 1.500-2-7.500-3 3v2.500L6 20.500 4.500 17.500 1.500 16l1.500-1.500h2.500z',
  train: 'M6.500 4h11A1.500 1.500 0 0 1 19 5.500v10a2.500 2.500 0 0 1-2.500 2.500h-9A2.500 2.500 0 0 1 5 15.500v-10A1.500 1.500 0 0 1 6.500 4zM5 11h14M12 4v7M8.500 14.500h.01M15.500 14.500h.01M8 18l-2 3M16 18l2 3',
  bus: 'M5.500 4h13A1.500 1.500 0 0 1 20 5.500V17H4V5.500A1.500 1.500 0 0 1 5.500 4zM4 11.500h16M7.500 14.300h.01M16.500 14.300h.01M6.500 17v2.500M17.500 17v2.500',
  car: 'M4 16.500v-4l2-5.500A1.500 1.500 0 0 1 7.500 6h9A1.500 1.500 0 0 1 18 7l2 5.500v4zM4 12h16M7.500 14.300h.01M16.500 14.300h.01M6 16.500V19M18 16.500V19',
};
const icon = name => { const d = el('span', 'icon'); d.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONS[name]}"/></svg>`; return d; };
const MODE = { plane: 'Flight', train: 'Train', bus: 'Bus', car: 'Car' };
const hoursText = h => h ? `${h} h each way` : '';

// What comes after the price: other ways to travel and what is near the hotel. Kept for the trip, so nothing is asked twice.
const later = new Map();
function fetched(path) {
  const key = path + JSON.stringify([bill.trip, bill.lines.find(l => l.id === 'room')?.name]);
  if (!later.has(key)) later.set(key, fetch(`${path}${path.includes('?') ? '&' : '?'}chat=${chat}`).then(x => x.json()).catch(() => { later.delete(key); return []; }));
  return later.get(key);
}

// How to travel: one icon for each way, and its classes below.
function travel() {
  const box = el('div', 'travel'), tabs = el('div', 'modes'), list = el('div', 'classes'), mine = bill, at = id => bill.lines.filter(l => id.test(l.id));
  const now = bill.trip.road ? 'car' : bill.trip.ground ? (bill.trip.ground.kind === 'bus' ? 'bus' : 'train') : 'plane', ls = at(/^(flight|ride_(out|back)|road)_/), sum = ls.every(l => l.likely !== null) ? ls.reduce((a, l) => a + l.likely, 0) : null;
  let all = [{ kind: bill.trip.ground?.kind || now, icon: now, name: bill.trip.ground?.name || null, rs: sum, now: true, page: /^http/.test(ls[0]?.source || '') ? ls[0].source : null, quote: ls[0]?.quote, guess: now === 'car', hours: bill.trip.ground?.hours, flights: bill.fit && now === 'plane' ? [bill.fit.out, bill.fit.back] : [], first: true }], shown = modeTab || now;
  const draw = () => {
    const by = m => all.filter(x => x.icon === m), price = m => { const v = by(m).filter(x => x.rs !== null).map(x => x.rs), on = by(m).find(x => x.now); return on ? on.rs === null ? 'no price' : rs(on.rs) : v.length ? (v.length > 1 ? 'from ' : '') + rs(Math.min(...v)) : ''; };
    tabs.replaceChildren(...Object.keys(MODE).filter(m => by(m).length).map(m => { const b = button('mode' + (m === shown ? ' on' : ''), '', () => { shown = m; draw(); }, icon(m), el('b', '', MODE[m]), el('span', '', price(m))); b.setAttribute('aria-pressed', m === shown); return b; }));
    const ages = now === 'plane' ? [...new Set(ls.map(l => l.fresh).filter(Boolean))] : [], age = !ages.length ? '' : ages.length === 1 ? ages[0][0].toUpperCase() + ages[0].slice(1) + '. ' : `There: ${ages[0]}. Back: ${ages[1]}. `;
    list.replaceChildren(...by(shown).map(x => {
      const f = x.flights || [], name = f.length ? el('span', 'name', ...f.filter(Boolean).map((y, i) => el('span', 'leg', el('b', '', `${y.leaves} to ${y.lands}`), ` ${i ? 'back' : 'there'}, ${y.airline}${y.flight && !/^of /.test(y.flight) ? ' ' + y.flight : ''}`))) : el('span', 'name', el('b', '', x.icon === 'plane' ? now === 'plane' && ls.some(l => l.offers?.some(o => o.rs * bill.trip.people < l.likely)) ? 'Newest fare for the day' : 'Cheapest fare of the day' : x.name || MODE[x.icon]), el('small', '', x.rs === null ? 'No page gave a price for these days' : [hoursText(x.hours), x.km ? `${x.km} km each way` : ''].filter(Boolean).join(', ')));
      const end = el('span', 'num', x.rs === null ? '' : (x.guess ? 'about ' : '') + rs(x.rs), x.rs === null ? null : el('small', '', bill.trip.people === 1 ? 'there and back' : `all ${bill.trip.people}, there and back`));
      const row = el('div', 'class' + (x.now ? ' on' : ''), name, end, x.now ? el('span', 'mine', 'In your plan') : button('take', 'Choose', () => send(x.say)));
      return row;
    }), shown === now && bill.trip.ground?.tight ? el('p', 'hint warn', bill.trip.ground.tight) : '', el('p', 'hint', shown === 'plane' ? age : '', shown === 'plane' ? button('plain', 'Other flight times', () => ask('wish')) : shown === 'car' ? 'Our own rate for a car with driver. ' : shown === 'bus' ? 'The lowest fare, for no fixed day. Seats are not checked. ' : 'The usual fare, for no fixed day. Seats are not checked. ',
      ((x = by(shown).find(x => x.now) || by(shown)[0]) => x?.page && !x.guess ? why('How we know', x.page, x.quote, shown === 'plane' && ls.length > 1 && ls[1].quote && ls[1].quote !== x.quote ? 'Back: ' + ls[1].quote : '') : null)()));
  };
  draw(); box.append(tabs, list);
  fetched('/ways').then(r => { if (bill !== mine || !r.length) return; all = r; if (!r.some(x => x.icon === shown)) shown = now; draw(); });
  return box;
}

// Near the hotel, from Google Maps: what to see, eat and buy, with the way there.
const PLACES = { food: 'Food', sights: 'Sights', cafes: 'Cafes', shops: 'Shops' };
let placeTab = 'food', modeTab = null, ownList = null;  // ownList: what the person asked for in their own words
const listed = name => picks.some(x => x.to === known?.to && x.name === name), marks = () => { for (const b of document.querySelectorAll('button.plus')) { const on = listed(b.dataset.name); b.textContent = on ? '✓' : '+'; b.title = on ? 'Take it off the list' : 'Add to the list'; b.setAttribute('aria-label', `${b.title}: ${b.dataset.name}`); } };
const plus = p => { const b = button('plus', '+', () => { if (listed(p.name)) { picks = picks.filter(x => x.to !== known.to || x.name !== p.name); sheet(); } else pick(p); }); b.dataset.name = p.name; setTimeout(marks); return b; };
function around() {
  if (placeTab === 'own' && ownList?.to !== bill.trip.to) placeTab = 'food';
  const mine = bill, h = el('h2', '', `Around ${bill.trip.to}`), tabs = el('div', 'tabs'), list = el('div', 'places'), box = el('section', 'around', h, tabs, list);
  const draw = async () => {
    tabs.replaceChildren(...Object.entries(ownList && ownList.to === mine.trip.to ? { own: cap(ownList.words), ...PLACES } : PLACES).map(([k, n]) => { const b = button(k === placeTab ? 'on' : '', n, () => { placeTab = k; draw(); }); b.setAttribute('aria-pressed', k === placeTab); return b; }));
    const k = placeTab; list.replaceChildren(el('p', 'small', 'Looking on the map'));
    const [r, c] = await Promise.all([k === 'own' ? ownList : fetched('/around?kind=' + k), look(mine.trip.to)]); if (bill !== mine || k !== placeTab) return;
    if (r.start && r.start !== mine.trip.to) h.textContent = `Near ${r.start}`;
    const dishes = k === 'food' ? c.eat.slice(0, 4).map(x => x.name) : [], sightsHere = !r.places?.length && k === 'sights' ? c.see.slice(0, 5) : [];
    near = [...(r.places || []), ...sightsHere.map(x => ({ name: x.name }))];
    list.replaceChildren(dishes.length ? el('p', 'dishes', 'Try ', el('b', '', dishes.join(', '))) : '',
      ...(r.places || []).map((p, i, all) => el('div', 'place' + (p.day && p.day !== all[i - 1]?.day ? ' first' : ''), p.day && p.day !== all[i - 1]?.day ? el('b', 'day', p.day) : null, el('span', 'name', p.url ? link(p.name, p.url) : el('b', '', p.name), el('small', '', [p.eat ? 'to eat' : '', p.hours, p.rating ? `rated ${p.rating}` : p.what].filter(Boolean).join(', '))), el('a', 'route', p.km === null ? '' : p.km < 1 ? 'Next door' : `${p.km} km`, el('small', '', 'Route')), plus(p))).map((d, i) => { const a = d.querySelector('.route'); a.href = r.places[i].route; a.target = '_blank'; a.rel = 'noopener noreferrer'; return d; }),
      ...sightsHere.map(x => el('div', 'place', el('span', 'name', el('b', '', x.name), el('small', '', x.what)), plus({ name: x.name }))),
      r.map ? el('p', 'hint', r.places?.length ? '' : 'No list came back just now. ', link('See all on the map', r.map)) : '');
  };
  draw(); return box;
}

// The answer: one number, then what can be chosen: how to travel, where to sleep, what is near.
function result() {
  const { total, plan } = totals(), b = bill.budget, left = b ? b.amount - total.likely - plan.likely : 0, at = id => bill.lines.filter(l => id.test(l.id)), room = at(/^room$/)[0], tax = at(/^room_tax$/)[0];
  const date = room && /^\d{4}-/.test(room.nearby || '') ? `price of ${day(room.nearby)}` : room?.nearby ? 'prices of other nights' : '', guess = room?.label === 'assumed', noFlight = bill.missing.some(x => x.startsWith('flight_'));
  const fit = bill.missing.length ? noFlight ? 'No flight price for these days. Look at the other ways below.' : 'A price is missing, so this is not the whole trip' : !b ? '' : total.likely > b.amount ? `${rs(total.likely - b.amount)} over your ${rs(b.amount)}` : left < 0 ? `${rs(b.amount - total.likely)} left for food and rides, about ${rs(plan.likely)} needed` : `${unsure ? 'Would fit' : 'Fits'} your budget, ${rs(left)} left`;
  const hotel = bill.hotels?.all.find(h => room && room.name.startsWith(h.name)), facts = hotel ? [hotel.rating ? `rated ${hotel.rating} of 10` : '', hotel.away ? `${hotel.away.km} km from ${bill.hotels.sight}` : '', date].filter(Boolean).join(', ') : date;
  $('result').replaceChildren(
    el('p', total.likely ? 'sum' : 'sum none', total.likely ? rs(total.likely) : 'Choose how to travel'), el('p', 'covers', total.likely ? `For ${bill.covers}, ${bill.trip.people} ${bill.trip.people === 1 ? 'person' : 'people'}. About ${rs(total.likely + plan.likely)} with food and rides` : ''), fit ? el('p', 'fits' + (left < 0 || bill.missing.length ? ' over' : ''), fit) : '',
    travel(),
    room ? el('div', 'room', el('span', 'name', el('b', '', room.name), facts ? el('small', '', facts) : null, el('span', 'hint', room.source && !guess ? why('How we know', room.source, room.quote, '') : null, bill.hotels?.all.length > 1 ? button('plain', `See ${bill.hotels.all.length} hotels`, () => { draw('room'); show('full'); $('bill').querySelector('.hotels')?.scrollIntoView({ block: 'center' }); }) : null)),
      el('span', 'num', room.likely === null ? 'no price' : (guess ? 'about ' : '') + rs(room.likely), el('small', '', guess ? 'our estimate' : tax?.likely ? `and ${rs(tax.likely)} tax` : ''))) : '',
    el('div', 'acts', saver && total.likely ? b && total.likely > b.amount ? button('main', 'Find a way', () => send(`Find a way for ${rs(b.amount)}`)) : button('main', 'Make it cheaper', () => send('Can we make it cheaper?')) : null, button('', 'See every price', () => show('full'))),
    el('p', 'small', `Food and rides come on top, about ${rs(plan.likely)}, our estimate. Prices move, so open the page before you book.`),
    around());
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
function answer(text) { show('result'); asking = null; $('ask').textContent = ''; $('lead').textContent = text || (bill?.trip.to ? 'Pick what suits you, or tell me what to change.' : ''); $('tips').replaceChildren(); $('text').placeholder = 'Ask or change anything'; }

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
  if (!text || busy || local(text)) return;
  const from = view(), key = asking, note = picked, less = !!bill && /cheap|find a way|fixed|keep the|can change|expensive|less money|save/i.test(text) && !note; picked = '';
  if (key && bill) text = ASKS[key].full(text);  // a value that is changed later: "Mumbai" becomes "from Mumbai"
  busy = true; document.body.classList.add('busy'); $('text').value = ''; $('text').readOnly = true; $('send').disabled = true; log('me', text);
  const look_ = () => { if (!busy) return; if (from !== 'full') { show('wait'); $('ask').textContent = less && bill.budget && totals().total.likely > bill.budget.amount ? `Looking for a way for ${rs(bill.budget.amount)}` : less ? 'Looking for savings' : 'Looking for real prices'; $('lead').textContent = less ? 'Looking at other days, trains, buses and rooms' : 'on ticket and hotel pages, through Produck'; } Bot.set('look'); };
  const wait = from === 'start' ? Curtain.swap(look_) && 0 : setTimeout(() => { look_(); }, 350);
  const poll = setInterval(async () => {
    try { const p = await (await fetch('/progress?chat=' + chat)).json(); if (busy && p.services.length) { if (from !== 'full' && !less) $('lead').textContent = progress(p.services); Bot.write(p.services.reduce((a, x) => a + x.answered, 0) / 3); steps($('steps'), p.steps); } } catch { /* the answer itself will say what is wrong */ }
  }, 700);
  let r = null;
  try {
    const res = await fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ chat, text, off: [...off], choice, first: true }) });
    if (res.ok) r = await res.json();
  } catch { /* told below */ }
  clearTimeout(wait); clearInterval(poll); await Curtain.now;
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
  found(r.found || []); row(); sheet();
  $('work').textContent = r.no_credits ? 'Produck says the credits are used up, so some prices could not be searched.' : 'Prices found through Produck';
  const whole = r.bill && !r.bill.missing.length && JSON.stringify(totals().total) !== before;
  Bot.act(was && known?.to && was !== known.to ? 'show' : whole ? Bot.mood === 'worry' ? 'bow' : 'clap' : 'nod');  // another place, a new price, or just an answer
  const q = r.question; document.body.classList.toggle('low', !!r.bill);
  // Over the budget: nobody has to press for a way. The page looks for one itself, once for each trip.
  const trip = JSON.stringify([known?.from, known?.to, known?.go, known?.back, known?.people, known?.budget]);
  if (r.bill?.budget && !r.bill.missing.length && r.bill.total.likely > r.bill.budget.amount && from !== 'ways' && from !== 'full' && q !== 'cheaper' && !tried.has(trip)) { tried.add(trip); return send(`Find a way for ${rs(r.bill.budget.amount)}`); }
  if (!r.bill && r.ideas) { ask('to', r.text, r); $('ask').textContent = 'How about one of these?'; $('tips').replaceChildren(...r.ideas.map(x => button('', x, () => send(x)))); }
  else if (!r.bill) { ask(ASKS[q] ? q : 'to', r.month ? '' : q === key && key || !ASKS[q] ? short(r.text) : '', r); if (known?.to && !was) $('ask').textContent = `${known.to}, nice. ${$('ask').textContent}`; }
  else if (r.near || r.mode || r.go) {  // a question the map or the list of classes answers: the page moves to that part
    if (r.list) { ownList = r.list; if (r.list.places.some(p => p.day)) { picks = [...picks.filter(p => p.to !== known.to), ...r.list.places.map(p => ({ ...p, to: known.to, fresh: true }))]; sheet(); } } if (r.near) placeTab = r.near; if (r.mode) modeTab = r.mode; result(); answer(''); $('lead').replaceChildren(r.text, r.go ? ' ' : '', r.go ? link('Open the route', r.go) : '');
    const part = $('result').querySelector(r.near ? '.around' : r.mode ? '.travel' : '.sum'); setTimeout(() => part?.scrollIntoView({ block: r.mode ? 'center' : 'start', behavior: 'smooth' }), 80); modeTab = null;
  }
  else if (r.guide) guide(r);
  else if (q === 'cheaper' && (r.cheaper[0]?.gives || !r.cheaper.length)) plan(r);
  else if (q === 'cheaper') ways(r);
  else if (r.month) ask('dates', '', r);
  else if (q === 'aim' && r.choices?.length && r.choices.filter(x => x.total !== null).length < 2) answer('');  // nothing to choose between
  else if (q === 'aim' || q === 'elder' || q === 'people' && !told.includes('people')) ask(q, '', r);
  else if (q === 'hotel' && r.pair?.length && key === 'wish') ask('hotel', '', r);
  else if (from === 'full' || r.view === 'full') show('full');
  else if (note) answer(cap(note) + '.');
  else answer(bill.missing.length || !was || key && key !== 'wish' ? '' : short(r.text));
  Voice.reply(aloud()); if (!matchMedia('(pointer: coarse)').matches) $('text').focus({ preventScroll: true });
}

// Four places to begin with, each with its own picture.
async function ideas() {
  const all = (await Promise.all(['Goa', 'Jaipur', 'Srinagar', 'Kochi'].map(async to => [to, (await look(to)).see[0]]))).filter(x => x[1]);
  for (const [to, c] of all) { const b = button('pic', '', () => send(`I'm planning ${to}`), picture(c, c.img, () => { b.hidden = false; }), el('span', '', to)); b.hidden = true; $('ideas').append(b); }
  $('ideas').append(el('p', 'credit', 'Pictures from Wikimedia Commons: ', ...all.flatMap(([, c]) => [link(c.author, c.file), ', ']).slice(0, -1)));
}
// Speaking. One press begins a conversation: Bille listens, answers aloud and listens again, until the next press or "thank you, that is all".
// The browser turns the voice into text, and the text stands in the field for a moment before it is sent.
let Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
// An ear of our own: it records one sentence, until the person is quiet, and the program on this computer turns it into text. It works like the ear of a browser.
class Ear {
  async start() {
    const open = this.open = {}, done = (wrong, text) => { if (this.open !== open) return; this.stop(); if (wrong) this.onerror?.({ error: wrong }); else if (text) this.onresult?.({ results: [[{ transcript: text }]] }); this.onend?.(); };
    let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); } catch (e) { return done(e.name === 'NotFoundError' ? 'audio-capture' : 'not-allowed'); }
    const ctx = new AudioContext(), node = ctx.createScriptProcessor(2048, 1, 1), step = 2048 / ctx.sampleRate, kept = []; let floor = .02, loud = 0, still = 0, time = 0, top = 0, spoke = false;
    open.close = () => { node.onaudioprocess = null; stream.getTracks().forEach(t => t.stop()); ctx.close().catch(() => {}); open.close = null; $('mic').style.removeProperty('--level'); };
    if (this.open !== open) return open.close();
    node.onaudioprocess = async e => {
      const d = e.inputBuffer.getChannelData(0).slice(), v = Math.hypot(...d) / Math.sqrt(d.length), on = v > Math.max(.008, Math.min(.05, floor * 3)); time += step; top = Math.max(top, v); kept.push(d);
      if (!on) floor = floor * .9 + v * .1; $('mic').style.setProperty('--level', Math.min(1, v * 8).toFixed(2));
      loud = on ? loud + step : 0; still = on ? 0 : still + step; if (loud > .12) spoke = true;
      if (!spoke) { if (kept.length * step > .6) kept.shift(); if (time > 8) done(top < .0008 ? 'mute' : 'no-speech'); return; }
      if (still < .9 && kept.length * step < 25) return;
      const rate = ctx.sampleRate; open.close(); $('text').placeholder = 'One moment';
      const all = new Float32Array(kept.length * 2048); kept.forEach((k, i) => all.set(k, i * 2048));
      const out = new Int16Array(Math.floor(all.length * 16000 / rate)), by = rate / 16000;
      for (let i = 0; i < out.length; i++) { const a = Math.floor(i * by), b = Math.max(a + 1, Math.floor((i + 1) * by)); let s = 0; for (let j = a; j < b; j++) s += all[j]; out[i] = Math.max(-1, Math.min(1, s / (b - a))) * 32767; }
      try { const r = await fetch('/hear', { method: 'POST', headers: { 'Content-Type': 'audio/l16' }, body: out }), o = await r.json(); done(r.ok ? '' : 'silent', o.text); } catch { done('silent'); }
    };
    ctx.createMediaStreamSource(stream).connect(node); node.connect(ctx.destination); this.onstart?.();
  }
  stop() { const o = this.open; this.open = null; o?.close?.(); }
  abort() { this.stop(); }
}

const Voice = (() => {
  const mic = $('mic'); let on = false, ear = null, level = null, hint = '', quiet = 0, timer = 0;
  const say = text => new Promise(done => {
    if (!window.speechSynthesis?.getVoices().length || !text) return setTimeout(done, 300); const u = new SpeechSynthesisUtterance(text.replace(/₹\s?(\d[\d,]*\d|\d)/g, (m, n) => n.replace(/,/g, '') + ' rupees').replace(/\bkm\b/g, 'kilometres')), all = speechSynthesis.getVoices();
    u.voice = ['Google UK English Male', 'Microsoft Ryan', 'Microsoft George', 'Daniel'].map(n => all.find(v => v.name.startsWith(n))).find(Boolean) || all.find(v => v.lang === 'en-GB') || null; u.lang = 'en-GB'; u.rate = 1.05;
    const end = setTimeout(done, 2500 + text.length * 90); u.onend = u.onerror = () => { clearTimeout(end); done(); }; speechSynthesis.cancel(); speechSynthesis.speak(u);
  });
  const tell = text => { $('lead').textContent = text; };
  async function meter() {  // shows that a sound arrives, and says so when none does
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true }); if (!on || Speech === Ear) { stream.getTracks().forEach(t => t.stop()); return; }
      const ctx = new AudioContext(), a = ctx.createAnalyser(), d = new Uint8Array(a.fftSize = 512); ctx.createMediaStreamSource(stream).connect(a); let top = 0; const t0 = Date.now(), name = stream.getAudioTracks()[0]?.label || 'the microphone';
      const run = setInterval(() => { a.getByteTimeDomainData(d); const v = Math.max(...d.map(x => Math.abs(x - 128))) / 128; top = Math.max(top, v); mic.style.setProperty('--level', Math.min(1, v * 3).toFixed(2)); if (top < .012 && Date.now() - t0 > 5000) { top = 1; tell(`No sound comes from ${name}. Choose another microphone at the left of the address bar, or type.`); } }, 80);
      level = () => { clearInterval(run); stream.getTracks().forEach(t => t.stop()); ctx.close(); level = null; };
    } catch { /* the ear says what is wrong */ }
  }
  function listen() {
    if (!on || ear || busy) return; let heard = '', wrong = ''; ear = new Speech(); ear.lang = 'en-IN'; ear.interimResults = true; mic.classList.add('on'); $('text').value = ''; $('text').placeholder = 'Listening';
    let guard = 0; const watch = ms => { clearTimeout(guard); guard = setTimeout(() => { const e = ear; wrong = heard ? '' : 'silent'; try { e?.abort(); } catch { /* it ended by itself */ } setTimeout(() => { if (ear === e) e?.onend(); }, 400); }, ms); }; if (Speech !== Ear) watch(9000);  // some browsers never answer: nobody waits for ever
    ear.onresult = e => { if (Speech !== Ear) watch(4000); heard = [...e.results].map(r => r[0].transcript).join(' ').trim(); $('text').value = heard; };
    ear.onerror = e => { wrong = e.error; };
    ear.onend = () => {
      if (!ear) return; clearTimeout(guard); ear = null; mic.classList.remove('on'); $('text').placeholder = hint; if (!on) return;
      if (heard) { quiet = 0; timer = setTimeout(() => { if (/^\W*(?:ok |okay |no )*(?:thank you|thanks|that is all|that's all|stop|goodbye|bye)\b.{0,25}$/i.test(heard)) { $('text').value = ''; stop(); tell('My pleasure. Your list stays here.'); Bot.act('bow'); say('My pleasure.'); } else send(heard); }, 650); return; }
      if ((wrong === 'no-speech' || !wrong) && quiet++ < 1) return listen();
      stop(); tell({ 'not-allowed': 'The browser does not allow the microphone here. Press the sign at the left of the address bar to allow it.', 'audio-capture': 'I find no microphone on this computer.', mute: 'No sound comes from the microphone. Choose another one at the left of the address bar, or type.', network: 'The browser could not reach its speech service. You can type instead.', silent: 'This browser gives me no words back. Chrome or Edge on this computer should, or type and I go on.' }[wrong] || 'I heard nothing. Press the microphone when you want to speak.');
    };
    try { ear.start(); } catch { ear = null; stop(); }
  }
  function start() {
    if (!isSecureContext) return tell(`Browsers allow the microphone only on a safe address. On this computer, open http://localhost:${location.port || 80}`);
    if (!Speech) return tell('This browser cannot turn a voice into text. Chrome and Edge can.');
    on = true; quiet = 0; hint = $('text').placeholder; mic.setAttribute('aria-label', 'Stop the conversation'); document.body.classList.add('talking'); if (Speech !== Ear) meter(); listen();
  }
  function stop() { on = false; clearTimeout(timer); level?.(); const e = ear; ear = null; e?.stop(); if (e) $('text').placeholder = hint; window.speechSynthesis?.cancel(); mic.classList.remove('on'); mic.style.removeProperty('--level'); document.body.classList.remove('talking'); mic.setAttribute('aria-label', 'Speak with Bille'); }
  mic.hidden = false; mic.title = 'Speak with Bille. Your browser turns the voice into text; in Chrome, Google does this.'; mic.setAttribute('aria-label', 'Speak with Bille'); mic.onclick = () => on ? stop() : start(); window.speechSynthesis?.getVoices();
  if (navigator.mediaDevices || !isSecureContext) fetch('/hear').then(r => r.json()).then(r => { if (r.ready) { Speech = Ear; mic.title = 'Speak with Bille. Your voice stays on this computer.'; } }).catch(() => {});
  return { get on() { return on; }, async reply(text) { if (!on || busy) return; await say(text); hint = $('text').placeholder; listen(); } };
})();
// What Bille says aloud: what stands on the page, in two sentences.
const near100 = s => s.replace(/₹([\d,]+)/, (_, n) => { n = +n.replace(/,/g, ''); return rs(n < 1000 ? n : Math.round(n / 100) * 100); });  // the exact number is on the page
function aloud() {
  const v = view(), a = $('ask').textContent, b = $('lead').textContent, sum = $('tips').querySelector('.plan .sum')?.textContent, gives = [...$('tips').querySelectorAll('.plan .part .name')].map(x => x.firstChild.textContent).join(', ');
  const m = bill && reply.match(/New total: about (₹[\d,]*\d)(?:, (₹[\d,]*\d (?:less|more)))?/), b0 = bill?.budget, left = b0 ? b0.amount - totals().total.likely - totals().plan.likely : 0, first = reply.slice(0, reply.indexOf('New total')).split(/(?<=[.!?]) /)[0];
  if (v === 'result' && m) return `${first.length < 70 ? first : ''} About ${near100(m[1])} now${m[2] ? `, ${near100(m[2])}` : ''}. ${!b0 ? '' : left >= 0 ? 'It fits your budget.' : totals().total.likely <= b0.amount ? `With food and rides it is about ${rs(Math.round(-left / 100) * 100)} over.` : 'It is over your budget.'}`.trim();
  return v === 'result' ? short(reply) : last?.guide ? b.split(/(?<=[.!?])\s+(?=[A-Z])/)[0] : sum ? `${a}: ${sum}. ${gives}.` : [b, a].filter(Boolean).join(' ');
}
Bot.pulled(() => { if ($('text').value.trim()) send($('text').value); else Curtain.swap(() => { $('ask').textContent = $('ask').textContent === 'Where do you want to go?' ? 'What will the trip really cost?' : 'Where do you want to go?'; Bot.act('sip'); }); });
$('form').onsubmit = e => { e.preventDefault(); send($('text').value); };
$('close').onclick = () => answer('');
ideas();
rows([]);
