#!/usr/bin/env python3
"""Draws docs/images/diagrams/*.svg in the course palette. Lab 11 uses the recorded nights from the lab kit."""
import math, random, sys
from pathlib import Path
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/images/diagrams"; OUT.mkdir(parents=True, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, str(ROOT / "lab-kit/gravity-grove"))
from grove.nights import NIGHTS
BG, CARD, LINE, INK, DIM = "#10192B", "#1C2A47", "#3A4E7C", "#F4F1E8", "#AEB6D2"
CORAL, MINT, SUN, VIOLET, SKY, RED = "#FF7A59", "#3DDCA0", "#FFC845", "#A98BFF", "#6CC5FF", "#FF5D6C"
SANS = "'Bricolage Grotesque','Avenir Next','Segoe UI',system-ui,sans-serif"; MONO = "'JetBrains Mono',Menlo,Consolas,monospace"

class D:
    def __init__(s, name, title, h, w=960):
        s.name, s.w, s.h = name, w, h
        r = random.Random(name)
        stars = "".join(f'<circle cx="{r.randint(10,w-10)}" cy="{r.randint(8,h-8)}" r="{r.choice([.7,1,1.4])}" fill="#fff" opacity="{r.choice([.12,.2,.3])}"/>' for _ in range(46))
        s.o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}" font-family="{SANS}">', f"<title>{escape(title)}</title><defs>"]
        for c in (CORAL, MINT, SUN, VIOLET, SKY, RED, DIM):
            s.o.append(f'<marker id="a{c[1:]}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c}"/></marker>')
        s.o.append(f'</defs><rect width="{w}" height="{h}" rx="22" fill="{BG}"/>{stars}')
    def t(s, x, y, txt, size=17, c=INK, a="middle", w=500, mono=False, extra=""):
        s.o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" text-anchor="{a}" font-weight="{w}"{f" font-family={chr(34)}{MONO}{chr(34)}" if mono else ""} {extra}>{escape(txt)}</text>')
    def lines(s, x, y, ls, size=17, c=INK, a="middle", w=500, lh=1.35, mono=False):
        for i, l in enumerate(ls): s.t(x, y + i * size * lh, l, size, c, a, w, mono)
    def box(s, x, y, w, h, c=LINE, fill=CARD, r=14, sw=2, dash=""):
        s.o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{c}" stroke-width="{sw}"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}/>')
    def arr(s, x1, y1, x2, y2, c=DIM, dash="", sw=3, end=True):
        s.path(f"M{x1} {y1}L{x2} {y2}", c, dash, sw, end)
    def path(s, d, c=DIM, dash="", sw=3, end=True, fill="none"):
        s.o.append(f'<path d="{d}" fill="{fill}" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{f" stroke-dasharray={chr(34)}{dash}{chr(34)}" if dash else ""}{f" marker-end={chr(34)}url(#a{c[1:]}){chr(34)}" if end else ""}/>')
    def dot(s, x, y, r, c, sw=0, st=BG): s.o.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" stroke="{st}" stroke-width="{sw}"/>')
    def badge(s, x, y, n, c=SUN, r=17): s.dot(x, y, r, c); s.t(x, y + 6, str(n), 17, BG, w=800)
    def pip(s, x, y, k=1.0, mood="happy", c=CORAL):
        """Pip: a round ticket-booth robot with a striped cap."""
        m = {"happy": "M-11 9Q0 20 11 9", "flat": "M-9 13H9", "sad": "M-10 16Q0 7 10 16", "oh": "M-4 12a4 4.5 0 1 0 8 0a4 4.5 0 1 0-8 0"}[mood]
        s.o.append(f'<g transform="translate({x} {y}) scale({k})"><path d="M-24-20Q0-48 24-20z" fill="{c}"/><path d="M-9-31L-12-20H-4L-3-34zM5-34L5-20H13L11-31z" fill="{INK}" opacity=".9"/><circle cy="-39" r="4.5" fill="{SUN}"/><rect x="-30" y="-21" width="60" height="50" rx="19" fill="{INK}"/><rect x="-22" y="-13" width="44" height="34" rx="13" fill="{BG}"/><circle cx="-9" cy="0" r="4" fill="{MINT}"/><circle cx="9" cy="0" r="4" fill="{MINT}"/><path d="{m}" fill="none" stroke="{MINT}" stroke-width="3" stroke-linecap="round"/></g>')
    def booth(s, x, y, k=1.0):
        """TokenBooth: a booth with an awning."""
        s.o.append(f'<g transform="translate({x} {y}) scale({k})"><rect x="-32" y="-12" width="64" height="44" rx="5" fill="{INK}"/><path d="M-38-32H38L42-10H-42z" fill="{SUN}"/><path d="M-20-32H-8L-9-10H-23zM8-32H20L23-10H9z" fill="{CORAL}"/><rect x="-18" y="0" width="36" height="17" rx="4" fill="{BG}"/><text y="13" text-anchor="middle" font-size="12" font-weight="800" fill="{SUN}">PAY</text></g>')
    def cross(s, x, y, r=12, c=RED, sw=6): s.path(f"M{x-r} {y-r}L{x+r} {y+r}M{x+r} {y-r}L{x-r} {y+r}", c, sw=sw, end=False)
    def tick(s, x, y, r=10, c=MINT, sw=5): s.path(f"M{x-r} {y}L{x-r*.2} {y+r*.8}L{x+r} {y-r*.8}", c, sw=sw, end=False)
    def save(s): (OUT / f"{s.name}.svg").write_text("\n".join(s.o + ["</svg>"]), "utf-8")

