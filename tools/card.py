"""Draws docs/images/card.png, the picture people see when they share a link. Needs playwright and Chrome."""
import re
from pathlib import Path
from playwright.sync_api import sync_playwright
R = Path(__file__).resolve().parent.parent
svg = re.search(r'<div class="hero-art">\s*(<svg[\s\S]*?</svg>)', (R / "pages/index.html").read_text("utf-8")).group(1).replace('class="cab"', 'class="cab is-done"')
html = f"""<link rel=stylesheet href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&display=swap">
<body style="margin:0;width:1200px;height:630px;background:radial-gradient(circle at 80% 0,#2C3A66,transparent 60%),#10192B;color:#fff;font-family:'Bricolage Grotesque';display:grid;grid-template-columns:1fr 540px;align-items:center">
<div style="padding-left:70px"><div style="font-size:82px;font-weight:800;line-height:1">Keep the Ride<br><span style="background:linear-gradient(90deg,#FF7A59,#FFC845,#3DDCA0);-webkit-background-clip:text;color:transparent">Running</span></div>
<p style="font-size:32px;line-height:1.3;color:#C3C6E3;margin:28px 0 0">AI agents in production.<br>Three days, twelve labs,<br>one very polite agent.</p></div>{svg}</body>"""
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome"); g = b.new_page(viewport={"width": 1200, "height": 630}, reduced_motion="reduce")
    g.set_content(html, wait_until="networkidle"); g.wait_for_timeout(500); g.screenshot(path=str(R / "docs/images/card.png")); b.close()
