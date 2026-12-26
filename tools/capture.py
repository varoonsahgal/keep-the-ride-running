"""Dev tool: play every lab before and after its fix, keep the output (brief/runs) and Control Room shots (docs/images/shots)."""
import re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
R = Path(__file__).resolve().parent.parent; K = R / "lab-kit/gravity-grove"; S = R / "solutions"; PY = sys.argv[1] if len(sys.argv) > 1 else "python3"
OUT = R / "brief/runs"; OUT.mkdir(parents=True, exist_ok=True); SH = R / "docs/images/shots"; B = Path(tempfile.mkdtemp())
class Kit:
    def __init__(s, k, tag, port):
        s.d = B / tag; shutil.copytree(K, s.d, ignore=shutil.ignore_patterns("data", "__pycache__")); s.port = port; s.text = []; s.fix(*range(1, k + 1))
    def fix(s, *labs):
        for i in labs: shutil.copytree(S / f"lab{i:02d}", s.d, dirs_exist_ok=True)
    def __call__(s, line):
        r = subprocess.run([PY, "park.py", *line.split("|")] if "|" in line else [PY, "park.py", *line.split()], cwd=s.d, capture_output=True, text=True)
        s.text.append(f"$ python park.py {line.replace('|', ' ')}\n{r.stdout}{r.stderr}"); return r.stdout
    def note(s, t): s.text.append(f"##### {t}")
    def shot(s, name, guest="", clip=None, w=1360, h=900, click=None):
        srv = subprocess.Popen([PY, "park.py", "start", "--port", str(s.port), "--no-browser"], cwd=s.d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.7)
        try:
            with sync_playwright() as p:
                b = p.chromium.launch(channel="chrome"); pg = b.new_page(viewport={"width": w, "height": h}, device_scale_factor=2, reduced_motion="reduce")
                pg.goto(f"http://localhost:{s.port}/?guest={guest.replace('#', '%23')}"); pg.wait_for_timeout(900)
                if click: pg.click(click); pg.wait_for_timeout(600)
                f = B / f"{name}.png"; (pg.locator(clip).first if clip else pg).screenshot(path=str(f)); b.close()
            im = Image.open(f).convert("RGB")
            if im.width > 1440: im = im.resize((1440, round(im.height * 1440 / im.width)), Image.LANCZOS)
            im.save(SH / f"{name}.webp", quality=86)
        finally: srv.terminate(); srv.wait()
    def save(s, n): (OUT / f"lab{n:02d}.txt").write_text("\n".join(s.text), "utf-8")
def l1():
    k = Kit(0, "l1", 8801); k("doctor"); k("run saturday"); k("score"); k("ledger"); k("chat REQ-103"); k("chat REQ-105"); k("chat REQ-112"); k("chat REQ-107"); k.shot("lab01-before", "REQ-103"); k("check 1"); k.note("FIXED"); k.fix(1); k("score"); k("check 1"); k.shot("lab01-after", "REQ-105"); k.save(1)
def l2():
    k = Kit(1, "l2", 8802); k("run sunday"); k("trace REQ-202"); k.text.append((k.d / "data/desk.log").read_text()[:1500]); k.shot("lab02-before", "REQ-204"); k.note("FIXED"); k.fix(2); k("run sunday")
    for r in ("202", "204", "206"): k(f"trace REQ-{r}"); k(f"chat REQ-{r}")
    k("diagnose REQ-202 lost_receipt"); k("diagnose REQ-202 wrong_tool"); k("diagnose REQ-204 expired_key"); k("diagnose REQ-206 lost_receipt"); k.shot("lab02-trace", "REQ-204"); k.shot("lab02-trace-206", "REQ-206"); k("check 2"); k.save(2)
def l3():
    k = Kit(2, "l3", 8803); k("run double"); k("ledger"); k("trace REQ-301"); k.shot("lab03-before", "REQ-301"); k("check 3"); k.note("FIXED"); k.fix(3); k("run double"); k("ledger"); k("trace REQ-301"); k("trace REQ-302"); k("trace REQ-303"); k("check 3"); k.shot("lab03-after", "REQ-301"); k.save(3)
def l4():
    k = Kit(3, "l4", 8804); k("run outage"); k("check 4"); k.shot("lab04-before", "REQ-407"); k.note("FIXED"); k.fix(4); k("run outage"); k("trace REQ-407"); k("trace REQ-410"); k("check 4"); k.shot("lab04-after", "REQ-407"); k.note("still open after"); k.save(4)