# 1 ─ two truths
d = D("lab01-two-truths", "One request, two places to look: the reply and the ledger", 400)
d.box(30, 155, 190, 92, SKY); d.t(125, 192, "A guest asks", 19, w=700); d.t(125, 218, "Refund ORD-1003", 14, DIM, mono=True)
d.pip(318, 205, 1.25); d.arr(224, 201, 268, 201, SKY)
d.path("M362 185C420 150 430 105 482 98", CORAL); d.path("M362 222C420 250 430 298 482 304", MINT)
d.box(494, 45, 436, 108, CORAL); d.t(516, 76, "WHAT PIP SAID", 13, CORAL, "start", 800); d.t(516, 108, "Good news! Your refund is on its way.", 20, INK, "start", 700); d.t(516, 134, "Words. No money moved here.", 15, DIM, "start")
d.box(494, 250, 436, 108, MINT); d.t(516, 281, "WHAT THE LEDGER SAYS", 13, MINT, "start", 800); d.t(516, 313, "ORD-1003   no payment", 19, INK, "start", 700, True); d.t(516, 339, "This is the one that counts.", 15, DIM, "start")
d.t(712, 209, "They can disagree", 18, SUN, w=700); d.save()

# 2 ─ span tree
d = D("lab02-span-tree", "A trace as a tree of spans over time", 390)
d.t(40, 44, "One refund, one trace", 20, SUN, "start", 800); d.t(920, 44, "time →", 15, DIM, "end")
rows = [("whole request", 0, 100, VIOLET, 0), ("model", 0, 12, SKY, 1), ("tool: lookup_order", 12, 17, MINT, 1), ("model", 17, 29, SKY, 1), ("tool: issue_refund", 29, 88, MINT, 1), ("refund, try 1: no answer", 29, 56, RED, 2), ("refund, try 2", 60, 88, MINT, 2), ("model", 88, 100, SKY, 1)]
for i, (n, a, b, c, lv) in enumerate(rows):
    y = 68 + i * 38; x0, W = 330, 590
    d.t(40 + lv * 24, y + 19, n, 16, INK if c != RED else "#FFB3BA", "start", 700 if lv == 0 else 500)
    d.box(x0, y, W, 26, "none", "#182440", 7, 0); d.box(x0 + W * a / 100, y, W * (b - a) / 100, 26, "none", c, 7, 0)
    if lv: d.path(f"M{40+lv*24-14} {y-8}V{y+13}H{40+lv*24-4}", LINE, sw=2, end=False)
d.save()

