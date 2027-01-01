// Bille, a small paper bill of good family: a crown, a monocle on a chain and a seal. It follows the pointer, writes a line on itself for each answer that arrives, and shows how the trip stands with the budget.
// Everything it says comes from the bill on the page. It decides nothing and asks nobody.
const Bot = (() => {
  const box = document.getElementById('bot'), svg = `<svg viewBox="0 0 100 112" aria-hidden="true">
    <ellipse class="shade" cx="50" cy="107" rx="24" ry="3.5"/>
    <g class="body">
      <path class="paper" d="M20 14a8 8 0 0 1 8-8h44a8 8 0 0 1 8 8v80l-7.5-6-7.5 6-7.5-6-7.5 6-7.5-6-7.5 6-7.5-6-7.5 6z"/>
      <path class="trim" d="M22.8 84V15a6 6 0 0 1 6-6h42.4a6 6 0 0 1 6 6V84"/>
      <g class="ink"><path d="M33 60h34"/><path d="M33 68.500h30"/><path d="M33 77h16"/></g>
      <g class="seal"><circle class="gold" cx="64" cy="79" r="7.5"/><path d="M61 75.500h6M61 78.200h6M62 75.500q4.5 0 3.2 2.600q-1 1.3-3.7 1.300l3.7 3.6"/></g>
      <g class="crown"><path class="gold" d="M34 7.500L31-8.500l9.5 7L50-13l9.5 11.500l9.5-7L66 7.500z"/><path class="band" d="M34.3 3.600h31.4"/><circle class="gold" cx="31" cy="-9.5" r="2.4"/><circle class="gold" cx="50" cy="-14" r="2.8"/><circle class="gold" cx="69" cy="-9.5" r="2.4"/><circle class="gem" cx="50" cy="-1.5" r="2.3"/></g>
      <g class="eyes"><g class="lids"><ellipse class="white" cx="39" cy="33" rx="8.5" ry="9.5"/><ellipse class="white" cx="61" cy="33" rx="9.5" ry="10.3"/><g class="pupils"><circle cx="39" cy="33" r="4.2"/><circle cx="61" cy="33" r="4.8"/></g></g></g>
      <path class="brow" d="M53 18.500q8-5 16 0"/>
      <g class="lens"><circle class="glass" cx="61" cy="33" r="12.5"/><path class="glint" d="M54.5 28.500q2-4.5 6-5.3"/><path class="chain" d="M69 43.5q6 8 2.5 17t-4.5 11"/></g>
      <path class="mouth" d="M39 48.5q6.5 5 13 0"/>
    </g></svg>`;
  box.innerHTML = svg;
  const pupils = box.querySelector('.pupils'), mouth = box.querySelector('.mouth'), ink = [...box.querySelectorAll('.ink path')], calm = matchMedia('(prefers-reduced-motion: reduce)');
  const MOUTH = { idle: 'M39 48.5q6.5 5 13 0', look: 'M42 50h8', happy: 'M36 47q8 10.5 16.5 1.5', worry: 'M39 52q6.5 -5 13 0' };
  let mood = 'idle', facts = () => [], n = 0, timer = 0;
  addEventListener('pointermove', e => {
    if (mood === 'look' || calm.matches) return;
    const r = box.getBoundingClientRect(), x = e.clientX - r.left - r.width / 2, y = e.clientY - r.top - r.height * .3, d = Math.hypot(x, y) || 1, k = Math.min(4, d / 30);
    pupils.style.transform = `translate(${x / d * k}px,${y / d * k}px)`;
  }, { passive: true });
  function set(m) {
    mood = m; box.dataset.mood = m; mouth.setAttribute('d', MOUTH[m]);
    if (m === 'look') { pupils.style.transform = ''; write(0); } else write(3);
  }
  function write(k) { ink.forEach((p, i) => p.classList.toggle('on', i < k)); }
  function tell(text) {
    const p = document.getElementById('says'); p.textContent = text; p.classList.add('on');
    clearTimeout(timer); timer = setTimeout(() => p.classList.remove('on'), 6000);
  }
  box.onclick = () => {
    box.classList.remove('hop'); void box.offsetWidth; box.classList.add('hop');
    const f = facts(); if (f.length) tell(f[n++ % f.length]);
  };
  set('idle');
  return { set, write: k => write(Math.min(3, k)), facts: f => { facts = f; n = 0; }, get mood() { return mood; } };
})();
