// Bille: one soft shape with two eyes, straight brows, a monocle, a small moustache and a bow tie. Large above the first question, with tea; then small and plain, only the face, on the field where the person writes. It flows from form to form: a soft block at rest, a drop while it looks for prices, a seal when the price is ready.
// Manners of a butler: it nods, bows, claps and shows the way, and hardly shows a feeling: only the brows and the tips of the moustache move. What it says comes from the bill on the page. It decides nothing and asks nobody.
const Bot = (() => {
  const box = document.getElementById('bot'), N = 72, calm = matchMedia('(prefers-reduced-motion: reduce)');
  box.innerHTML = `<svg viewBox="0 0 100 112" aria-hidden="true"><g class="all"><path class="skin"/>
    <g class="face"><clipPath id="cutL"><rect/></clipPath><clipPath id="cutR"><rect/></clipPath><g clip-path="url(#cutL)"><ellipse class="eye"/><ellipse class="pupil"/></g><g clip-path="url(#cutR)"><ellipse class="eye"/><ellipse class="pupil"/></g><path class="lid"/><path class="lid"/><g class="lens"><circle r="9.800"/><path d="M7 7q4.500 6 1.500 12"/></g><path class="brow"/><path class="brow"/><path class="tache"/></g>
    <path class="tie" d="M0 0l-8-4.600q-2-.6-2 1.400v6.400q0 2 2 1.400zM0 0l8-4.600q2-.6 2 1.400v6.400q0 2-2 1.400z"/></g>
    <g class="dots"><circle r="3"/><circle r="3"/><circle r="3"/></g><g class="cup"><path class="steam" d="M-2-8q-2-3 0-5.500t0-5.500M3-8q-2-3 0-5.500t0-5.500"/><path class="ear" d="M6.500-3.500q5-.5 4 3t-5.500 2.500"/><path class="china" d="M-7-5.500H7.500q0 9-4.500 10.500h-5.500q-4.500-1.500-4.500-10.500z"/><path class="rim" d="M-7-5.500H7.500"/></g><ellipse class="glove" rx="3.300" ry="4.300"/><ellipse class="glove" rx="3.300" ry="4.300"/></svg>`;
  // His own small curtain, on a golden rod, with a cord to pull as on a lamp. It hangs in front of him and is as large as he is.
  box.insertAdjacentHTML('beforeend', `<svg class="drape" viewBox="0 0 100 112" aria-hidden="true"><defs><linearGradient id="fold"><stop offset="0" stop-color="#14296b"/><stop offset=".45" stop-color="#3156bf"/><stop offset="1" stop-color="#182f78"/></linearGradient></defs>${'<path class="cloth"/>'.repeat(10)}<path class="hem"/><path class="hem"/><path class="band"/><path class="band"/><path class="rod" d="M-19-9H119"/><circle class="knob" cx="-21" cy="-9" r="3.600"/><circle class="knob" cx="121" cy="-9" r="3.600"/><g class="cord"><path class="reach" d="M0-8V60"/><path class="string"/><path class="tassel" d="M-2.600 0h5.200l1.800 10.500h-8.800z"/><circle class="knob" r="3"/></g></svg>`);
  const $ = q => box.querySelector(q), $$ = q => [...box.querySelectorAll(q)], skin = $('.skin'), all = $('.all'), eyes = $$('.eye'), pupils = $$('.pupil'), brows = $$('.brow'), lids = $$('.lid'), cuts = $$('clipPath rect'), tache = $('.tache'), lens = $('.lens'), tie = $('.tie'), dots = $$('.dots circle'), gloves = $$('.glove'), cup = $('.cup');
  // The forms, each as points around the middle
  const round = (a, b, n) => t => { const r = (Math.abs(Math.cos(t) / a) ** n + Math.abs(Math.sin(t) / b) ** n) ** (-1 / n); return [r * Math.cos(t), r * Math.sin(t)]; };
  const FORM = {
    bill: t => { const [x, y] = round(31, 36, 3.4)(t); return [x * (1 + y / 36 * .05), y]; }, chibi: round(33, 29, 2.7), low: round(34, 31, 3), drop: round(31, 31, 2), way: t => { const [x, y] = round(36, 27, 2.6)(t); return [x + (x > 0 ? 7 * (1 - (y / 27) ** 2) : 0), y]; },
    seal: t => { const r = 33 + 2.6 * Math.cos(10 * t); return [r * Math.cos(t), r * Math.sin(t)]; },
  };
  for (const k in FORM) FORM[k] = Array.from({ length: N }, (_, i) => FORM[k](i / N * 2 * Math.PI));
  // What each mood and each gesture wants. x, y: where; turn: degrees; wide, tall: stretch; ex, ey: the face; open: height of the eyes; tilt: of the eyes; hand: [x, y] of each glove, from the middle.
  // cup: the tea is in the right glove
  // brow: both up, one: the right one up alone, sad: inner ends up; curl: tips of the moustache up, long: its half width
  const BASE = { form: 'bill', x: 0, y: 0, turn: 0, wide: 1, tall: 1, ex: 0, ey: -11, open: 17, tilt: 0, tie: 1, hand: null, brow: 0, one: 1.5, sad: 0, curl: 1.5, long: 10, cup: 0, lid: .4 };
  const MOOD = { idle: { cup: 1, hand: [[-15, 27], [25, 19]] }, happy: { cup: 1, hand: [[-15, 27], [25, 19]], open: 17, lid: .45, brow: 1.5, curl: 5, long: 11.5 }, worry: { form: 'low', y: 6, open: 16, tilt: 9, ey: -8, brow: .5, one: 0, sad: 13, lid: .34, curl: -3.5, long: 9 }, look: { form: 'drop', open: 16, ey: 1, tie: 0, lid: .26, brow: -.5, one: 1.5, curl: 0, long: 8 } };
  const AT = [[-22, 16], [22, 16]], apart = [[-15, 23], [15, 23]], shut = [[-4.2, 25], [4.2, 25]];
  const ACT = {
    nod: [[{ y: 5, ey: -6, tall: .95, wide: 1.03, brow: 2, long: 11 }, 200], [{}, 260]],
    bow: [[{ turn: 13, y: 8, x: 3, ey: -2, ex: 3, lid: .6, tall: .92, brow: -1, one: 0, hand: [[-13, 17], [37, 20]] }, 950], [{}, 420]],
    clap: [[{ form: 'seal', tie: 0, hand: apart, ey: -6, brow: 0, curl: 5, long: 11 }, 380], ...[0, 1, 2].flatMap(() => [[{ form: 'seal', hand: shut, tall: .97, wide: 1.03, tie: 0, lid: .62, ey: -6, brow: 1, curl: 6.5, long: 12 }, 150], [{ form: 'seal', tie: 0, hand: apart, ey: -6, brow: 0, curl: 5, long: 11 }, 190]]), [{ y: 5, ey: -4, lid: .6, hand: [[-13, 17], [24, 22]] }, 620], [{}, 300]],
    show: [[{ form: 'way', x: 4, turn: -4, ex: 5, ey: -1, tie: 0, one: 0, brow: -1, open: 15, curl: 4, hand: [[-20, 16], [51, -3]] }, 1050], [{ y: 4, ey: -6 }, 240], [{}, 300]],
    sip: [[{ cup: 1, hand: [[-15, 27], [17, 13]], ey: -9 }, 380], [{ cup: 1, hand: [[-15, 27], [10, 8]], ey: -12, lid: .8, brow: 2, turn: -3 }, 1300], [{ cup: 1, hand: [[-15, 27], [21, 18]], lid: .5, curl: 4 }, 500], [{}, 300]],
    shut: [[{ hand: [[-40, -22], [40, -22]], ey: -14, brow: 2 }, 260], [{ hand: [[-9, 8], [9, 8]], tall: .97 }, 420], [{}, 200]],
    open: [[{ hand: [[-9, 4], [9, 4]] }, 160], [{ hand: [[-42, -14], [42, -14]], ey: -13, brow: 2, curl: 4, long: 11 }, 620], [{}, 200]],
    lens: [[{ hand: [AT[0], [21, -4]], ex: -2, turn: -3, one: 4 }, 420], [{ hand: [AT[0], [21, -7]], ex: -1, ey: -12, one: 4.5, curl: 3 }, 480], [{}, 300]],
    aside: [[{ ex: -6, turn: -2, one: 4 }, 900], [{ ex: 6, turn: 2, long: 8.5, curl: 3 }, 800], [{}, 300]],
    hop: [[{ y: 7, tall: .84, wide: 1.1 }, 130], [{ y: -12, tall: 1.08, wide: .95 }, 190], [{}, 300]],
  };
  // Springs: every value runs after its wish and swings a little, so nothing ever jumps
  const spring = (v, k, c) => ({ v, to: v, s: 0, k, c }), run = (p, dt) => { p.s += ((p.to - p.v) * p.k - p.s * p.c) * dt; p.v += p.s * dt; return p.v; };
  const S = Object.fromEntries(['x', 'y', 'turn', 'wide', 'tall', 'ex', 'ey', 'open', 'tilt', 'tie', 'brow', 'one', 'sad', 'curl', 'long', 'cup', 'lid'].map(k => [k, spring(BASE[k], k === 'ex' || k === 'ey' ? 130 : 190, k === 'ex' || k === 'ey' ? 17 : 15)]));
  const P = FORM.bill.map(([x, y], i) => [spring(x, 150 + 45 * Math.sin(i * .9), 13), spring(y, 150 + 45 * Math.cos(i * .7), 13)]);  // a different stiffness around the edge makes it flow
  const H = AT.map(([x, y]) => [spring(x, 260, 21), spring(y, 260, 21), spring(0, 240, 20)]);
  const cloth = $$('.cloth'), hems = $$('.hem'), bands = $$('.band'), cord = $('.cord'), string = $('.string'), tassel = $('.tassel'), ring = $('.cord .knob'), drape = $('.drape');
  const D = spring(0, 34, 11), pull = spring(0, 210, 13), sway = spring(0, 60, 3.2); let held = null, onpull = () => {}, hung = null;
  function hang(t) {  // f: 0 open and tied at the sides, 1 closed
    const f = Math.max(0, Math.min(1.04, D.v)), at = (a, b) => a + (b - a) * f, wave = Math.max(-2.2, Math.min(2.2, D.s * .9)), air = i => calm.matches ? 0 : Math.sin(t * 1.15 + i * 2.1) * (i === 2 ? 1.5 : .5), rows = [[-8, at(.5, 1)], [at(58, 62), at(.2, 1)], [at(112, 115), at(.36, 1)]];
    for (const side of [0, 1]) {
      const X = (k, w) => side ? 117 - k * 67.500 * w : -17 + k * 67.500 * w, line = k => rows.map(([y, w], i) => [X(k, w) + (side ? 1 : -1) * wave * i * 1.6 + air(i) * (i ? 1 : 0), y + (i === 2 ? 2.2 * Math.sin(k * 15.7) : 0)]), q = ([a, b, c], go) => `${go}${a[0].toFixed(1)} ${a[1].toFixed(1)}C${a[0].toFixed(1)} ${(a[1] + 30).toFixed(1)} ${b[0].toFixed(1)} ${(b[1] - 26).toFixed(1)} ${b[0].toFixed(1)} ${b[1].toFixed(1)}S${c[0].toFixed(1)} ${(c[1] - 24).toFixed(1)} ${c[0].toFixed(1)} ${c[1].toFixed(1)}`, foot = [];
      for (let i = 0; i < 5; i++) { const l = line(i / 5), r = line((i + 1) / 5 + .012); cloth[side * 5 + i].setAttribute('d', q(l, 'M') + q([...r].reverse().map((p, j, a) => p), 'L').replace(/^L(\S+) (\S+)C(\S+) (\S+) (\S+) (\S+) (\S+) (\S+)S(\S+) (\S+) (\S+) (\S+)$/, (m, x1, y1, a, b, c, d, x2, y2, e, g, x3, y3) => `L${x1} ${y1}C${x1} ${(+y1 - 24).toFixed(1)} ${x2} ${(+y2 + 26).toFixed(1)} ${x2} ${y2}S${x3} ${(+y3 + 30).toFixed(1)} ${x3} ${y3}z`)); foot.push(l[2], r[2]); }
      hems[side].setAttribute('d', 'M' + foot.map(p => `${p[0].toFixed(1)} ${(p[1] - .8).toFixed(1)}`).join('L'));
      const b = line(0)[1], e = line(1)[1]; bands[side].setAttribute('d', `M${b[0].toFixed(1)} ${(b[1] - 2).toFixed(1)}Q${((b[0] + e[0]) / 2).toFixed(1)} ${b[1] + 4} ${e[0].toFixed(1)} ${(b[1] - 1).toFixed(1)}`); bands[side].style.opacity = Math.max(0, 1 - f * 3.5);
    }
    const y = 44 + pull.v; cord.setAttribute('transform', `translate(111 -7) rotate(${(sway.v + (calm.matches ? 0 : Math.sin(t * 1.3) * .8)).toFixed(2)})`); string.setAttribute('d', `M0 0V${y.toFixed(1)}`); tassel.setAttribute('transform', `translate(0 ${(y + 2).toFixed(1)})`); ring.setAttribute('cy', y.toFixed(1));
  }
  // Only on the first screen: the curtain slides shut over him, and behind it the next page comes. There he has no curtain.
  async function swap(change) {
    const nap = n => new Promise(r => setTimeout(r, n)); if (hung) await hung;
    hung = (async () => {
      if (small) return change(); pull.to = 14; await nap(180); pull.to = 0; sway.s += 24; D.to = 1; await nap(1150);  // it answers a press, so it also moves for people who asked for less motion
      const at = drape.getBoundingClientRect(), shade = drape.cloneNode(true); change();
      if (!small) { await nap(200); D.to = 0; return nap(1000); }
      shade.style.cssText = `position:fixed;left:${at.left}px;top:${at.top}px;width:${at.width}px;height:${at.height}px;overflow:visible;z-index:7;pointer-events:none`; shade.classList.add('shade'); shade.querySelector('#fold').id = 'fold2'; for (const c of shade.querySelectorAll('.cloth')) c.style.fill = 'url(#fold2)'; document.body.append(shade);
      await shade.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 420, easing: 'ease-in', fill: 'forwards' }).finished; shade.remove();
    })(); const mine = hung; await mine; if (hung === mine) hung = null;
  }
  const grip = e => { held = e.clientY; box.setPointerCapture(e.pointerId); e.preventDefault(); }, scale = () => 100 / (box.getBoundingClientRect().width || 100); let pulled = false;
  cord.addEventListener('pointerdown', grip);
  box.addEventListener('pointermove', e => { if (held !== null) { pull.v = pull.to = Math.max(0, Math.min(24, (e.clientY - held) * scale())); } });
  for (const k of ['pointerup', 'pointercancel']) box.addEventListener(k, () => { if (held === null) return; held = null; pulled = true; setTimeout(() => { pulled = false; }, 60); pull.to = 0; sway.s += 20; onpull(); });
  let small = false, mood = 'idle', facts = () => [], n = 0, timer = 0, next = 0, busy = false, seen = 0, done = 0, t0 = 0, orbit = 0, blink = 2, still = 0, roam = [0, 0], px = 0, py = 0;
  function want(w = {}) {
    const q = { ...BASE, ...MOOD[mood], ...(w.hand && !w.cup ? { cup: 0 } : {}), ...w };
    if (small) Object.assign(q, { form: q.form === 'bill' || q.form === 'low' ? 'chibi' : q.form, hand: null, tie: 0, cup: 0, ey: q.ey + 9, open: q.open + 2 });  // only the face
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
    eyes.forEach((e, i) => {  // heavy lids: a flat line cuts the eye, and the pupil hangs from it. Blinking is the same line coming down
      const side = i ? 1 : -1, ry = S.open.v / 2, cx = ex + side * (11 - Math.abs(ex) * .1), rx = 8.8 * (1 - side * ex * .01), put = (o, a) => { for (const k in a) o.setAttribute(k, a[k]); };
      const low = S.lid.v + (1.02 - S.lid.v) * shut, top = ey - ry + 2 * ry * low, half = rx * Math.sqrt(Math.max(.25, 1 - ((top - ey) / ry) ** 2)) + .9, turn = `rotate(${side * (S.tilt.v - 5)} ${cx} ${top})`;
      put(e, { cx, cy: ey, rx, ry }); put(cuts[i], { x: cx - 14, y: top, width: 28, height: 30, transform: turn });
      put(pupils[i], { cx: cx + Math.max(-4, Math.min(4, px * 3.8 + S.ex.v * .4)), cy: Math.max(ey - ry * .1, ey - ry + 2 * ry * S.lid.v + 1.2) + Math.max(-1, Math.min(2.4, py * 2.6)), rx: 4.7, ry: 4.7 });
      put(lids[i], { d: `M${cx - half} ${top}h${2 * half}`, transform: turn });
      if (i) put(lens, { transform: `translate(${cx} ${ey})` });
    });
    brows.forEach((b, i) => { const side = i ? 1 : -1, cx = ex + side * (i ? 11.5 : 12), y = ey - (i ? 13.4 + S.one.v : 11.8) - S.brow.v + shut * 1.6 - py * .8; b.setAttribute('d', `M${cx - 6} ${y}h12`); b.setAttribute('transform', `rotate(${side * S.sad.v} ${cx} ${y})`); });
    const w = S.long.v, c = S.curl.v + live * Math.sin(t * 2.3) * .35, half = k => `C${k * w * .25} -3 ${k * w * .55} -1.8 ${k * w * .74} ${-.1 - c * .2}Q${k * w * .9} ${-c * .5} ${k * w} ${-c}`, back = k => `Q${k * w * .85} ${2.6 - c * .5} ${k * w * .5} 2.3Q${k * w * .2} 2.7 0 .6`;
    tache.setAttribute('d', `M0 -1.4${half(1)}${back(1)}${back(-1).replace(/^Q(\S+) (\S+) (\S+) (\S+)Q(\S+) (\S+) 0 .6$/, `Q$5 $6 $3 $4Q$1 $2 ${-w} ${-c}`)}Q${-w * .9} ${-c * .5} ${-w * .74} ${-.1 - c * .2}C${-w * .55} -1.8 ${-w * .25} -3 0 -1.4z`);
    tache.setAttribute('transform', `translate(${ex * .9} ${ey + 17.5 - shut * .6})`);
    tie.setAttribute('transform', `translate(${S.ex.v * .3} 21) scale(${Math.max(0, S.tie.v)})`);
    H.forEach((h, i) => gloves[i].setAttribute('transform', `translate(${50 + S.x.v + h[0].v} ${60 + S.y.v + h[1].v}) rotate(${i ? -18 : 18}) scale(${Math.max(0, h[2].v)})`));
    hang(t);
    dots.forEach((d, i) => { const a = orbit + i * 2.094, r = 43; d.setAttribute('cx', 50 + Math.cos(a) * r); d.setAttribute('cy', 60 + Math.sin(a) * r * .98); });
    cup.setAttribute('transform', `translate(${50 + S.x.v + H[1][0].v - 8} ${60 + S.y.v + H[1][1].v - 1}) rotate(${Math.min(0, H[1][1].v - 20) * 1.6}) scale(${Math.max(0, S.cup.v) * 1.1})`);
  }
  function frame(ms) {
    requestAnimationFrame(frame); if (calm.matches && !hung || document.hidden) { t0 = ms; return; }
    const dt = Math.min(.05, (ms - t0) / 1000); t0 = ms; orbit += dt * 1.9; blink -= dt; if (blink < 0) blink = Math.random() < .2 ? .34 : 2.2 + Math.random() * 3;  // now and then twice
    if ((still -= dt) < 0) { still = .9 + Math.random() * 2.2; roam = Math.random() < .35 ? [0, 0] : [Math.random() * 1.8 - .9, Math.random() * 1.1 - .5]; }  // nobody moves the pointer: the eyes wander
    for (let i = 0; i < 3; i++) for (const p of [...Object.values(S), ...P.flat(), ...H.flat(), D, sway, ...(held === null ? [pull] : [])]) run(p, dt / 3);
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
  box.onclick = () => { if (pulled) return; act((small ? ['hop', 'nod', 'aside'] : ['bow', 'sip', 'lens'])[n % 3]); const f = facts(); if (f.length) tell(f[n % f.length]); n++; };
  setInterval(() => { if (!busy && mood !== 'look' && !document.hidden && !calm.matches) act((small ? ['aside', 'nod', 'aside', 'hop'] : ['sip', 'aside', 'sip', 'lens'])[done++ % 4]); }, 7000);  // left alone, it looks around
  set('idle'); draw(0); requestAnimationFrame(t => { t0 = t; frame(t); }); setTimeout(() => { if (!busy && mood === 'idle') act('bow'); }, 700);
  drape.classList.add('on');
  return { set, act, swap, pulled: f => { onpull = f; }, size: v => { if (small === v) return; small = v; drape.classList.toggle('on', !v); D.v = D.to = D.s = 0; box.dataset.small = v; if (!busy) want(); }, write: k => write(Math.min(3, k)), facts: f => { facts = f; n = 0; }, get mood() { return mood; } };
})();