# 3 ─ lost answer
d = D("lab03-lost-answer", "Pip asks, TokenBooth pays, the answer is lost, Pip asks again", 470)
d.pip(140, 78, 1.05, "oh"); d.t(140, 134, "Pip", 17, w=700); d.booth(820, 78, 1.05); d.t(820, 134, "TokenBooth", 17, w=700)
for x in (140, 820): d.path(f"M{x} 148V440", LINE, "3 9", 2.5, False)
d.arr(152, 180, 804, 180, CORAL); d.t(480, 170, "Pay $42 for ORD-1041", 17, w=700)
d.box(726, 196, 188, 38, MINT, "#143A33"); d.t(820, 221, "Paid $42", 17, MINT, w=800)
d.arr(804, 258, 505, 258, MINT, "9 9"); d.cross(484, 258); d.t(650, 247, "Done!", 16, MINT, w=700); d.t(472, 288, "The answer never arrives", 16, RED, "end", 700)
d.box(40, 306, 200, 34, SUN, "#3A2F12"); d.t(140, 328, "No answer. Try again?", 15, SUN, w=700)
d.arr(152, 362, 804, 362, CORAL); d.t(480, 352, "Pay $42 for ORD-1041", 17, w=700)
d.box(726, 378, 188, 38, RED, "#44202F"); d.t(820, 403, "Paid $42 again", 17, "#FF9AA4", w=800); d.save()

# 4 ─ breaker
d = D("lab04-breaker", "Circuit breaker: closed, open, one test call", 440)
for x, n, c, a, b in ((60, "CLOSED", MINT, "Calls go through.", "Failures are counted."), (366, "OPEN", RED, "Nobody calls.", "Everyone hears \"not now\"."), (672, "TEST", SUN, "One call goes through.", "Its result decides.")):
    d.box(x, 130, 228, 140, c); d.t(x + 114, 176, n, 26, c, w=800); d.t(x + 114, 212, a, 16); d.t(x + 114, 236, b, 15, DIM)
d.arr(292, 188, 358, 188, RED); d.arr(598, 188, 664, 188, SUN); d.t(325, 112, "5 failures in a row", 15, "#FF9AA4", w=700); d.t(631, 112, "30 seconds pass", 15, SUN, w=700)
d.path("M800 274C800 420 174 420 174 280", MINT); d.t(480, 414, "It worked: close", 16, MINT, w=700)
d.path("M720 274C690 318 560 318 520 280", RED); d.t(612, 340, "It failed: open again", 15, "#FF9AA4", w=700)
d.t(480, 52, "One breaker for each outside system, shared by all guests", 19, INK, w=700); d.save()

# 5 ─ write first
d = D("lab05-write-first", "Write the record, pay, write the result, tell the guest: four crash points", 390)
xs = [120, 360, 600, 840]; d.path("M60 190H905", LINE, sw=5)
for i, (x, a, b, c) in enumerate(zip(xs, ("Write it down", "Pay", "Write the result", "Tell the guest"), ("state: executing", "TokenBooth, with a key", "state: settled", "text message"), (SUN, CORAL, SUN, SKY))):
    d.dot(x, 190, 25, c, 6); d.t(x, 197, str(i + 1), 20, BG, w=800); d.t(x, 122, a, 20, w=800); d.t(x, 146, b, 14, DIM, mono=i in (0, 2))
for x, l in zip((60, 240, 480, 720), (["Power cut 1", "What now?"], ["Power cut 2", "What now?"], ["Power cut 3", "What now?"], ["Power cut 4", "What now?"])):
    d.path(f"M{x+4} 214L{x-8} 238H{x+6}L{x-6} 264", RED, sw=4, end=False); d.lines(x if x > 60 else 100, 296, l[:1], 15, "#FF9AA4", w=700); d.lines(x if x > 60 else 100, 318, l[1:], 15, MINT, w=700)
d.t(480, 52, "The power can fail at any moment", 21, w=800); d.t(480, 364, "After a restart, the record is all we have.", 14, DIM); d.save()

