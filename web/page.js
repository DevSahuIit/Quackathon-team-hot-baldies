// The page only shows what the server sends. All prices, labels and sums come from the bill.
const $ = id => document.getElementById(id);
const chat = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const rs = v => '₹' + Math.round(v).toLocaleString('en-IN');
const GROUPS = { 'must pay': 'Must pay', 'daily spending': 'Daily spending', 'your choice': 'Your choice', reserve: 'Reserve' };
const NAMES = { exa: 'Exa', tavily: 'Tavily', frankfurter: 'Frankfurter', 'open-meteo-geocoding': 'Open-Meteo' };
const KEYS = ['low', 'likely', 'high'];
let bill = null, changed = new Set(), choice = {}, busy = false;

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

function blank() {
  const s = $('bill');
  s.replaceChildren(el('h2', '', 'Your bill'), el('p', 'between', 'It fills in after your first message.'));
  for (const [g, names] of [['Must pay', ['Flight there', 'Flight back', 'Bags and booking fee', 'Airport rides', 'Room', 'Room tax']], ['Daily spending', ['Food', 'Local travel']], ['Your choice', ['Activities, insurance, seats']], ['Reserve', ['For delays and surprises']]]) {
    s.append(el('div', 'group', g), ...names.map(n => el('div', 'blank', el('span', '', n))));
  }
}

