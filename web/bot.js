// Bille: one soft shape with two eyes, straight brows, a monocle, a small moustache and a bow tie. It flows from form to form: a bill at rest, a drop while it looks for prices, a seal when the price is ready.
// Manners of a butler: it nods, bows, claps and shows the way, and hardly shows a feeling: only the brows and the tips of the moustache move. What it says comes from the bill on the page. It decides nothing and asks nobody.
const Bot = (() => {
  const box = document.getElementById('bot'), N = 72, calm = matchMedia('(prefers-reduced-motion: reduce)');
  box.innerHTML = `<svg viewBox="0 0 100 112" aria-hidden="true"><ellipse class="shade" cx="50" cy="106" rx="22" ry="2.6"/><g class="all"><path class="skin"/>
    <g class="face"><ellipse class="eye"/><ellipse class="eye"/><ellipse class="pupil"/><ellipse class="pupil"/><g class="lens"><circle r="12.500"/><path d="M8.800 8.800q6 9 1 18"/></g><path class="brow"/><path class="brow"/><path class="tache"/></g>
    <path class="tie" d="M0 0l-8-4.600q-2-.6-2 1.400v6.400q0 2 2 1.400zM0 0l8-4.600q2-.6 2 1.400v6.400q0 2-2 1.400z"/></g>
    <g class="dots"><circle r="3"/><circle r="3"/><circle r="3"/></g><ellipse class="glove" rx="4.4" ry="6.6"/><ellipse class="glove" rx="4.4" ry="6.6"/></svg>`;
  const $ = q => box.querySelector(q), $$ = q => [...box.querySelectorAll(q)], skin = $('.skin'), all = $('.all'), eyes = $$('.eye'), pupils = $$('.pupil'), brows = $$('.brow'), tache = $('.tache'), lens = $('.lens'), tie = $('.tie'), dots = $$('.dots circle'), gloves = $$('.glove'), shade = $('.shade');
  // The forms, each as points around the middle
  const round = (a, b, n) => t => { const r = (Math.abs(Math.cos(t) / a) ** n + Math.abs(Math.sin(t) / b) ** n) ** (-1 / n); return [r * Math.cos(t), r * Math.sin(t)]; };
  const torn = (f, b) => t => { const [x, y] = f(t); return [x, y + Math.max(0, y / b) ** 6 * 4 * Math.cos(x / 27 * Math.PI * 3)]; };  // the lower edge of a paper bill
  const FORM = {
    bill: torn(round(29, 38, 6), 38), low: torn(round(33, 32, 5), 32), drop: round(31, 31, 2), way: t => { const [x, y] = round(36, 27, 2.6)(t); return [x + (x > 0 ? 7 * (1 - (y / 27) ** 2) : 0), y]; },
    seal: t => { const r = 33 + 2.6 * Math.cos(10 * t); return [r * Math.cos(t), r * Math.sin(t)]; },
  };
  for (const k in FORM) FORM[k] = Array.from({ length: N }, (_, i) => FORM[k](i / N * 2 * Math.PI));
  // What each mood and each gesture wants. x, y: where; turn: degrees; wide, tall: stretch; ex, ey: the face; open: height of the eyes; tilt: of the eyes; hand: [x, y] of each glove, from the middle.
  // brow: both up, one: the right one up alone, sad: inner ends up; curl: tips of the moustache up, long: its half width
  const BASE = { form: 'bill', x: 0, y: 0, turn: 0, wide: 1, tall: 1, ex: 0, ey: -11, open: 15, tilt: 0, tie: 1, hand: null, brow: 0, one: 1.5, sad: 0, curl: 1.5, long: 10 };
  const MOOD = { idle: {}, happy: { open: 13.5, brow: 1.5, curl: 5, long: 11.5 }, worry: { form: 'low', y: 6, open: 14, tilt: 6, ey: -8, brow: .5, one: 0, sad: 13, curl: -3.5, long: 9 }, look: { form: 'drop', open: 16, ey: 1, tie: 0, brow: -.5, one: 1.5, curl: 0, long: 8 } };
  const AT = [[-22, 16], [22, 16]], apart = [[-15, 23], [15, 23]], shut = [[-4.2, 25], [4.2, 25]];
  const ACT = {
    nod: [[{ y: 5, ey: -6, tall: .95, wide: 1.03, brow: 2, long: 11 }, 200], [{}, 260]],
    bow: [[{ turn: 13, y: 8, x: 3, ey: -2, ex: 3, open: 10, tall: .92, brow: -1, one: 0, hand: [[-13, 17], [37, 20]] }, 950], [{}, 420]],
    clap: [[{ form: 'seal', tie: 0, hand: apart, ey: -6, brow: 0, curl: 5, long: 11 }, 380], ...[0, 1, 2].flatMap(() => [[{ form: 'seal', hand: shut, tall: .97, wide: 1.03, tie: 0, open: 13, ey: -6, brow: 1, curl: 6.5, long: 12 }, 150], [{ form: 'seal', tie: 0, hand: apart, ey: -6, brow: 0, curl: 5, long: 11 }, 190]]), [{ y: 5, ey: -4, open: 11, hand: [[-13, 17], [24, 22]] }, 620], [{}, 300]],
    show: [[{ form: 'way', x: 4, turn: -4, ex: 5, ey: -1, tie: 0, one: 0, brow: -1, open: 13, curl: 4, hand: [[-20, 16], [51, -3]] }, 1050], [{ y: 4, ey: -6 }, 240], [{}, 300]],
    lens: [[{ hand: [AT[0], [21, -4]], ex: -2, turn: -3, one: 4 }, 420], [{ hand: [AT[0], [21, -7]], ex: -1, ey: -12, one: 4.5, curl: 3 }, 480], [{}, 300]],
    aside: [[{ ex: -6, turn: -2, one: 4 }, 900], [{ ex: 6, turn: 2, long: 8.5, curl: 3 }, 800], [{}, 300]],
    hop: [[{ y: 7, tall: .84, wide: 1.1 }, 130], [{ y: -12, tall: 1.08, wide: .95 }, 190], [{}, 300]],
  };
  // Springs: every value runs after its wish and swings a little, so nothing ever jumps
  const spring = (v, k, c) => ({ v, to: v, s: 0, k, c }), run = (p, dt) => { p.s += ((p.to - p.v) * p.k - p.s * p.c) * dt; p.v += p.s * dt; return p.v; };
  const S = Object.fromEntries(['x', 'y', 'turn', 'wide', 'tall', 'ex', 'ey', 'open', 'tilt', 'tie', 'brow', 'one', 'sad', 'curl', 'long'].map(k => [k, spring(BASE[k], k === 'ex' || k === 'ey' ? 130 : 190, k === 'ex' || k === 'ey' ? 17 : 15)]));
  const P = FORM.bill.map(([x, y], i) => [spring(x, 150 + 45 * Math.sin(i * .9), 13), spring(y, 150 + 45 * Math.cos(i * .7), 13)]);  // a different stiffness around the edge makes it flow
  const H = AT.map(([x, y]) => [spring(x, 260, 21), spring(y, 260, 21), spring(0, 240, 20)]);
  let mood = 'idle', facts = () => [], n = 0, timer = 0, next = 0, busy = false, seen = 0, done = 0, t0 = 0, orbit = 0, blink = 2, still = 0, roam = [0, 0], px = 0, py = 0;
  function want(w = {}) {
    const q = { ...BASE, ...MOOD[mood], ...w };
    for (const k in S) S[k].to = q[k];
    FORM[q.form].forEach(([x, y], i) => { P[i][0].to = x; P[i][1].to = y; });
    H.forEach((h, i) => { const [x, y] = (q.hand || AT)[i]; h[0].to = x; h[1].to = y; h[2].to = q.hand ? 1 : 0; });
    if (calm.matches) { [...Object.values(S), ...P.flat(), ...H.flat()].forEach(p => { p.v = p.to; p.s = 0; }); draw(0); }
  }
  function draw(t) {
    const live = calm.matches ? 0 : 1, breath = live * Math.sin(t * 1.5), stir = live * (mood === 'look' ? 2.4 : .35);
    const pts = P.map(([x, y], i) => { const a = i / N * 2 * Math.PI, r = 1 + stir * (Math.sin(3 * a + t * 2.6) + .7 * Math.sin(2 * a - t * 1.9)) / 45; return [x.v * r, y.v * r]; });
    const mid = (a, b) => `${((a[0] + b[0]) / 2).toFixed(2)} ${((a[1] + b[1]) / 2).toFixed(2)}`;
    skin.setAttribute('d', `M${mid(pts[N - 1], pts[0])}` + pts.map((p, i) => `Q${p[0].toFixed(2)} ${p[1].toFixed(2)} ${mid(p, pts[(i + 1) % N])}`).join('') + 'z');
    all.setAttribute('transform', `translate(${50 + S.x.v} ${60 + S.y.v - breath * .7}) rotate(${S.turn.v}) scale(${S.wide.v} ${S.tall.v * (1 + breath * .008)})`);
    const ex = S.ex.v + px * 3.5, ey = S.ey.v + py * 2.5, shut = blink < .3 && live ? Math.sin(blink / .3 * Math.PI) ** 2 : 0, shutter = 1 - shut;  // closes and opens softly
    eyes.forEach((e, i) => {  // white eyes with dark pupils: the face glides a little, the pupils further
      const side = i ? 1 : -1, ry = Math.max(.9, S.open.v / 2 * (i ? 1.06 : 1) * shutter), cx = ex + side * (11 - Math.abs(ex) * .1), rx = (i ? 9.3 : 8.5) * (1 - side * ex * .01), put = (o, a) => { for (const k in a) o.setAttribute(k, a[k]); };
      put(e, { cx, cy: ey, rx, ry, transform: `rotate(${side * S.tilt.v} ${cx} ${ey})` });
      put(pupils[i], { cx: cx + Math.max(-3.8, Math.min(3.8, px * 3.6 + S.ex.v * .4)), cy: ey + Math.max(-ry * .4, Math.min(ry * .4, py * 3.4 + (S.ey.v + 11) * .25)), rx: 4.4, ry: Math.min(4.4, ry * .82) });
      if (i) put(lens, { transform: `translate(${cx} ${ey})` });
    });
    brows.forEach((b, i) => { const side = i ? 1 : -1, cx = ex + side * (i ? 11.5 : 12), y = ey - (i ? 16.2 + S.one.v : 11.8) - S.brow.v + shut * 1.6 - py * .8; b.setAttribute('d', `M${cx - 6} ${y}h12`); b.setAttribute('transform', `rotate(${side * S.sad.v} ${cx} ${y})`); });
    const w = S.long.v, c = S.curl.v + live * Math.sin(t * 2.3) * .35, half = k => `C${k * w * .25} -3 ${k * w * .55} -1.8 ${k * w * .74} ${-.1 - c * .2}Q${k * w * .9} ${-c * .5} ${k * w} ${-c}`, back = k => `Q${k * w * .85} ${2.6 - c * .5} ${k * w * .5} 2.3Q${k * w * .2} 2.7 0 .6`;
    tache.setAttribute('d', `M0 -1.4${half(1)}${back(1)}${back(-1).replace(/^Q(\S+) (\S+) (\S+) (\S+)Q(\S+) (\S+) 0 .6$/, `Q$5 $6 $3 $4Q$1 $2 ${-w} ${-c}`)}Q${-w * .9} ${-c * .5} ${-w * .74} ${-.1 - c * .2}C${-w * .55} -1.8 ${-w * .25} -3 0 -1.4z`);
    tache.setAttribute('transform', `translate(${ex * .9} ${ey + 17.5 - shut * .6})`);
    tie.setAttribute('transform', `translate(${S.ex.v * .3} 21) scale(${Math.max(0, S.tie.v)})`);
    H.forEach((h, i) => gloves[i].setAttribute('transform', `translate(${50 + S.x.v + h[0].v} ${60 + S.y.v + h[1].v}) rotate(${i ? -18 : 18}) scale(${Math.max(0, h[2].v)})`));
    dots.forEach((d, i) => { const a = orbit + i * 2.094, r = 43; d.setAttribute('cx', 50 + Math.cos(a) * r); d.setAttribute('cy', 60 + Math.sin(a) * r * .98); });
    shade.setAttribute('rx', 22 + S.y.v * .5);
  }
  function frame(ms) {
    requestAnimationFrame(frame); if (calm.matches || document.hidden) { t0 = ms; return; }
    const dt = Math.min(.05, (ms - t0) / 1000); t0 = ms; orbit += dt * 1.9; blink -= dt; if (blink < 0) blink = Math.random() < .2 ? .34 : 2.2 + Math.random() * 3;  // now and then twice
    if ((still -= dt) < 0) { still = .9 + Math.random() * 2.2; roam = Math.random() < .35 ? [0, 0] : [Math.random() * 1.8 - .9, Math.random() * 1.1 - .5]; }  // nobody moves the pointer: the eyes wander
    for (let i = 0; i < 3; i++) for (const p of [...Object.values(S), ...P.flat(), ...H.flat()]) run(p, dt / 3);
    draw(ms / 1000);
  }
  function act(name) {  // a new gesture takes over from the one before, from wherever the shape is now
    clearTimeout(next); if (calm.matches) return want();
    const turns = [...ACT[name]]; busy = true; box.dataset.act = name;
    (function go() { const t = turns.shift(); if (!t) { busy = false; delete box.dataset.act; return want(); } want(t[0]); next = setTimeout(go, t[1]); })();
  }
  addEventListener('pointermove', e => {
    const r = box.getBoundingClientRect(), x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height * .45, d = Math.hypot(x, y) || 1, k = Math.min(1, d / 160);
    aim = [x / d * k, y / d * k]; still = 2.5; roam = null;
  }, { passive: true });
  let aim = [0, 0]; setInterval(() => { const on = mood !== 'look' && !busy && !calm.matches, g = on ? roam || aim : mood === 'look' && !calm.matches ? [Math.cos(orbit) * .8, Math.sin(orbit) * .7] : [0, 0]; px += (g[0] - px) * .16; py += (g[1] - py) * .16; }, 16);  // the eyes follow the pointer, or the dots while it looks for prices
  function set(m) {
    if (m === 'look' || mood === 'look') { clearTimeout(next); busy = false; delete box.dataset.act; }
    mood = m; box.dataset.mood = m; write(0); if (!busy) want();
  }
  function write(k) {
    k = Math.floor(k); dots.forEach((d, i) => d.classList.toggle('on', i < k));
    if (mood === 'look' && k > seen && !busy) act('nod');  // an answer came in
    seen = k;
  }
  function tell(text) {
    const p = document.getElementById('says'); p.textContent = text; p.classList.add('on');
    clearTimeout(timer); timer = setTimeout(() => p.classList.remove('on'), 6000);
  }
  box.onclick = () => { act(['hop', 'bow', 'lens'][n % 3]); const f = facts(); if (f.length) tell(f[n % f.length]); n++; };
  setInterval(() => { if (!busy && mood !== 'look' && !document.hidden && !calm.matches) act(['aside', 'lens', 'aside', 'hop'][done++ % 4]); }, 11000);  // left alone, it looks around
  set('idle'); draw(0); requestAnimationFrame(t => { t0 = t; frame(t); }); setTimeout(() => { if (!busy && mood === 'idle') act('bow'); }, 700);
  return { set, act, write: k => write(Math.min(3, k)), facts: f => { facts = f; n = 0; }, get mood() { return mood; } };
})();