# 6 ─ fingerprint
d = D("lab06-fingerprint", "An approval is tied to the exact refund by a fingerprint", 420)
def slip(x, amt, c, code, head):
    d.box(x, 82, 260, 220, c, INK, 10, 4); d.t(x + 22, 118, head, 15, "#5E6178", "start", 800)
    for i, (k, v) in enumerate((("amount", amt), ("and ...", "?"), ("and ...", "?"), ("and ...", "?"))):
        hot = k == "amount" and c == RED
        d.t(x + 22, 152 + i * 28, k, 15, "#5E6178", "start"); d.t(x + 238, 152 + i * 28, v, 17, "#C4182B" if hot else BG, "end", 800, True)
    d.box(x + 22, 252, 216, 34, "none", BG, 8, 0); d.t(x + 130, 275, code, 17, c, w=700, mono=True)
slip(40, "$180.00", MINT, "9f3a 61c2", "WHAT MARISOL SAW"); slip(660, "$240.00", RED, "c71e 08bd", "WHAT IS THERE NOW")
d.arr(308, 268, 400, 268, MINT); d.arr(652, 268, 560, 268, RED); d.dot(480, 250, 62, CARD, 3, SUN); d.t(480, 246, "same", 18, SUN, w=800); d.t(480, 268, "code?", 18, SUN, w=800)
d.t(480, 122, "Compared just before paying", 17, w=700); d.t(480, 146, "in code, not by the model", 14, DIM)
d.arr(480, 316, 480, 344, RED); d.t(480, 374, "No. Ask Marisol again.", 21, "#FF9AA4", w=800); d.t(480, 50, "A yes belongs to one exact refund", 21, w=800); d.save()

# 7 ─ who decides
d = D("lab07-who-decides", "Text goes into the model, the model proposes, a guard in code decides", 420)
for i, (n, c, s_) in enumerate((("Pip's instructions", MINT, "ours"), ("The guest's message", RED, "anyone can write this"), ("A note on the order", RED, "anyone can write this"))):
    d.box(36, 96 + i * 78, 230, 60, c, dash="7 6" if c == RED else ""); d.t(151, 122 + i * 78, n, 17, w=700); d.t(151, 143 + i * 78, s_, 13, "#FF9AA4" if c == RED else MINT); d.path(f"M270 {126+i*78}C310 {126+i*78} 310 206 346 206", c)
d.pip(396, 206, 1.25, "oh"); d.t(396, 268, "proposes", 17, w=700); d.t(396, 60, "THE MODEL", 13, DIM, w=800); d.t(638, 60, "THE GUARD: PLAIN CODE", 13, DIM, w=800)
d.arr(442, 206, 520, 206, CORAL); d.box(530, 94, 216, 224, SUN, CARD, 16, 4)
for i, q in enumerate(("Is this tool on the list?", "Is it this guest's order?", "Within the price paid?", "Is the switch on?")): d.t(552, 136 + i * 48, q, 16, INK, "start", 700)
d.arr(752, 170, 806, 170, MINT); d.booth(864, 168, .9); d.t(864, 220, "yes: it runs", 15, MINT, w=700); d.arr(752, 270, 806, 270, RED); d.cross(836, 270, 11); d.t(864, 306, "no: denied", 15, "#FF9AA4", w=700)
d.box(530, 346, 216, 44, MINT); d.t(638, 374, "facts: login, order list", 15, MINT, w=700); d.arr(638, 344, 638, 324, MINT); d.save()

# 8 ─ queue
d = D("lab08-queue", "Three workers with and without a budget", 400)
def lanes(y, title, bars, c):
    d.t(40, y, title, 18, c, "start", 800)
    for i, row in enumerate(bars):
        d.t(40, y + 34 + i * 34, f"worker {i+1}", 14, DIM, "start"); d.box(124, y + 16 + i * 34, 800, 25, "none", "#182440", 6, 0)
        for a, b, col in row: d.box(124 + a * 8, y + 16 + i * 34, (b - a) * 8 - 3, 25, "none", col, 6, 0)
