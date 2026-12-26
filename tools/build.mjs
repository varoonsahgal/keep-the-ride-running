// Keep the Ride Running · site builder.
// Builds docs/*.html from labs/*.md and pages/*.md with one shared shell, and injects the
// agenda + lab cards into docs/index.html from pages/index.html. No framework.
//   cd tools && npm run build
import { marked } from 'marked';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const DOCS = path.join(ROOT, 'docs');
const V = '20261226a'; // bump on every CSS/JS change
export const SITE = 'Keep the Ride Running';

// ── Course model: the single source of truth for days, labs and minutes ─────────
export const DAYS = [
  { n: 1, name: 'Soft Opening', line: 'A happy reply is not a refund.', badge: 'Soft Opening', hue: 'd1' },
  { n: 2, name: 'Peak Season', line: 'Trust the record, not the memory.', badge: 'Peak Season', hue: 'd2' },
  { n: 3, name: 'Fireworks Night', line: 'Everyone has incidents. Practise yours.', badge: 'Fireworks', hue: 'd3' },
];
export const LABS = [
  { id: 'lab01', md: 'lab01-the-smile-score.md',   day: 1, title: 'The Smile Score',       sub: 'Measure outcomes, not replies',            min: 45, file: 'outcomes.py',   leave: 'a success rate built from the payment ledger, not from cheerful words' },
  { id: 'lab02', md: 'lab02-follow-the-ticket.md', day: 1, title: 'Follow the Ticket',     sub: 'Traces that find the first wrong step',     min: 60, file: 'tracing.py',    leave: 'a trace for every request, and three diagnoses you can prove' },
  { id: 'lab03', md: 'lab03-the-double-refund.md', day: 1, title: 'The Double Refund',     sub: 'Idempotency keys and honest uncertainty',   min: 75, file: 'payments.py',   leave: 'a refund that is paid once, even when the answer gets lost' },
  { id: 'lab04', md: 'lab04-when-the-ride-stops.md', day: 1, title: 'When the Ride Stops', sub: 'Timeouts, backoff and a circuit breaker',   min: 65, file: 'resilience.py', leave: 'an outage night with 16 calls to the payment company in place of 145' },
  { id: 'lab05', md: 'lab05-power-cut.md',         day: 2, title: 'Power Cut',             sub: 'Durable state and safe restarts',           min: 70, file: 'operations.py', leave: 'a service you can kill halfway through a refund and restart safely' },
  { id: 'lab06', md: 'lab06-approved-yesterday.md', day: 2, title: 'Approved Yesterday, Changed Today', sub: 'Approvals that cover one exact action', min: 60, file: 'approvals.py', leave: 'approvals that stop counting when the refund changes or the day ends' },
  { id: 'lab07', md: 'lab07-the-note-that-gives-orders.md', day: 2, title: 'The Note That Gives Orders', sub: 'Prompt injection, least privilege, a stop switch', min: 70, file: 'guard.py', leave: 'a guard the model cannot talk its way past' },
  { id: 'lab08', md: 'lab08-the-runaway-queue.md', day: 2, title: 'The Runaway Queue',     sub: 'Budgets, deadlines and load shedding',      min: 60, file: 'limits.py',     leave: 'a rush hour where the slowest guests wait 27 seconds, down from 225' },
  { id: 'lab09', md: 'lab09-sandbags-first.md',    day: 3, title: 'Sandbags First',        sub: 'Release checks, canary and rollback',       min: 70, file: 'gate.py',       leave: 'a release gate that says no to a faster, happier, wrong agent' },
  { id: 'lab10', md: 'lab10-count-the-till.md',    day: 3, title: 'Count the Till',        sub: 'Reconcile, repair, hand over',              min: 50, file: 'reconcile.py',  leave: 'a repair script you can run twice without paying anyone twice' },
  { id: 'lab11', md: 'lab11-radio-check.md',       day: 3, title: 'Radio Check',           sub: 'Alerts people can act on',                  min: 45, file: 'alerts.py',     leave: 'two alerts that catch real trouble and sleep through a busy night' },
  { id: 'lab12', md: 'lab12-fireworks-night.md',   day: 3, title: 'Fireworks Night',       sub: 'Capstone: run a live incident, unguided',   min: 90, file: 'everything',    leave: 'an incident contained, diagnosed, repaired and scored' },
];
// Agenda: class minutes per day must total 360 (09:00 to 16:00 minus 30 lunch and 2 × 15 breaks).
export const AGENDA = {
  1: [['09:00', 'Gates open: welcome, laptop check, pre-class quiz', 30], ['09:30', 'Talk: what "worked" means for an agent', 20], ['09:50', 'lab01'], ['10:35', 'Break', -15], ['10:50', 'Talk: traces, spans and the first wrong step', 15], ['11:05', 'lab02'], ['12:05', 'Lunch', -30], ['12:35', 'Talk: the answer that never came back', 20], ['12:55', 'lab03'], ['14:10', 'Break', -15], ['14:25', 'Talk: when to try again, when to stop', 15], ['14:40', 'lab04'], ['15:45', 'Debrief: one thing to check at work tomorrow', 15]],
  2: [['09:00', 'Warm-up: five questions from Day 1', 20], ['09:20', 'Talk: what survives a restart', 15], ['09:35', 'lab05'], ['10:45', 'Break', -15], ['11:00', 'Talk: what a yes covers', 15], ['11:15', 'lab06'], ['12:15', 'Lunch', -30], ['12:45', 'Talk: text is data, code decides', 20], ['13:05', 'lab07'], ['14:15', 'Break', -15], ['14:30', 'Talk: queues, budgets and the slow end', 15], ['14:45', 'lab08'], ['15:45', 'Debrief: which limit would you set first?', 15]],
  3: [['09:00', 'Warm-up: five questions from Day 2', 15], ['09:15', 'Talk: a release is more than code', 15], ['09:30', 'lab09'], ['10:40', 'Break', -15], ['10:55', 'Talk: rollback is not repair', 15], ['11:10', 'lab10'], ['12:00', 'Lunch', -30], ['12:30', 'lab11'], ['13:15', 'Talk: running an incident in five moves', 10], ['13:25', 'lab12'], ['14:55', 'Break', -15], ['15:10', 'Incident review: what the logs say happened', 20], ['15:30', 'Post-class quiz', 15], ['15:45', 'Lights out: your Monday list', 15]],
};
const EXTRA = [
  { id: 'setup', md: 'setup.md', title: 'Before class', kicker: 'Staff entrance' },
  { id: 'resources', md: 'resources.md', title: 'Resources', kicker: 'Lost and found' },
  { id: 'handout', md: 'handout.md', title: 'Cheat sheet', kicker: 'Print me', kind: 'handout' },
  { id: 'licence', md: 'licence.md', title: 'Your licence', kicker: 'Lights out' },
  { id: 'assessment', md: 'assessment.md', title: 'Pre and post check', kicker: 'Ten questions' },
];

