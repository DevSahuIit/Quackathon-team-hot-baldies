// Bille, the butler of the bill: silver hair, a monocle, white gloves. His face hardly moves, his manners do the talking.
// He reads along while prices are looked up, and bows, claps or shows the way at the moments that count. What he says comes from the bill on the page. He decides nothing and asks nobody.
const Bot = (() => {
  const box = document.getElementById('bot');
  const arm = (side, x, held = '') => `<g class="up ${side}" style="transform-origin:${x}px 65px"><path class="sleeve" d="M${x} 65L${x < 50 ? 27 : 73} 80"/><g class="low" style="transform-origin:${x < 50 ? 27 : 73}px 80px"><path class="sleeve" d="M${x < 50 ? 27 : 73} 80L${x < 50 ? 29 : 71} 91"/><path class="cuff" d="M${x < 50 ? 26 : 74} 92L${x < 50 ? 32.5 : 67.5} 91"/>${held}<path class="glove" d="M${x < 50 ? 26.5 : 73.5} 93.500q${x < 50 ? '-1 7 3.500 8q5 0 3-8.500z' : '1 7 -3.500 8q-5 0 -3-8.500z'}"/></g></g>`;
  box.innerHTML = `<svg viewBox="0 0 100 112" aria-hidden="true">
    <defs><clipPath id="eyeL"><ellipse cx="41" cy="35.5" rx="5.6" ry="5.4"/></clipPath><clipPath id="eyeR"><ellipse cx="59" cy="35.5" rx="5.6" ry="5.4"/></clipPath></defs>
    <ellipse class="shade" cx="50" cy="108" rx="25" ry="3"/>
    <g class="body">
      <path class="legs" d="M41 90h18v17h-7.500v-8h-3v8H41z"/>
      <path class="coat" d="M37 58q13-5 26 0q8 2 9 11l3 36q-8 3-14 0l-4-9h-14l-4 9q-6 3-14 0l3-36q1-9 9-11z"/>
      <path class="vest" d="M42 59h16l2 30-10 7-10-7z"/>
      <path class="shirt" d="M43 57h14l-7 17z"/>
      <path class="lapel" d="M42 57l-5 4 1.500 12 9 11zM58 57l5 4-1.500 12-9 11z"/>
      <path class="tie" d="M50 62l-7-3.500v7zM50 62l7-3.500v7z"/><circle class="gold" cx="50" cy="62" r="2.1"/>
      <circle class="gold" cx="50" cy="80" r="1.1"/><circle class="gold" cx="50" cy="86" r="1.1"/>
      <path class="chain" d="M50 83q6 5 10 0"/>
      <g class="head"><path class="hair" d="M68 47q7 6 3 15q-6-3-7-10z"/><path class="bow" d="M66 48l6 3"/>
        <path class="hair" d="M27 36q-4-29 23-30q27 1 23 30l-3 13h-40z"/>
        <ellipse class="skin" cx="28.500" cy="38" rx="3" ry="4.5"/><ellipse class="skin" cx="71.500" cy="38" rx="3" ry="4.5"/>
        <path class="skin" d="M30 30q0-10 20-10t20 10v9q-1 12-12 16q-8 3-16 0q-11-4-12-16z"/>
        <path class="hair" d="M28 32q0-22 23-23q21 1 21 23q-3-8-9-11q-5 3-13 3q4-2 6-4q-14 1-20 4q-5 2-8 8z"/>
        <path class="strand" d="M34 21q6-8 17-8M45 21q9-1 14-5M66 20q-2-4-6-6"/>
        ${[['L', 41], ['R', 59]].map(([n, x]) => `<g clip-path="url(#eye${n})"><ellipse class="white" cx="${x}" cy="35.5" rx="5.6" ry="5.4"/><g class="pupils"><circle class="iris" cx="${x}" cy="36.5" r="3.5"/><circle class="dot" cx="${x}" cy="36.5" r="1.7"/><circle class="white" cx="${x + 1.2}" cy="35.2" r=".8"/></g><g class="lid"><path class="skin flat" d="M${x - 7} 21h14v11.400h-14z"/><path class="lash" d="M${x - 6} 32.400h12"/></g></g>`).join('')}
        <path class="brow left" d="M35.500 27.300q4.500-2.800 9.500-.9"/><path class="brow right" d="M55 26.400q5-1.900 9.500 .9"/>
        <circle class="glass" cx="59" cy="35.5" r="7.8"/><path class="glint" d="M54.500 33q1-3 3.500-3.800"/><path class="chain" d="M66 39.500q5 9 0 17"/>
        <path class="line" d="M49.500 40q1.500 1.500 2.500 0M36 43l2.500 1.200M64 43l-2.500 1.200"/>
        <path class="hair" d="M50 44.200q-4.500-1.800-8.500 2q4.500 1.200 8.500-.4q4 1.600 8.500 .4q-4-3.800-8.500-2z"/>
        <path class="mouth" d="M46.500 49.400q3.500 .7 7 0"/>
      </g>
      ${arm('right', 34)}
      ${arm('left', 66, `<g class="note" transform="rotate(-128 71 95)"><path class="paper" d="M62 72h18v24l-3-2.200-3 2.200-3-2.200-3 2.200-3-2.200-3 2.200z"/><g class="ink"><path d="M65 77h12"/><path d="M65 82h10"/><path d="M65 87h6"/></g></g>`)}
    </g></svg>`;
  const $ = q => box.querySelector(q), pupils = [...box.querySelectorAll('.pupils')], ink = [...box.querySelectorAll('.ink path')], calm = matchMedia('(prefers-reduced-motion: reduce)');
  const part = { body: $('.body'), head: $('.head'), ru: $('.up.right'), rl: $('.up.right .low'), lu: $('.up.left'), ll: $('.up.left .low') };
  const MOUTH = { idle: 'M46.500 49.400q3.500 .7 7 0', look: 'M47 49.400h6', happy: 'M46 48.800q4.500 2.400 8.500 -.6', worry: 'M46.500 49.800q3.500 -1.200 7 0' };
  // A pose is the turn of each joint in degrees: body, head, right and left arm (from his side), upper and lower. "dip" moves the head down, "eyes" says where he looks.
  const REST = { idle: { ll: 84, lu: 10 }, happy: { ll: 84, lu: 10 }, worry: { ll: 84, lu: 10, head: 3 }, look: { lu: 6, ll: 128, ru: -6, rl: -92, head: 2, eyes: [2.2, 2.4] } };
  const TURN = {
    nod: [[{ dip: 3 }, 260], [{}, 300]],
    bow: [[{ body: 7, head: 5, dip: 7, ru: -8, rl: -112, lu: -42, ll: -18, eyes: [0, 2.5] }, 1100], [{}, 300]],
    clap: [[{ ru: -14, rl: -78, lu: 14, ll: 78 }, 320], ...[0, 1, 2].flatMap(() => [[{ ru: -18, rl: -101, lu: 18, ll: 101, dip: .8 }, 170], [{ ru: -14, rl: -80, lu: 14, ll: 80 }, 190]]), [{ ru: -8, rl: -112, lu: 10, ll: 84, dip: 4 }, 700], [{}, 300]],
    show: [[{ lu: -44, ll: -52, body: -3, head: 4, eyes: [3, .5] }, 1300], [{ dip: 3 }, 320], [{}, 300]],
    lens: [[{ lu: -99, ll: -150, head: -2, eyes: [0, 0] }, 900], [{}, 300]],
    aside: [[{ head: -2, eyes: [-3, .4] }, 1100], [{ head: 1, eyes: [2.5, 0] }, 900], [{}, 300]],
  };
  let mood = 'idle', facts = () => [], n = 0, timer = 0, step = 0, busy = false, seen = 0;
  const look = (x, y) => pupils.forEach(p => { p.style.transform = `translate(${x}px,${y}px)`; });
  function pose(p) {
    const q = { body: 0, head: 0, ru: 0, rl: 0, lu: 0, ll: 0, dip: 0, ...REST[mood], ...p };
    for (const k in part) part[k].style.transform = (k === 'head' ? `translateY(${q.dip}px) ` : '') + `rotate(${q[k]}deg)`;
    if (q.eyes) look(...q.eyes); else if (busy) look(0, 0);
  }
  function act(name) {  // a new gesture takes over from the one before
    clearTimeout(step); if (calm.matches) return pose({});
    const turns = [...TURN[name]]; busy = true; box.dataset.act = name;
    (function next() { const t = turns.shift(); if (!t) { busy = false; delete box.dataset.act; return pose({}); } pose(t[0]); step = setTimeout(next, t[1]); })();
  }
  addEventListener('pointermove', e => {
    if (mood === 'look' || busy || calm.matches) return;
    const r = box.getBoundingClientRect(), x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height * .32, d = Math.hypot(x, y) || 1, k = Math.min(1, d / 120);
    look(x / d * k * 3, y / d * k * 2.4); part.head.style.transform = `translateY(0px) rotate(${x / d * k * 2.5}deg)`;
  }, { passive: true });
  function set(m) {
    if (m === 'look' || mood === 'look') { clearTimeout(step); busy = false; delete box.dataset.act; }
    mood = m; box.dataset.mood = m; $('.mouth').setAttribute('d', MOUTH[m]); write(m === 'look' ? 0 : 3); if (!busy) pose({});
  }
  function write(k) {
    k = Math.floor(k); ink.forEach((p, i) => p.classList.toggle('on', i < k));
    if (mood === 'look' && k > seen && !busy) act('nod');  // an answer came in
    seen = mood === 'look' ? k : 0;
  }
  function tell(text) {
    const p = document.getElementById('says'); p.textContent = text; p.classList.add('on');
    clearTimeout(timer); timer = setTimeout(() => p.classList.remove('on'), 6000);
  }
  box.onclick = () => { act(n % 2 ? 'lens' : 'bow'); const f = facts(); if (f.length) tell(f[n % f.length]); n++; };
  // Left alone, he looks around or puts his monocle right now and then
  let last = 0; setInterval(() => { if (!busy && mood !== 'look' && !document.hidden && !calm.matches) act(['aside', 'lens', 'aside'][last++ % 3]); }, 11000);
  set('idle'); setTimeout(() => { if (!busy && mood === 'idle') act('bow'); }, 700);
  return { set, act, write: k => write(Math.min(3, k)), facts: f => { facts = f; n = 0; }, get mood() { return mood; } };
})();
