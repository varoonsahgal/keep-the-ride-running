"""Dev tool: lock the catch-up packs (needs the private solutions/ folder) and zip the kit for download."""
import hashlib, json, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent; K = R / "lab-kit/gravity-grove"; S = R / "solutions"
sys.path.insert(0, str(K)); sys.dont_write_bytecode = True
from grove.catchup import lock, unlock
if S.exists():
    (K / "grove/packs").mkdir(exist_ok=True); files = {}
    codes = json.loads((S / "codes.json").read_text())
    for n in range(1, 12):
        d = S / f"lab{n:02d}"
        files.update({str(f.relative_to(d)).replace("\\", "/"): f.read_text("utf-8") for f in sorted(d.rglob("*")) if f.is_file()})
        word = codes[str(n + 1)]; salt = hashlib.sha256(f"pack{n}".encode()).digest()[:16]
        blob = lock(files, word, salt); assert unlock(blob, word) == files and unlock(blob, "NOPE") is None
        (K / f"grove/packs/before-lab-{n+1:02d}.txt").write_text(blob)
z = R / "docs/downloads/gravity-grove.zip"
with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as out:
    for f in sorted(K.rglob("*")):
        rel = f.relative_to(K.parent)
        if f.is_file() and not {"data", "__pycache__"} & set(rel.parts) and f.suffix not in (".mine", ".pyc") and f.name != ".DS_Store": out.write(f, rel)
print(z.stat().st_size // 1024, "KB,", len(zipfile.ZipFile(z).namelist()), "files")