const labById = Object.fromEntries(LABS.map(l => [l.id, l]));
const num = id => parseInt(id.slice(3), 10);
const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// ── Shared chrome ─────────────────────────────────────────────────────────────
const LOGO = `<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#10192B"/><g fill="none" stroke-width="2" stroke-linecap="round"><circle cx="16" cy="14" r="8" stroke="#FFC845"/><path d="M16 6v16M8 14h16M10.4 8.4l11.2 11.2M21.6 8.4L10.4 19.6" stroke="#FFC845" stroke-width="1" opacity=".7"/><path d="M16 14l-5 13M16 14l5 13M9 27h14" stroke="#FF7A59"/></g><g><circle cx="16" cy="6" r="2" fill="#FF7A59"/><circle cx="24" cy="14" r="2" fill="#3DDCA0"/><circle cx="8" cy="14" r="2" fill="#6CC5FF"/><circle cx="16" cy="22" r="2" fill="#A98BFF"/></g></svg>`;
const FAVICON = `data:image/svg+xml,${encodeURIComponent(LOGO.replace(' aria-hidden="true"', ' xmlns="http://www.w3.org/2000/svg"'))}`;

function topnav(current) {
  const day = d => `<a href="index.html#day${d.n}" class="daylink ${d.hue}"${current && labById[current]?.day === d.n ? ' aria-current="page"' : ''}><span class="dot"></span>Day ${d.n}<span class="lbl-long"> · ${d.name}</span></a>`;
  return `<a href="index.html"${current === 'index' ? ' aria-current="page"' : ''}>Start</a>
      ${DAYS.map(day).join('\n      ')}
      <a href="resources.html"${current === 'resources' ? ' aria-current="page"' : ''}>Resources</a>
      <a href="slides/index.html">Slides</a>
      <a href="handout.html"${current === 'handout' ? ' aria-current="page"' : ''}>Cheat sheet</a>`;
}

