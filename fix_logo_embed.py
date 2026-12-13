import base64, pathlib, re

root = pathlib.Path.cwd()
p_html = root / "index.html"
h = p_html.read_text("utf-8")

# Nach einer passenden Logo-/Icon-Datei im Projektordner suchen
img_candidates = []
for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.ico"):
    for f in root.rglob(ext):
        if any(skip in str(f).lower() for skip in ("build", "dist", "__pycache__", ".venv", "venv")):
            continue
        if any(k in f.name.lower() for k in ("logo", "icon", "brand", "upgradescope", "app")):
            img_candidates.append(f)

if not img_candidates:
    for ext in ("*.png", "*.jpg", "*.jpeg", "*.webp"):
        for f in root.glob(ext):
            img_candidates.append(f)

if img_candidates:
    chosen = img_candidates[0]
    mime = "image/png"
    low = chosen.suffix.lower()
    if low in (".jpg", ".jpeg"):
        mime = "image/jpeg"
    elif low == ".webp":
        mime = "image/webp"
    elif low == ".ico":
        mime = "image/x-icon"
    b64 = base64.b64encode(chosen.read_bytes()).decode("ascii")
    logo_html = f'<img src="data:{mime};base64,{b64}" alt="UpgradeScope Logo" style="height:28px;width:auto;border-radius:6px;object-fit:contain;display:block">'
    print("Logo eingebettet aus:", chosen)
else:
    logo_html = '<svg width="28" height="28" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" style="display:block"><rect width="28" height="28" rx="6" fill="#0d1117" stroke="#00d4ff" stroke-width="1.5"/><path d="M7 18L14 8L21 18H17.5L14 12.8L10.5 18H7Z" fill="#00d4ff"/><circle cx="14" cy="20" r="2" fill="#3fb950"/></svg>'
    print("Keine Bilddatei gefunden – sauberes UpgradeScope-SVG eingesetzt.")

# Erstes <img> im Header oder Bereich neben UpgradeScope LLM Identify ersetzen
h_new, n = re.subn(r'<img[^>]*>', lambda m: logo_html, h, count=1, flags=re.I)
if n == 0:
    h_new, n = re.subn(r'(UpgradeScope\s*LLM\s*Identify)', lambda m: logo_html + "<span>" + m.group(1) + "</span>", h, count=1)

p_html.write_text(h_new, "utf-8")
print("Ersetzte Logo-Tags:", n)
