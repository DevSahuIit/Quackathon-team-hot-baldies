// Bill, a small paper bill with eyes. It follows the pointer, writes a line on itself for each answer that arrives, and shows how the trip stands with the budget.
// Everything it says comes from the bill on the page. It decides nothing and asks nobody.
const Bot = (() => {
  const box = document.getElementById('bot'), svg = `<svg viewBox="0 0 100 112" aria-hidden="true">
    <ellipse class="shade" cx="50" cy="107" rx="24" ry="3.5"/>
    <g class="body">
      <path class="paper" d="M20 14a8 8 0 0 1 8-8h44a8 8 0 0 1 8 8v80l-7.5-6-7.5 6-7.5-6-7.5 6-7.5-6-7.5 6-7.5-6-7.5 6z"/>
      <g class="ink"><path d="M32 58h36"/><path d="M32 67h36"/><path d="M32 76h22"/></g>
      <g class="eyes"><g class="lids"><ellipse class="white" cx="39" cy="33" rx="8.5" ry="9.5"/><ellipse class="white" cx="61" cy="33" rx="8.5" ry="9.5"/><g class="pupils"><circle cx="39" cy="33" r="4.2"/><circle cx="61" cy="33" r="4.2"/></g></g></g>
      <path class="mouth" d="M43 47q7 5 14 0"/>
    </g></svg>`;
  box.innerHTML = svg;
  const pupils = box.querySelector('.pupils'), mouth = box.querySelector('.mouth'), ink = [...box.querySelectorAll('.ink path')], calm = matchMedia('(prefers-reduced-motion: reduce)');
  const MOUTH = { idle: 'M43 47q7 5 14 0', look: 'M46 48h8', happy: 'M41 45q9 10 18 0', worry: 'M43 50q7 -5 14 0' };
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