g, st, h = MINT, RED, SUN
lanes(48, "No budget: stuck conversations hold the line", [[(0, 4, g), (5, 9, g), (10, 98, st)], [(2, 6, g), (8, 12, g), (16, 100, st)], [(3, 7, g), (12, 16, g), (18, 22, g), (24, 90, st), (91, 95, g)]], "#FF9AA4")
lanes(218, "With a budget: stuck conversations end, the line moves", [[(0, 4, g), (5, 9, g), (10, 28, h), (30, 34, g), (40, 44, g), (52, 70, h), (74, 78, g), (86, 90, g)], [(2, 6, g), (8, 12, g), (16, 34, h), (38, 42, g), (47, 51, g), (58, 62, g), (70, 88, h), (92, 96, g)], [(3, 7, g), (12, 16, g), (18, 22, g), (24, 42, h), (44, 48, g), (55, 59, g), (66, 70, g), (80, 84, g), (90, 94, g)]], MINT)
for x, c, l in ((250, g, "normal guest"), (430, st, "stuck guest"), (600, h, "handed to a person")): d.box(x, 362, 20, 14, "none", c, 4, 0); d.t(x + 28, 375, l, 15, INK, "start")
d.save()

# 9 ─ gate
d = D("lab09-gate", "Three questions in order: harm, evidence, as good as before", 400)
qs = [("1", "Any new harm?", "more wrong payments", "yes", "ROLLBACK", RED), ("2", "Enough guests?", "fewer than 50", "no", "HOLD", SUN), ("3", "As right as before?", "more than 0.02 worse", "no", "ROLLBACK", RED)]
for i, (n, q, s_, ans, out, c) in enumerate(qs):
    x = 40 + i * 236; d.box(x, 92, 190, 128, LINE, CARD, 16, 3); d.badge(x + 95, 92, n, SKY); d.t(x + 95, 144, q, 18, w=800); d.t(x + 95, 170, s_, 14, DIM); d.t(x + 95, 188, "stops here", 13, DIM)
    d.arr(x + 95, 224, x + 95, 268, c); d.t(x + 108, 250, ans, 14, c, "start", 700); d.box(x + 25, 276, 140, 42, c); d.t(x + 95, 303, out, 17, c, w=800); d.arr(x + 194, 156, x + 228, 156, MINT)
d.box(752, 118, 174, 76, MINT, "#143A33", 16, 3); d.t(839, 164, "PROMOTE", 22, MINT, w=800)
d.t(480, 48, "Ask in this order", 21, w=800); d.t(480, 364, "Speed and smiles are nice extras. They never open a door.", 17, DIM, w=600); d.save()

# 10 ─ ledger match
d = D("lab10-ledger-match", "Our operations matched against the ledger: five kinds of mismatch", 440)
d.t(210, 48, "OUR OPERATIONS", 15, SKY, w=800); d.t(210, 68, "what we meant to do", 14, DIM); d.t(620, 48, "TOKENBOOTH'S LEDGER", 15, SUN, w=800); d.t(620, 68, "what happened to the money", 14, DIM)
rows = [("settled  $64", "$64", MINT, "match"), ("settled  $98", None, CORAL, "missing"), ("uncertain  $64", "$64", SKY, "unrecorded"), ("settled  $128", "$128, owed $64", SUN, "wrong_amount"), ("settled  $98", "$98 and $98", RED, "duplicate"), (None, "$64", VIOLET, "orphan")]
for i, (a, b, c, k) in enumerate(rows):
    y = 86 + i * 54
    d.box(100, y, 220, 40, c if a else LINE, CARD if a else "none", 9, 2, "" if a else "5 6"); d.box(510, y, 220, 40, c if b else LINE, CARD if b else "none", 9, 2, "" if b else "5 6")
    d.t(210, y + 26, a or "nothing", 16, INK if a else DIM, mono=bool(a)); d.t(620, y + 26, b or "nothing", 16, INK if b else DIM, mono=bool(b))
    d.path(f"M324 {y+20}H506", c, "" if a and b else "4 8", 3, False); d.t(756, y + 26, k, 17, c, "start", 800, True)
d.arr(140, 422, 700, 422, SKY, sw=2); d.t(72, 427, "walk 1", 14, SKY); d.arr(70, 376, 92, 376, VIOLET, sw=2); d.t(44, 381, "walk 2", 14, VIOLET); d.save()