function routeStrip(current) {
  return `<nav class="route" aria-label="All labs"><div class="route-in">${DAYS.map(d => `
    <div class="route-day ${d.hue}"><span class="route-k">Day ${d.n} · ${d.name}</span><div class="route-dots">${LABS.filter(l => l.day === d.n).map(l =>
      `<a href="${l.id}.html" data-lab="${l.id}" title="Lab ${num(l.id)} · ${esc(l.title)}"${l.id === current ? ' aria-current="page"' : ''}><b>${num(l.id)}</b><span>${esc(l.title)}</span></a>`).join('')}</div></div>`).join('')}
  </div></nav>`;
}

const URL_BASE = 'https://varoonsahgal.github.io/keep-the-ride-running/';
const ogText = l => (l || '').replace(/<[^>]+>/g, '') || 'Three days, twelve labs, one very polite agent. Learn to run AI agents after the demo.';

export function shell({ id, title, docTitle, hueClass, body, kicker, lede, meta, prev, next, mast = true, kind = '', labMinutes = 0, prefix = '', noindex = false }) {
  return `<!doctype html>
<html lang="en" class="${hueClass || ''}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
${noindex ? '<meta name="robots" content="noindex, nofollow">\n' : ''}<title>${esc(docTitle || title)} · ${SITE}</title>
<meta name="description" content="${SITE}: a three-day, hands-on course in running AI agents in production: measure, trace, recover, limit, release and handle a live incident.">
${noindex ? '' : `<meta property="og:type" content="website"><meta property="og:title" content="${esc(docTitle || title)}${id === 'index' ? '' : ' · ' + SITE}"><meta property="og:description" content="${esc(ogText(lede))}"><meta property="og:image" content="${URL_BASE}images/card.png"><meta property="og:url" content="${URL_BASE}${id === 'index' ? '' : id + '.html'}"><meta name="twitter:card" content="summary_large_image">\n`}<script>try{var t=localStorage.getItem('gravity:theme');t=t?JSON.parse(t):null;if(t==='dark'||(!t&&matchMedia('(prefers-color-scheme: dark)').matches))document.documentElement.setAttribute('data-theme','dark')}catch(e){}</script>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="${prefix}assets/site.css?v=${V}">
<link rel="icon" href="${FAVICON}">
</head>
<body data-page="${id}"${kind ? ` data-kind="${kind}"` : ''}${labMinutes ? ` data-lab-minutes="${labMinutes}"` : ''}>
<a class="skip" href="#main">Skip to content</a>
<div id="readbar" aria-hidden="true"></div>
<header class="topbar"><div class="topbar-in">
  <a class="brand" href="${prefix}index.html">${LOGO}<span class="brand-t">Keep the Ride Running<small>AI agents in production</small></span></a>
  <nav class="nav" aria-label="Site">
      ${topnav(id)}
  </nav>
  <div class="tools">
    ${id === 'lab12' ? `<label class="callsign" title="Your callsign: initials plus two digits, for example RD07. It picks your faults for Fireworks Night.">
      <span>Callsign</span><input id="callsign" maxlength="6" placeholder="XX00" autocomplete="off" spellcheck="false" aria-label="Your callsign">
    </label>` : ''}
    <span class="score-ring" title="Labs completed" aria-label="Labs completed"><svg viewBox="0 0 36 36"><circle cx="18" cy="18" r="15.5" class="ring-bg"/><circle cx="18" cy="18" r="15.5" class="ring-fg" stroke-dasharray="0 100"/></svg><b>0</b></span>
    <button class="iconbtn" id="theme" type="button" aria-label="Switch light or dark theme"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M12 3a9 9 0 1 0 9 9 7 7 0 0 1-9-9z"/></svg></button>
    <button class="iconbtn menu-btn" type="button" aria-label="Menu" aria-expanded="false"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg></button>
  </div>
</div></header>
${mast ? `<section class="mast"><canvas class="mast-fx" aria-hidden="true"></canvas><div class="mast-in">
  <div>
    <p class="eyebrow">${kicker}</p>
    <h1>${title}</h1>
    ${lede ? `<p class="lede">${lede}</p>` : ''}
    <div class="mast-meta">${meta || ''}</div>
  </div>
  ${labMinutes ? `<button class="timer" type="button" data-min="${labMinutes}" title="Lab timer: click to start or pause, double-click to reset"><span class="timer-k">Lab timer</span><b>${labMinutes}:00</b><small>click to start</small></button>` : ''}
</div></section>` : ''}
${labMinutes ? routeStrip(id) : ''}
<main id="main" class="${kind === 'handout' ? 'handwrap' : kind === 'index' ? 'indexwrap' : 'labwrap'}">
${body}
${prev || next ? `<div class="pager">
  ${prev ? `<a href="${prev.href}"><small>Previous</small>← ${prev.label}</a>` : '<span></span>'}
  ${next ? `<a href="${next.href}" class="next"><small>Next</small>${next.label} →</a>` : '<span></span>'}
</div>` : ''}
</main>
<footer><span><b>Keep the Ride Running</b> · Gravity Grove, TokenBooth, their people and their guests are fictional, created for training.</span><span>Pip is a scripted stand-in for a language model, so every run gives the same result.</span></footer>
<div class="stepper" hidden><span class="stepper-n"></span><span class="stepper-t"></span></div>
<script src="${prefix}assets/site.js?v=${V}"></script>
</body>
</html>`;
}

