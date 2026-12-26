/* Keep the Ride Running · shared behaviour
   theme · mobile nav · reading bar · copy buttons · lightbox · callsign personaliser ·
   quick checks + quizzes · checkpoints · lab completion (score ring, route notes) ·
   step tracker · lab timer · masthead fireworks · reveal on scroll. No build step. */
(function () {
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const KEY = 'gravity';
  const store = {
    get(k, d) { try { const v = localStorage.getItem(KEY + ':' + k); return v == null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem(KEY + ':' + k, JSON.stringify(v)); } catch {} },
  };
  const page = document.body.dataset.page || '';
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* theme */
  const root = document.documentElement;
  $('#theme')?.addEventListener('click', () => {
    const next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    if (next === 'dark') root.setAttribute('data-theme', 'dark'); else root.removeAttribute('data-theme');
    store.set('theme', next);
  });

  /* mobile nav */
  const menu = $('.menu-btn'), nav = $('.nav');
  menu?.addEventListener('click', () => { const open = nav.classList.toggle('open'); menu.setAttribute('aria-expanded', open); });

  /* reading bar */
  const bar = $('#readbar');
  const onScroll = () => { const h = document.documentElement; const max = h.scrollHeight - h.clientHeight; if (bar) bar.style.width = (max > 0 ? (h.scrollTop / max) * 100 : 0) + '%'; };
  addEventListener('scroll', onScroll, { passive: true }); onScroll();

  /* callsign personaliser: every XX00 in the page becomes the learner's callsign (lowercase after a lowercase-hyphen word, for skill names like card-call-XX00) */
  const PLACE = 'XX00';
  const csInput = $('#callsign');
  const walk = (node, fn) => { const tw = document.createTreeWalker(node, NodeFilter.SHOW_TEXT, { acceptNode: n => n.parentElement && !n.parentElement.closest('script,style,textarea,input') && n.nodeValue.includes(PLACE) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT }); const list = []; while (tw.nextNode()) list.push(tw.currentNode); list.forEach(fn); };
  walk(document.body, t => {
    const frag = document.createDocumentFragment();
    t.nodeValue.split(PLACE).forEach((part, i, arr) => { frag.appendChild(document.createTextNode(part)); if (i < arr.length - 1) { const s = document.createElement('span'); s.className = /[a-z0-9]-$/.test(part) ? 'cs lc' : 'cs'; s.textContent = PLACE; frag.appendChild(s); } });
    t.parentNode.replaceChild(frag, t);
  });
  const paintCS = v => { const val = (v || '').toUpperCase().replace(/[^A-Z0-9]/g, '') || PLACE; $$('.cs').forEach(s => { s.textContent = s.classList.contains('lc') && val !== PLACE ? val.toLowerCase() : val; }); csInput?.closest('.callsign')?.classList.toggle('set', val !== PLACE); };
  if (csInput) {
    const saved = store.get('callsign', '');
    csInput.value = saved; paintCS(saved);
    csInput.addEventListener('input', () => { const v = csInput.value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 6); csInput.value = v; store.set('callsign', v); paintCS(v); });
  }

  /* copy buttons */
  const flash = (b, txt = 'Copied') => { b.textContent = txt; b.classList.add('ok'); setTimeout(() => { b.textContent = 'Copy'; b.classList.remove('ok'); }, 1400); };
  const copy = async (text, b) => { try { await navigator.clipboard.writeText(text); flash(b); } catch { flash(b, 'Select + copy'); } };
  $$('.labwrap pre, .handwrap pre, .part pre').forEach(pre => {
    const b = document.createElement('button'); b.className = 'copy'; b.type = 'button'; b.textContent = 'Copy';
    b.addEventListener('click', () => copy((pre.querySelector('code') || pre).innerText, b)); pre.appendChild(b);
  });
  $$('.bubble.prompt').forEach(bb => { const b = $('.bcopy', bb); b?.addEventListener('click', () => copy($('.bt', bb).innerText, b)); });

  /* lightbox for screenshots */
  $$('figure.shot img').forEach(img => img.addEventListener('click', () => {
    const lb = document.createElement('div'); lb.className = 'lightbox'; lb.innerHTML = `<img src="${img.src}" alt="">`;
    lb.addEventListener('click', () => lb.remove()); document.body.appendChild(lb);
  }));
  addEventListener('keydown', e => { if (e.key === 'Escape') $$('.lightbox').forEach(l => l.remove()); });

  /* quick checks and quizzes: click an option, see right/wrong + the why */
  const answerBlock = (blk, onDone) => {
    const btns = $$('.opts button', blk);
    btns.forEach(b => b.addEventListener('click', () => {
      if (blk.dataset.answered) return;
      blk.dataset.answered = '1';
      const ok = b.dataset.ok === '1';
      b.classList.add(ok ? 'right' : 'wrong');
      b.nextElementSibling.hidden = false;
      if (!ok) { const r = btns.find(x => x.dataset.ok === '1'); if (r) { r.classList.add('right'); r.nextElementSibling.hidden = false; } }
      btns.forEach(x => x.disabled = true);
      onDone && onDone(ok);
    }));
  };
  $$('.qc').forEach(q => answerBlock(q));
  $$('.quiz').forEach(qz => {
    const qs = $$('.qq', qz), sc = $('.quiz-score', qz); let right = 0, n = 0;
    const paint = () => { sc.textContent = n ? `${right} of ${n} right${n === qs.length ? (right === qs.length ? ' · the ride is open' : ' · re-read the steps named in the feedback') : ''}` : 'Pick an answer for each'; };
    qs.forEach(q => answerBlock(q, ok => { n++; if (ok) right++; paint(); })); paint();
  });

  /* checkpoints: GFM task lists inside a Checkpoint callout, saved per page */
  $$('.callout.checkpoint').forEach((cp, ci) => {
    $$('input[type=checkbox]', cp).forEach((box, i) => {
      const k = `cp:${page}:${ci}:${i}`; box.disabled = false; box.checked = !!store.get(k, false);
      box.addEventListener('change', () => store.set(k, box.checked));
    });
  });

  /* lab completion: reaching Key takeaways marks the lab done */
  const done = store.get('done', {});
  const TOTAL = 12;
  const paintDone = () => {
    $$('[data-lab]').forEach(a => a.classList.toggle('is-done', !!done[a.dataset.lab]));
    const n = Object.keys(done).filter(k => /^lab\d\d$/.test(k)).length;
    const ring = $('.score-ring'); if (ring) { $('b', ring).textContent = n; $('.ring-fg', ring).setAttribute('stroke-dasharray', `${(n / TOTAL) * 97.4} 100`); ring.title = `${n} of ${TOTAL} labs completed`; }
  };
  paintDone();
  if (/^lab\d\d$/.test(page)) {
    const target = $('.callout.takeaways') || $$('h2').find(h => /takeaways/i.test(h.textContent));
    if (target && 'IntersectionObserver' in window) {
      new IntersectionObserver((es, io) => { if (es.some(e => e.isIntersecting)) { done[page] = Date.now(); store.set('done', done); paintDone(); io.disconnect(); } }, { threshold: 0 }).observe(target);
    }
  }

  /* step tracker pill: "Step 4/11 · title" */
  const stepsH = $$('h3.step');
  const pill = $('.stepper');
  if (stepsH.length > 2 && pill && 'IntersectionObserver' in window) {
    const seen = new Set();
    const io = new IntersectionObserver(es => {
      es.forEach(e => { if (e.isIntersecting) seen.add(e.target); });
      let cur = null; stepsH.forEach(h => { if (h.getBoundingClientRect().top < innerHeight * .4) cur = h; });
      if (!cur) { pill.hidden = true; return; }
      const i = stepsH.indexOf(cur);
      pill.hidden = false;
      $('.stepper-n', pill).textContent = `Step ${i + 1}/${stepsH.length}`;
      $('.stepper-t', pill).textContent = cur.childNodes[0].textContent.replace(/^\s*\d+(\.\d+)?\s*·\s*/, '');
    }, { rootMargin: '0px 0px -55% 0px' });
    stepsH.forEach(h => io.observe(h));
    addEventListener('scroll', () => { if (scrollY < 200) pill.hidden = true; }, { passive: true });
  }

  /* lab timer: click start/pause, double-click reset */
  const tm = $('.timer');
  if (tm) {
    const total = (+tm.dataset.min) * 60; let left = total, iv = null;
    const b = $('b', tm), s = $('small', tm);
    const show = () => { const m = Math.floor(Math.abs(left) / 60), sec = Math.abs(left) % 60; b.textContent = `${left < 0 ? '-' : ''}${m}:${String(sec).padStart(2, '0')}`; tm.classList.toggle('low', left <= total * .2 && left > 0); tm.classList.toggle('out', left <= 0); };
    tm.addEventListener('click', () => { if (iv) { clearInterval(iv); iv = null; tm.classList.remove('run'); s.textContent = 'paused'; } else { iv = setInterval(() => { left--; show(); }, 1000); tm.classList.add('run'); s.textContent = 'running · double-click resets'; } });
    tm.addEventListener('dblclick', () => { clearInterval(iv); iv = null; left = total; tm.classList.remove('run'); s.textContent = 'click to start'; show(); });
  }

  /* reveal on scroll (index cards) */
  const ups = $$('.lab, .player, .card, .daybadge');
  if (!reduce && 'IntersectionObserver' in window) {
    ups.forEach(el => el.classList.add('reveal-up'));
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { threshold: 0 });
    ups.forEach(el => io.observe(el));
  }

  /* masthead: park lights drifting up, and a small firework every few seconds */
  $$('canvas.mast-fx').forEach(cv => {
    if (reduce) return;
    const ctx = cv.getContext('2d'), dpr = devicePixelRatio || 1, cols = ['#FF7A59', '#FFC845', '#3DDCA0', '#6CC5FF', '#A98BFF'];
    const pick = () => cols[Math.floor(Math.random() * cols.length)];
    let w, h, lights = [], sparks = [], nextBurst = 60, visible = true;
    const size = () => { w = cv.width = cv.offsetWidth * dpr; h = cv.height = cv.offsetHeight * dpr; };
    const light = y => ({ x: Math.random() * w, y: y ?? h + 8, r: (1 + Math.random() * 2.2) * dpr, v: (.12 + Math.random() * .3) * dpr, c: pick(), p: Math.random() * 6 });
    size(); addEventListener('resize', size);
    for (let i = 0; i < 38; i++) lights.push(light(Math.random() * h));
    if ('IntersectionObserver' in window) new IntersectionObserver(es => { const was = visible; visible = es[0].isIntersecting; if (visible && !was) requestAnimationFrame(frame); }).observe(cv);
    function frame(t) {
      if (!visible) return;
      ctx.clearRect(0, 0, w, h);
      lights.forEach(l => { l.y -= l.v; if (l.y < -8) Object.assign(l, light()); ctx.globalAlpha = .35 + .3 * Math.sin(t / 700 + l.p); ctx.fillStyle = l.c; ctx.beginPath(); ctx.arc(l.x, l.y, l.r, 0, 7); ctx.fill(); });
      if (--nextBurst < 0) { nextBurst = 110 + Math.random() * 140; const x = w * (.45 + Math.random() * .5), y = h * (.12 + Math.random() * .35), c = pick(); for (let i = 0; i < 34; i++) { const a = i / 34 * Math.PI * 2, v = (1.1 + Math.random() * 1.3) * dpr; sparks.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, life: 1, c }); } }
      sparks = sparks.filter(s => (s.life -= .012) > 0);
      sparks.forEach(s => { s.x += s.vx; s.y += s.vy; s.vx *= .985; s.vy = s.vy * .985 + .014 * dpr; ctx.globalAlpha = s.life * .9; ctx.fillStyle = s.c; ctx.beginPath(); ctx.arc(s.x, s.y, 1.7 * dpr * s.life + .4, 0, 7); ctx.fill(); });
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  });
})();

/* pointer-over state for mouse users: adds .is-over to the element under the pointer and its ancestors (used by the stylesheet) */
(() => { let on = []; const clear = () => { on.forEach(n => n.classList.remove('is-over')); on = []; };
  addEventListener('pointerover', e => { if (e.pointerType !== 'mouse') return; const now = e.composedPath().filter(n => n.nodeType === 1);
    on.forEach(n => { if (!now.includes(n)) n.classList.remove('is-over'); }); now.forEach(n => n.classList.add('is-over')); on = now; }, { passive: true });
  document.documentElement.addEventListener('pointerleave', clear); addEventListener('blur', clear); })();