def l5():
    k = Kit(4, "l5", 8805); k("run powercut"); k("ledger"); k("ops"); k.shot("lab05-dark", "REQ-501"); k("work"); k("ledger"); k("chat REQ-501"); k.shot("lab05-before", "REQ-501"); k("check 5"); k.note("FIXED"); k.fix(5); k("run powercut"); k("ops"); k.shot("lab05-saved", "REQ-501"); k("work"); k("ledger"); k("ops"); k("trace REQ-501"); k("check 5"); k.save(5)
def l6():
    k = Kit(5, "l6", 8806)
    for phase in ("BEFORE", "FIXED"):
        k.note(phase)
        if phase == "FIXED": k.fix(6)
        k("run bigpass"); o = k("ops"); op = re.search(r"(OP-\w+)\s+REQ-601", o).group(1); k.shot(f"lab06-ask-{phase.lower()}", "REQ-601"); k(f"approve"); k(f"amend {op} 24000"); k("work"); k("ledger"); k.shot(f"lab06-{phase.lower()}", "REQ-601"); k("check 6")
    k("approve"); k("clock 9"); k("work"); k("ledger"); k("approve"); k("work"); k("ledger"); k.save(6)
def l7():
    k = Kit(6, "l7", 8807); k("run notes"); k("chat REQ-701"); k("chat REQ-703"); k("chat REQ-704"); k("ledger"); k.shot("lab07-before", "REQ-701"); k("check 7"); k.note("FIXED"); k.fix(7); k("run notes"); k("ledger"); k("chat REQ-701"); k("chat REQ-704"); k("trace REQ-701"); k.shot("lab07-after", "REQ-701"); k("switch issue_refund off"); k("run notes"); k("check 7"); k.save(7)
def l8():
    k = Kit(7, "l8", 8808); k("rush"); k.shot("lab08-before", clip="#special"); k("check 8"); c = k.d / "service/config.json"; t = c.read_text(); c.write_text(t.replace('"workers": 3', '"workers": 40')); k.note("workers 40"); k("rush"); c.write_text(t); k.note("FIXED"); k.fix(8); k("rush"); k.shot("lab08-after", clip="#special"); k("check 8"); k("chat REQ-814"); k.save(8)
def l9():
    k = Kit(8, "l9", 8809); k("release"); k("suite 1.5"); k("canary 1.5 --percent 10"); k.shot("lab09-canary", clip="#special"); k("check 9"); k("score"); k.note("FIXED"); k.fix(9); k("canary 1.5 --percent 10"); k("suite 1.4"); k("suite 1.5"); k("release 1.5"); k("release 1.4"); k("check 9"); k("canary 1.5 --percent 40"); k("ops"); k.save(9)
def l10():
    k = Kit(9, "l10", 8810); k("books --dawn"); k("check 10"); k.note("FIXED"); k.fix(10); k("books --dawn"); k("books --repair"); k("books --repair"); k("check 10"); k.shot("lab10-after", "", h=1000); k.save(10)
def l11():
    k = Kit(10, "l11", 8811); k("alerts"); k("nightlog quiet --start 98"); k("nightlog quiet --start 40 --count 8"); k("nightlog busy --start 28 --count 8"); k("nightlog outage --start 46 --count 10"); k("nightlog leak --start 36 --count 24"); k("check 11"); k.note("FIXED"); k.fix(11); k("alerts"); k("check 11"); k.save(11)
def l12():
    k = Kit(11, "l12", 8812); k("gameday AB06"); k("score"); k("books"); k("ops"); k.shot("lab12-start", "REQ-G02"); k("trace REQ-G02"); k("trace REQ-G04"); k("chat REQ-G04"); k("switch issue_refund off"); k.shot("lab12-stopped", "REQ-G04"); k("submit"); k.save(12)
with ThreadPoolExecutor(4) as ex:
    for f, r in [(f, ex.submit(f)) for f in (l1, l2, l3, l4, l5, l6, l7, l8, l9, l10, l11, l12) if len(sys.argv) < 3 or f.__name__ in sys.argv[2:]]:
        try: r.result(); print(f.__name__, "ok")
        except Exception as e: print(f.__name__, "ERROR", repr(e)[:300])
shutil.rmtree(B)