// ── Markdown components ───────────────────────────────────────────────────────
const blocks = [];
function stash(html) { blocks.push(html); return `\n\n@@BLOCK${blocks.length - 1}@@\n\n`; }
const inline = s => marked.parseInline(s.trim());

function parseOptions(lines) {
  return lines.filter(l => /^[+-] /.test(l)).map(l => {
    const ok = l[0] === '+';
    const [text, why = ''] = l.slice(2).split(/\s::\s/);
    return { ok, text: inline(text), why: inline(why) };
  });
}
function choiceBlock(q, opts, cls, n) {
  return `<div class="${cls}"${n ? ` data-n="${n}"` : ''}><p class="q"${n ? ` data-n="${n}"` : ''}>${inline(q)}</p><ol class="opts">${opts.map(o =>
    `<li><button type="button" data-ok="${o.ok ? 1 : 0}">${o.text}</button><div class="fb" hidden>${o.why}</div></li>`).join('')}</ol></div>`;
}
function fenced(md) {
  return md.replace(/^```(quickcheck|quiz|prompt|reply)[^\n]*\n([\s\S]*?)^```\s*$/gm, (m, kind, body) => {
    if (kind === 'prompt') return stash(`<div class="bubble prompt"><span class="bk">A guest writes</span><div class="bt">${esc(body.trim()).replace(/\n/g, '<br>')}</div><button class="bcopy" type="button">Copy</button></div>`);
    if (kind === 'reply') return stash(`<div class="bubble reply"><span class="bk">Pip answers</span><div class="bt">${inline(body.trim().replace(/\n/g, '  \n'))}</div></div>`);
    const groups = body.trim().split(/\n\s*\n/).map(g => g.split('\n').map(l => l.trimEnd()).filter(Boolean));
    if (kind === 'quickcheck') {
      const g = groups[0];
      return stash(`<section class="qc-wrap"><span class="qc-k">Quick check</span>${choiceBlock(g[0], parseOptions(g.slice(1)), 'qc')}</section>`);
    }
    return stash(`<section class="quiz"><div class="quiz-h"><span class="qc-k">Quiz · ${groups.length} questions</span><span class="quiz-score" aria-live="polite"></span></div>${groups.map((g, i) => choiceBlock(g[0].replace(/^\d+[.)]\s*/, ''), parseOptions(g.slice(1)), 'qq', i + 1)).join('')}</section>`);
  });
}