function line(l, top, v) {
  const d = el('details', 'line'), found = l.likely !== null, on = taken(l);
  if (!found) d.classList.add('none');
  if (!on) d.classList.add('out');
  if (changed.has(l.id)) d.classList.add('new');
  const bar = el('span', 'range');
  if (found) for (const [k, n] of [['--a', 'low'], ['--m', 'likely'], ['--b', 'high']]) bar.style.setProperty(k, 100 * v[n] / top + '%');
  else bar.style.visibility = 'hidden';
  bar.setAttribute('aria-hidden', 'true');
  const num = el('span', 'num' + (l.label === 'assumed' ? ' pencil' : ''), el('span', '', found ? rs(v.likely) : 'no price'));
  d.append(el('summary', '', el('span', 'name', l.name), bar, el('span', 'how', l.label), num));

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
  const times = l.id === 'flight_out' ? bill.flight_times.out : l.id === 'flight_back' ? bill.flight_times.back : [];
  if (times.length) more.append(el('p', '', 'Some direct flights that day:'), el('ul', '', ...times.map(f => el('li', '', `${f.leaves} ${f.frm} to ${f.lands} ${f.to}, ${f.airline}`))));
  if (l.group === 'your choice') {
    const b = el('input'); b.type = 'checkbox'; b.checked = on;
    b.onchange = () => { choice[l.id] = b.checked; changed = new Set(['reserve']); draw(l.id); };
    more.append(el('label', '', b, ' Count this in the total'));
  }
  d.append(more);
  const out = [d];
  if (l.nearby) {
    const date = /^\d{4}-/.test(l.nearby) ? new Date(l.nearby + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long' }) : null;
    out.push(el('p', date ? 'warn' : 'near', date ? `Not your day: this price is for ${date}.` : `Prices from other nights, ${l.nearby}.`));
  }
  if (airport) out.push(el('p', 'warn', airport.trim()));
  return out;
}

function draw(open) {
  if (!bill) return blank();
  const s = $('bill'), t = bill.trip, { reserve, total } = totals();
  const day = (d, o) => new Date(d + 'T12:00').toLocaleDateString('en-IN', { day: 'numeric', month: 'long', ...o });
  s.replaceChildren(
    el('h2', '', `${t.from} to ${t.to}, ${day(t.go)} to ${day(t.back, { year: 'numeric' })}, ${t.people} ${t.people === 1 ? 'person' : 'people'}`),
    el('p', 'sum', rs(total.likely)),
    el('p', 'between', `Likely price for everyone. It could be ${rs(total.low)} to ${rs(total.high)}.`));
  if (bill.missing.length) s.append(el('p', 'gap', 'Not in this total, because no price was found: ' + bill.lines.filter(l => bill.missing.includes(l.id)).map(l => l.name).join(', ') + '.'));
  const part = bill.flights_and_room, known = !['flight_out', 'flight_back', 'room'].some(x => bill.missing.includes(x));
  if (known) {
    const i = el('i'); i.style.width = 100 * part / total.likely + '%';
    const bar = el('div', 'split', i, el('b')); bar.setAttribute('aria-hidden', 'true');
    s.append(bar, el('p', 'halves', el('span', '', `Flights and room ${rs(part)}`), el('span', '', `Everything else ${rs(total.likely - part)}`)));
  }
  if (bill.budget) {
    const left = bill.budget.amount - total.likely;
    s.append(el('p', 'budget' + (left < 0 ? ' over' : ''), bill.missing.length ? `Budget ${rs(bill.budget.amount)}: a price is missing, so I cannot say` : left < 0 ? `${rs(-left)} over your budget of ${rs(bill.budget.amount)}` : `Fits your budget of ${rs(bill.budget.amount)}, ${rs(left)} left`));
  }
  s.append(el('p', 'key', el('span', 'print', 'Printed'), ' numbers were found or calculated. ', el('span', 'pencil', 'Pencilled'), ' numbers are assumed. Open a line to see why.', el('span', 'bars', ' The small bars run from the low to the high price.')));
  const top = Math.max(...bill.lines.map(l => l.high || 0));
  for (const [g, name] of Object.entries(GROUPS)) {
    const ls = bill.lines.filter(l => l.group === g), v = l => l.id === 'reserve' ? reserve : l;
    const sum = ls.filter(l => taken(l) && l.likely !== null).reduce((a, l) => a + v(l).likely, 0);
    s.append(el('div', 'group', el('span', '', name), el('span', '', rs(sum))));
    for (const l of ls) s.append(...line(l, top, v(l)).map((n, i) => { if (!i && l.id === open) n.open = true; return n; }));
  }
  s.append(el('p', 'foot', bill.not_checked.join('. ') + '. Prices come from stored copies of web pages and move. Look again before you book.'));
}

function tips(list) {
  $('tips').replaceChildren(...list.map(t => { const b = el('button', '', t); b.type = 'button'; b.onclick = () => send(t); return b; }));
}
function say(cls, text) { const p = el('p', cls, text); $('log').append(p); $('log').scrollTop = 1e9; return p; }
function services(list) {
  return list.map(x => `${NAMES[x.service] || x.service}: ${x.answered} answered` + (x.refused ? `, ${x.refused} not (${x.why})` : '')).join('. ');
}

async function send(text) {
  text = text.trim();
  if (!text || busy) return;
  busy = true; $('form').querySelector('button').disabled = true; $('text').value = ''; tips([]);
  say('me', text);
  $('work').textContent = 'Working on it';
  const look = setInterval(async () => {
    try { const p = await (await fetch('/progress')).json(); if (busy && p.length) $('work').textContent = 'Searching. ' + services(p); } catch { /* the answer itself will say what is wrong */ }
  }, 700);
  try {
    const off = [...document.querySelectorAll('.off input:checked')].map(x => x.value);
    const res = await fetch('/say', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ chat, text, off, choice }) });
    if (!res.ok) throw new Error();
    const r = await res.json();
    clearInterval(look);
    changed = new Set(r.changed.map(c => c.id));
    choice = r.choice;
    if (r.bill) { bill = r.bill; draw(); }
    say('it', r.text);
    if (r.no_credits) say('bad', 'Produck says the credits are used up, so some prices could not be searched.');
    $('work').textContent = (r.saved ? 'Saved answers, not live. ' : '') + (r.services.length ? services(r.services) + '.' : bill ? 'Nothing had to be searched.' : '');
    tips(!r.bill ? ["I'm planning Goa"] : r.question === 'dates' ? ['8 to 12 January', 'Next weekend'] : r.question === 'people' ? ['2 people', 'Family of 4'] : r.question === 'budget' ? ['80000', 'No budget'] : [`What if we are ${r.bill.trip.people + 1}?`, 'One more night', 'A week later']);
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
blank();
