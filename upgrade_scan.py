import pathlib, re

# 1. app.py: scan_gguf_folder rekursiv machen (rglob)
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")
app_src = app_src.replace('.glob("*.gguf")', '.rglob("*.gguf")').replace(".glob('*.gguf')", ".rglob('*.gguf')")
p_app.write_text(app_src, "utf-8")

# 2. index.html: Klick-Button "In CLI laden" bei jedem gefundenen Modell ergänzen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")
old_map = 'list.map(x => `<div style="padding:6px 0;border-bottom:1px solid #21262d">${x.name || x.file || x} — <b>${Number(x.size_gb || 0).toFixed(2)} GB</b></div>`).join("")'
new_map = '''list.map(x => {
  const full = (x.path || (dir.replace(/\\\\+$/, "") + "\\\\" + (x.name || x.file || x))).replace(/"/g, """);
  const label = x.name || x.file || x;
  const gb = Number(x.size_gb || 0).toFixed(2);
  return `<div style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #21262d"><span>${label} — <b>${gb} GB</b></span><button class="btn" onclick="document.getElementById('pModel').value='${full.replace(/\\/g, "\\\\\\\\")}';document.getElementById('pModel').dispatchEvent(new Event('input'));document.querySelector('[data-tab=t4], #tab-t4')?.click();">In CLI laden</button></div>`;
}).join("")'''

if old_map in h:
    h = h.replace(old_map, new_map, 1)
    p_html.write_text(h, "utf-8")
print("Rekursiver Scan & 'In CLI laden' aktiviert!")