const ALERTS = {
  NOTE: ['note', '📝', 'Note'], TIP: ['tip', '💡', 'Tip'], IMPORTANT: ['important', '❗', 'Important'], WARNING: ['warning', '⚠️', 'Heads up'], CAUTION: ['caution', '🛑', 'Careful'],
  CONCEPT: ['concept', '🎡', 'New idea'], PREDICT: ['predict', '🎟️', 'Predict first'], PROVED: ['proved', '✅', 'What you just proved'],
  BLOCKED: ['blocked', '🚧', 'Stuck?'], STORY: ['story', '📻', ''], OVERVIEW: ['overview', '🧭', 'Overview'],
  TAKEAWAYS: ['takeaways', '🎯', 'Key takeaways'], ATWORK: ['atwork', '🛠️', 'At your work'], CHECKPOINT: ['checkpoint', '🏁', 'Checkpoint'], WHY: ['why', '', 'Why'],
};
function alerts(html) {
  return html.replace(/<blockquote>\s*<p>\[!([A-Z]+)\]([^\n<]*)(?:\n|<br>)?([\s\S]*?)<\/blockquote>/g, (m, k, title, inner) => {
    const a = ALERTS[k]; if (!a) return m;
    const [cls, ico, lbl] = a;
    title = title.trim();
    inner = '<p>' + inner;
    inner = inner.replace(/^<p>\s*<\/p>/, '');
    if (cls === 'story') return `<aside class="story"><span class="story-k">${ico} On the radio: ${title}</span>${inner}</aside>`;
    if (cls === 'overview') inner = inner.replace(/<p>(?:<strong>)?New ideas(?::<\/strong>|<\/strong>:|:)\s*([^<]+)<\/p>/, (mm, list) => `<p class="ov-learn"><b>New ideas, each taught in the step that uses it:</b>${list.split(/\s*[,·]\s*/).filter(Boolean).map(x => `<span>${x.trim()}</span>`).join('')}</p>`);
    const label = cls === 'concept' && title ? `${lbl} · ${title}` : (title || lbl);
    return `<div class="callout ${cls}">${ico ? `<div class="ico">${ico}</div>` : ''}<div><span class="box-lbl">${label}</span>${inner}</div></div>`;
  });
}
function reveals(html) {
  return html.replace(/<details>\s*<summary>([\s\S]*?)<\/summary>([\s\S]*?)<\/details>/g, (m, sum, body) => {
    const t = sum.replace(/<[^>]+>/g, '');
    const cls = /hint/i.test(t) ? 'hint' : /solution|answer/i.test(t) ? 'solution' : 'plain';
    return `<details class="reveal ${cls}"><summary>${sum}</summary><div class="body">${body}</div></details>`;
  });
}
function steps(html) {
  // ### 1.2 · Title {5 min} | {stretch} | {demo 10 min}
  return html.replace(/<h3>([\s\S]*?)\s*\{(stretch|demo\s+\d+\s*min|\d+\s*min)\}\s*<\/h3>/g, (m, t, chip) => {
    const n = (chip.match(/\d+/) || [0])[0];
    const id = 'step-' + (t.match(/^(\d+(?:\.\d+)?)/) || ['', ''])[1].replace('.', '-');
    const c = /stretch/.test(chip) ? '<span class="mins stretch">Stretch</span>'
      : /demo/.test(chip) ? `<span class="mins demo" data-step-minutes="${n}">Demo · ${n} min</span>`
      : `<span class="mins" data-step-minutes="${n}">${n} min</span>`;
    return `<h3 class="step"${id !== 'step-' ? ` id="${id}"` : ''}>${t}${c}</h3>`;
  }).replace(/<h3>(Challenge [AB][^<]*)<\/h3>/g, '<h3 class="challenge-h">$1</h3>');
}
function paras(html) {
  return html
    .replace(/<p><strong>You should see(:?)<\/strong>/g, '<p class="see"><strong>You should see$1</strong>')
    .replace(/<p><strong>Expected(:?)<\/strong>/g, '<p class="expected"><strong>Expected$1</strong>')
    .replace(/<p><strong>Why(:?)<\/strong>/g, '<p class="why"><strong>Why$1</strong>');
}
function images(html) {
  return html
    .replace(/<p>\s*<img src="(images\/diagrams\/[^"]+)" alt="([^"]*)"(?: title="([^"]*)")?\s*\/?>\s*<\/p>/g, (m, src, alt, cap) =>
      `<figure class="diagram"><img src="${src}" alt="${alt}" loading="lazy">${cap ? `<figcaption>${cap}</figcaption>` : ''}</figure>`)
    .replace(/<p>\s*<img src="(images\/shots\/[^"]+)" alt="([^"]*)"(?: title="([^"]*)")?\s*\/?>\s*<\/p>/g, (m, src, alt, cap) =>
      `<figure class="shot"><div class="bezel"><span></span><span></span><span></span><em>localhost:8790 · Control Room</em></div><img src="${src}" alt="${alt}" loading="lazy">${cap ? `<figcaption>${cap}</figcaption>` : ''}</figure>`);
}
const slug = s => s.toLowerCase().replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, '').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
function toc(html) {
  const items = [];
  html = html.replace(/<h2>([\s\S]*?)<\/h2>/g, (m, t) => { const id = slug(t); items.push({ id, t: t.replace(/<[^>]+>/g, '') }); return `<h2 id="${id}">${t}</h2>`; });
  return { html, list: items.length > 2 ? `<details class="toc" open><summary>On this page</summary><ol>${items.map(i => `<li><a href="#${i.id}">${i.t}</a></li>`).join('')}</ol></details>` : '' };
}
function render(md) {
  blocks.length = 0;
  let html = marked.parse(fenced(md), { gfm: true, breaks: false });
  html = html.replace(/<p>@@BLOCK(\d+)@@<\/p>/g, (m, i) => blocks[+i]);
  html = alerts(html); html = reveals(html); html = steps(html); html = paras(html); html = images(html);
  return html;
}

