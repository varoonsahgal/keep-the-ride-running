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
    const cap = $('.wheelcap'); if (cap && n) cap.innerHTML = n < TOTAL ? `<b>${n} of ${TOTAL}</b> cabins lit.` : 'All twelve cabins lit. <a href="licence.html">Collect your licence</a>.';
    const ring = $('.score-ring'); if (ring) { $('b', ring).textContent = n; $('.ring-fg', ring).setAttribute('stroke-dasharray', `${(n / TOTAL) * 97.4} 100`); ring.title = `${n} of ${TOTAL} labs completed`; }
  };
  const lit = id => { const n = Object.keys(done).filter(k => /^lab\d\d$/.test(k)).length + 1, t = document.createElement('a'); t.className = 'lit'; t.href = 'index.html'; t.setAttribute('role', 'status'); t.innerHTML = `<b>${+id.slice(3)}</b><span>Cabin ${+id.slice(3)} is lit.<small>${n < TOTAL ? `${TOTAL - n} to go · see the wheel` : 'The whole wheel is lit'}</small></span>`; document.body.appendChild(t); setTimeout(() => t.classList.add('go'), 30); setTimeout(() => t.classList.remove('go'), 6000); setTimeout(() => t.remove(), 6600); };
  paintDone();
  if (/^lab\d\d$/.test(page)) {
    const target = $('.callout.takeaways') || $$('h2').find(h => /takeaways/i.test(h.textContent));
    if (target && 'IntersectionObserver' in window) {
      new IntersectionObserver((es, io) => { if (es.some(e => e.isIntersecting)) { if (!done[page]) lit(page); done[page] = Date.now(); store.set('done', done); paintDone(); io.disconnect(); } }, { threshold: 0 }).observe(target);
    }
  }

  /* experiments inside a lab */
  $$('[data-toy=coin]').forEach(el => {
    el.innerHTML = `<div class="toy-two"><div class="toy-side"><small>What Pip sees</small><code>09:00:03  pay $72.00 ... sent</code><code>09:00:08  no answer. Timeout.</code></div>
      <div class="toy-side toy-far"><small>TokenBooth's side</small><p class="toy-out">Behind the curtain</p></div></div>
      <div class="toy-row"><button type="button" data-g="1">The money moved</button><button type="button" data-g="0">It didn't</button><button type="button" class="toy-next" hidden>Next guest</button><span class="toy-score"></span></div><p class="toy-say" aria-live="polite">Make your call.</p>`;
    const far = $('.toy-far', el), out = $('.toy-out', el), nx = $('.toy-next', el), g = $$('[data-g]', el), say = $('.toy-say', el); let n = 0, ok = 0;
    g.forEach(b => b.addEventListener('click', () => {
      const moved = Math.random() < .5, hit = (b.dataset.g === '1') === moved; n++; ok += hit;
      far.classList.add('open'); far.classList.toggle('paid', moved);
      out.innerHTML = moved ? '<b>$72.00 paid.</b> The answer got lost on the way back.' : '<b>Nothing paid.</b> The request got lost on the way there.';
      $('.toy-score', el).textContent = `${ok} of ${n} right`;
      say.textContent = (hit ? 'Right. ' : 'Wrong. ') + (n < 5 ? 'Was there anything on the left that told you?' : 'The left side never changes, so nobody can beat a coin toss here. A retry without more information is a bet with somebody\'s money.');
      g.forEach(x => x.hidden = true); nx.hidden = false; nx.focus({ preventScroll: true });
    }));
    nx.addEventListener('click', () => { far.classList.remove('open', 'paid'); out.textContent = 'Behind the curtain'; g.forEach(x => x.hidden = false); nx.hidden = true; if (n < 5) say.textContent = 'New guest, same timeout. Make your call.'; g[0].focus({ preventScroll: true }); });
  });
  $$('[data-toy=clean]').forEach(el => {
    const steps = [5, 10, 20, 35, 50, 75, 100, 150, 200, 300, 500, 1000];
    el.innerHTML = `<label class="toy-lab"><span>Guests without one wrong payment: <b class="toy-n"></b></span><input type="range" min="0" max="${steps.length - 1}" value="0"></label><div class="toy-dots" aria-hidden="true">${'<i></i>'.repeat(100)}</div><p class="toy-say" aria-live="polite"></p>`;
    const r = $('input', el), d = $$('.toy-dots i', el);
    const draw = () => { const n = steps[+r.value], p = (1 - Math.pow(.05, 1 / n)) * 100, k = Math.round(p);
      $('.toy-n', el).textContent = n; d.forEach((x, i) => x.classList.toggle('bad', i < k));
      $('.toy-say', el).innerHTML = `Up to <b>${p < 1 ? p.toFixed(1) : k} in 100</b> guests could still be paid wrong, and a run this clean would not be surprising.${n === 50 ? ' This is where your gate stops saying hold. It is a choice, not a proof.' : ''}<small>95% upper bound, if guests are alike and independent. For a quick estimate, divide 300 by the number of guests.</small>`; };
    r.addEventListener('input', draw); draw();
  });

  /* licence */
  if (page === 'licence') {
    const f = { name: ['#lic-name', 'Your name'], cs: ['#lic-cs', 'XX·00'], score: ['#lic-score', '—'] }, L = k => $(`[data-lic=${k}]`);
    const saved = store.get('licence', { cs: store.get('callsign', '') });
    const paint = () => { for (const k in f) { let v = (saved[k] || '').trim(); if (k === 'cs') v = v.toUpperCase(); if (k === 'score' && v) v = Math.max(0, Math.min(100, +v || 0)) + ' of 100'; L(k).textContent = v || f[k][1]; } };
    for (const k in f) { const i = $(f[k][0]); i.value = saved[k] || ''; i.addEventListener('input', () => { saved[k] = i.value; store.set('licence', saved); paint(); }); }
    L('date').textContent = new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' });
    $('.lic-row').innerHTML = Array.from({ length: 12 }, (_, i) => `<i class="d${Math.floor(i / 4) + 1}${done['lab' + String(i + 1).padStart(2, '0')] ? ' on' : ''}">${i + 1}</i>`).join('');
    paint();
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