# 11 ─ four nights (real data)
d = D("lab11-four-nights", "Completion rate and unconfirmed refunds over four recorded nights", 500)
info = {"quiet": ("Quiet night", "No page wanted", MINT), "busy": ("Busy night", "No page wanted", MINT), "outage": ("Outage night", "Trouble from minute 50", RED), "leak": ("Leak night", "Trouble from minute 40", RED)}
for i, (k, (n, s_, c)) in enumerate(info.items()):
    x, y, W = 40 + (i % 2) * 460, 40 + (i // 2) * 215, 420; d.box(x, y, W, 195, LINE)
    d.t(x + 18, y + 28, n, 18, INK, "start", 800); d.t(x + W - 18, y + 28, s_, 14, c, "end", 700)
    px, pw, py, ph = x + 18, W - 36, y + 46, 78
    if k in ("outage", "leak"): m = 50 if k == "outage" else 40; d.box(px + pw * m / 119, py - 2, pw * (119 - m) / 119, 134, "none", "#3A2238", 4, 0)
    d.path(f"M{px} {py+ph}H{px+pw}", LINE, sw=1, end=False)
    d.path("M" + "L".join(f"{px+pw*r['minute']/119:.1f} {py+ph*(1-r['completion_rate']):.1f}" for r in NIGHTS[k]), SKY, sw=2.4, end=False)
    by = y + 180; mx = 30
    d.path("M" + "L".join(f"{px+pw*r['minute']/119:.1f} {by-42*min(r['uncertain_open'],mx)/mx:.1f}" for r in NIGHTS[k]), CORAL, sw=2.6, end=False)
d.box(270, 472, 18, 5, "none", SKY, 2, 0); d.t(296, 481, "completion rate", 15, INK, "start"); d.box(500, 472, 18, 5, "none", CORAL, 2, 0); d.t(526, 481, "unconfirmed refunds waiting", 15, INK, "start"); d.save()

# 12 ─ five moves
d = D("lab12-five-moves", "Five moves around a ferris wheel: stop, keep, find, fix and prove, repair and report", 520)
cx, cy, R = 480, 258, 158
d.path(f"M{cx} {cy}L{cx-100} 492M{cx} {cy}L{cx+100} 492M{cx-140} 492H{cx+140}", CORAL, sw=7, end=False)
d.o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="none" stroke="{SUN}" stroke-width="5"/><circle cx="{cx}" cy="{cy}" r="{R-16}" fill="none" stroke="{SUN}" stroke-width="1.5" opacity=".6"/>')
mv = [("Stop", "Switch it off. Small, quick,", "easy to undo.", CORAL), ("Keep", "Copy the evidence before", "you change anything.", SKY), ("Find", "Trace one guest per problem.", "Look for more than one cause.", VIOLET), ("Fix and prove", "New guests under the same", "conditions are the proof.", MINT), ("Repair and report", "Put every guest right. Say how", "many, since when, what next.", SUN)]
for i, (n, a, b, c) in enumerate(mv):
    an = math.radians(-90 + i * 72); x, y = cx + R * math.cos(an), cy + R * math.sin(an); d.path(f"M{cx} {cy}L{x:.0f} {y:.0f}", SUN, sw=2, end=False)
for i, (n, a, b, c) in enumerate(mv):
    an = math.radians(-90 + i * 72); x, y = cx + R * math.cos(an), cy + R * math.sin(an); d.dot(x, y, 27, c, 5); d.t(x, y + 8, str(i + 1), 23, BG, w=800)
    if i == 0: tx, ty, an_ = x + 44, y - 46, "start"
    elif i in (1, 2): tx, ty, an_ = x + 42, y - 12, "start"
    else: tx, ty, an_ = x - 42, y - 12, "end"
    d.t(tx, ty, n, 21, c, an_, 800); d.t(tx, ty + 23, a, 14.5, INK, an_); d.t(tx, ty + 42, b, 14.5, INK, an_)
d.pip(cx, cy, 1.0, "happy"); d.save()
# slides only ─ the agent loop
d = D("s-loop", "How Pip works: the model picks a tool, code runs it, the result goes back", 430)
d.box(30, 150, 170, 84, SKY); d.t(115, 186, "Guest", 21, w=800); d.t(115, 212, "Refund, please", 15, DIM); d.arr(206, 192, 262, 192, SKY)
d.pip(330, 196, 1.7); d.t(330, 286, "The model decides", 18, w=700)
d.path("M396 158C470 96 560 96 624 136", CORAL); d.t(508, 86, "call issue_refund", 17, CORAL, w=700, mono=True); d.path("M624 250C560 296 470 292 398 236", MINT); d.t(512, 318, "result: settled", 17, MINT, w=700, mono=True)
d.box(632, 122, 290, 142, SUN); d.t(777, 156, "Your code runs the tool", 19, SUN, w=800); d.lines(777, 190, ["look up the order", "read the policy", "pay the refund"], 16, INK, lh=1.45)
d.t(480, 384, "Round and round, until the model has an answer", 19, DIM, w=600); d.save()
# slides only ─ waiting
d = D("s-backoff", "Trying again at once, waiting longer, and waiting longer with a random bit", 440)
r = random.Random(4)
for j, (n, s_, c) in enumerate((("Try again at once", "everybody hits the booth together", RED), ("Wait longer each time", "still together, less often", SUN), ("Add a random bit", "spread out: the booth can breathe", MINT))):
    y = 100 + j * 120; d.t(40, y - 40, n, 20, c, "start", 800); d.t(300, y - 40, s_, 16, DIM, "start"); d.path(f"M40 {y+34}H920", LINE, sw=2, end=False)
    for g in range(9):
        for k in (range(12) if j == 0 else (0, 1, 3, 7)):
            x = 60 + k * (72 if j == 0 else 110) + (g * 1.5 if j < 2 else r.uniform(-14, 60 + 14 * k)); d.dot(min(x, 915), y + 24 - (g * 5 if j < 2 else r.uniform(0, 40)), 4.5, c)
d.t(480, 424, "time  →", 15, DIM); d.save()
# slides only ─ rule of two
d = D("s-ruleoftwo", "Three circles: reads strangers' text, reaches private data, changes the world", 520)
for x, y, c in ((400, 200, SKY), (560, 200, VIOLET), (480, 330, CORAL)): d.o.append(f'<circle cx="{x}" cy="{y}" r="140" fill="{c}" fill-opacity=".2" stroke="{c}" stroke-width="4"/>')
d.lines(236, 150, ["Reads text", "strangers write"], 20, SKY, "end", 800); d.lines(724, 150, ["Reaches private data", "or key systems"], 20, VIOLET, "start", 800); d.lines(640, 420, ["Changes things", "or sends them out"], 20, CORAL, "start", 800)
d.t(480, 236, "All three:", 18, INK, w=800); d.t(480, 260, "a person", 18, INK, w=800); d.t(480, 284, "in between", 18, INK, w=800); d.save()
# slides only ─ pass^k
d = D("s-passk", "An agent that is right 75 percent of the time, asked k times in a row", 440)
for k in range(1, 9):
    v = .75 ** k; x = 90 + (k - 1) * 102; h = 300 * v; d.box(x, 370 - h, 72, h, "none", CORAL if k != 3 else SUN, 8, 0); d.t(x + 36, 360 - h, f"{v*100:.0f}%", 21, INK, w=800); d.t(x + 36, 400, str(k), 18, DIM, w=700)
d.t(480, 428, "times in a row, all of them right", 16, DIM); d.save()
# slides only ─ release
d = D("s-release", "A release is model, prompt, policy and tools", 400)
for i, (n, v, c) in enumerate((("Model", "pip-standard", CORAL), ("Prompt", "guest-refunds-v7", SKY), ("Policy", "refunds-2026", VIOLET), ("Tools", "tools-v3", MINT))):
    x = 40 + i * 228; d.box(x, 60, 196, 120, c, CARD, 18, 3); d.t(x + 98, 112, n, 26, c, w=800); d.t(x + 98, 148, v, 15, INK, mono=True); d.path(f"M{x+98} 184C{x+98} 236 480 220 480 268", c)
d.box(340, 278, 280, 82, SUN, "#3A2F12", 18, 4); d.t(480, 330, "Release 1.4", 30, SUN, w=800); d.save()
print(len(list(OUT.glob("*.svg"))), "diagrams")