// Pull "# title", "> *tagline*" and the at-a-glance table out of a page.
function header(md) {
  const titleM = md.match(/^# (.+)$/m);
  const title = titleM ? titleM[1].replace(/^Lab \d+ · /, '') : '';
  md = md.replace(/^# .+$\n/m, '');
  const tagM = md.match(/^> \*(.+)\*\s*$/m);
  const lede = tagM ? marked.parseInline(tagM[1]) : '';
  if (tagM) md = md.replace(tagM[0] + '\n', '');
  let rows = [];
  const tbl = md.match(/^\| \| \|\n\|---\|---\|\n((?:\|.*\|\n)+)/m);
  if (tbl) { rows = tbl[1].trim().split('\n').map(r => r.split('|').slice(1, -1).map(c => c.trim().replace(/\*\*/g, ''))); md = md.replace(tbl[0], ''); }
  return { md, title, lede, rows };
}
function chips(rows) {
  return rows.map(([k, v]) => {
    const dry = /dry run/i.test(k);
    return `<span class="chip${dry ? ' dry' : ''}${/leave/i.test(k) ? ' leave' : ''}"><b>${k}</b> <span class="cv">${marked.parseInline(v)}</span></span>`;
  }).join('');
}

// ── Build lab pages ───────────────────────────────────────────────────────────
function buildLab(lab, i) {
  const src = path.join(ROOT, 'labs', lab.md);
  if (!fs.existsSync(src)) { console.log('skip (missing)', lab.md); return null; }
  const h = header(fs.readFileSync(src, 'utf8'));
  let html = render(h.md);
  const t = toc(html);
  const d = DAYS[lab.day - 1];
  const prev = i > 0 ? LABS[i - 1] : null, next = i < LABS.length - 1 ? LABS[i + 1] : null;
  const out = shell({
    id: lab.id, title: h.title || lab.title, docTitle: `Lab ${num(lab.id)} · ${lab.title}`, hueClass: d.hue, body: t.list + t.html,
    kicker: `Day ${d.n} · ${d.name} &nbsp;·&nbsp; Lab ${num(lab.id)} of ${LABS.length}`, lede: h.lede, meta: chips(h.rows), labMinutes: lab.min,
    prev: prev ? { href: prev.id + '.html', label: `Lab ${num(prev.id)} · ${prev.title}` } : { href: 'index.html', label: 'Course home' },
    next: next ? { href: next.id + '.html', label: `Lab ${num(next.id)} · ${next.title}` } : { href: 'resources.html', label: 'Resources' },
  });
  fs.writeFileSync(path.join(DOCS, lab.id + '.html'), out);
  return out;
}
function buildExtra(p) {
  const src = path.join(ROOT, 'pages', p.md);
  if (!fs.existsSync(src)) { console.log('skip (missing)', p.md); return null; }
  const h = header(fs.readFileSync(src, 'utf8'));
  let html = render(h.md);
  const t = p.kind === 'handout' ? { html, list: '' } : toc(html);
  const out = shell({ id: p.id, title: h.title || p.title, hueClass: 'd0', body: t.list + t.html, kicker: p.kicker, lede: h.lede, meta: chips(h.rows), kind: p.kind || 'page', mast: p.kind !== 'handout' });
  fs.writeFileSync(path.join(DOCS, p.id + '.html'), out);
  return out;
}

// ── Index: inject agenda + lab cards into pages/index.html ────────────────────
function agendaTable(n) {
  let total = 0;
  const rows = AGENDA[n].map(([t, what, m]) => {
    if (labById[what]) { const l = labById[what]; total += l.min; return `<tr class="ag-lab"><td>${t}</td><td><a href="${l.id}.html"><b>Lab ${num(l.id)} · ${l.title}</b></a> <span>${l.sub}</span></td><td>${l.min}</td></tr>`; }
    if (m < 0) return `<tr class="ag-break"><td>${t}</td><td>${what}</td><td>${-m}</td></tr>`;
    total += m; return `<tr><td>${t}</td><td>${what}</td><td>${m}</td></tr>`;
  }).join('');
  if (total !== 360) throw new Error(`Day ${n} class minutes = ${total}, expected 360`);
  return `<table class="agenda"><thead><tr><th>Time</th><th>Block</th><th>Min</th></tr></thead><tbody>${rows}</tbody><tfoot><tr><td></td><td>Class time, plus a 30-minute lunch and two 15-minute breaks</td><td>${total}</td></tr></tfoot></table>`;
}
function labCards(n) {
  return `<div class="labs">${LABS.filter(l => l.day === n).map(l => `<a class="lab ${DAYS[n - 1].hue}" href="${l.id}.html" data-lab="${l.id}">
    <span class="num">LAB ${String(num(l.id)).padStart(2, '0')}</span><span class="note" aria-hidden="true">★</span>
    <h3>${l.title}</h3><p class="sub">${l.sub}</p><p class="leave"><b>You'll leave with</b> ${l.leave}</p>
    <div class="meta"><span>⏱ ${l.min} min</span><span>${l.file}</span></div><span class="go">Open →</span></a>`).join('')}</div>`;
}
function buildIndex() {
  const src = path.join(ROOT, 'pages', 'index.html');
  let body = fs.readFileSync(src, 'utf8');
  for (const d of DAYS) {
    body = body.replace(`<!-- AGENDA:${d.n} -->`, agendaTable(d.n)).replace(`<!-- LABS:${d.n} -->`, labCards(d.n));
  }
  const out = shell({ id: 'index', title: SITE, body, mast: false, hueClass: 'd0', kind: 'index' });
  fs.writeFileSync(path.join(DOCS, 'index.html'), out);
}

// ── Instructor pages: instructor-src/*.md -> docs/instructor-<slug>-<name>.html (git-ignored, noindex, unlinked)
function buildInstructor() {
  const dir = path.join(ROOT, 'instructor-src');
  const slugFile = path.join(dir, 'SLUG');
  if (!fs.existsSync(slugFile)) return;
  const slugv = fs.readFileSync(slugFile, 'utf8').trim();
  for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.md') && !f.startsWith('_'))) {
    const raw = fs.readFileSync(path.join(dir, f), 'utf8').replace(/<!-- SOLUTION:(\S+) -->/g, (m, p) => '```python\n' + fs.readFileSync(path.join(ROOT, 'solutions', p), 'utf8').trim() + '\n```');
    const h = header(raw);
    let html = render(h.md); const t = toc(html);
    const name = f.replace(/\.md$/, '');
    const out = shell({ id: 'instructor', title: h.title || name, hueClass: 'd0', body: t.list + t.html, kicker: 'Instructor only · unlisted', lede: h.lede, meta: chips(h.rows), kind: 'page', noindex: true });
    fs.writeFileSync(path.join(DOCS, `instructor-${slugv}-${name}.html`), out);
    console.log('built instructor page', name);
  }
}

// ── Main ─────────────────────────────────────────────────────────────────────
if (process.argv[1] === fileURLToPath(import.meta.url)) {
  LABS.forEach((l, i) => { const o = buildLab(l, i); if (o) console.log('built', l.id + '.html', `(${Math.round(o.length / 1024)} KB)`); });
  EXTRA.forEach(p => { const o = buildExtra(p); if (o) console.log('built', p.id + '.html'); });
  buildIndex(); console.log('built index.html');
  buildInstructor();
  // Downloads: the lab kit (only files listed in lab-kit/PUBLISH.txt)
  const list = path.join(ROOT, 'lab-kit', 'PUBLISH.txt');
  if (fs.existsSync(list)) {
    const dl = path.join(DOCS, 'downloads'); fs.mkdirSync(dl, { recursive: true });
    for (const rel of fs.readFileSync(list, 'utf8').split('\n').map(s => s.trim()).filter(s => s && !s.startsWith('#'))) {
      const s = path.join(ROOT, 'lab-kit', rel);
      if (fs.existsSync(s)) fs.copyFileSync(s, path.join(dl, path.basename(rel))); else console.log('missing download', rel);
    }
  }
}
