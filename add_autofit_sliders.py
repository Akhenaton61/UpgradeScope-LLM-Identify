import pathlib, re, py_compile, subprocess

# 1. Laufende app.py-Instanz sauber beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. app.py: Backend-Helper für Dateigröße & freien GPU-VRAM ergänzen
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

autofit_py = '''    def analyze_model_fit(self, model_path):
        import pathlib
        p = pathlib.Path((model_path or "").strip().strip('"'))
        size_gb = round(p.stat().st_size / (1024 ** 3), 2) if p.exists() and p.is_file() else 0.0
        # Konservativ 25.5 GB nutzbaren VRAM von 27 GB einplanen (Windows Desktop-Overhead)
        usable_vram = 25.5
        if size_gb <= 0:
            return {"ok": False, "size_gb": 0}
        if size_gb <= 15.0:
            ctx, layers = 32768, 99
            mode = "100% VRAM (Ultra-Fast, großer Kontext)"
        elif size_gb <= 21.5:
            ctx, layers = 16384, 99
            mode = "100% VRAM (Komplett auf GPUs)"
        elif size_gb <= 25.0:
            ctx, layers = 8192, 42
            mode = "Hybrid (Maximaler GPU-Anteil + Sicherer Puffer)"
        else:
            # z.B. 28.95 GB (IQ3_S) oder 33.52 GB (Q4_K_XL)
            ratio = max(0.45, min(0.82, (usable_vram - 2.2) / size_gb))
            layers = max(18, int(round(48 * ratio)))
            ctx = 8192
            mode = f"Hybrid-Split ({layers} Layer auf GPUs, Rest im 32GB-RAM)"
        return {
            "ok": True,
            "size_gb": size_gb,
            "ctx": ctx,
            "layers": layers,
            "split": "16,11",
            "mode": mode
        }

    def list_llama_builds('''

if "def analyze_model_fit" not in app_src and "    def list_llama_builds(" in app_src:
    app_src = app_src.replace("    def list_llama_builds(", autofit_py, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py Auto-Fit-Berechnung ergänzt!")

# 3. index.html: Auto-Fit Button + Slider für Kontext & Layers einbauen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# Prüfen welche IDs die Felder Kontext und Layers in index.html haben
m_ctx = re.search(r'<input[^>]*id="([^"]+)"[^>]*value="(?:32768|131072|8192|4096)"', h)
m_ngl = re.search(r'<input[^>]*id="([^"]+)"[^>]*value="99"', h)
ctx_id = m_ctx.group(1) if m_ctx else "pCtx"
ngl_id = m_ngl.group(1) if m_ngl else "pNgl"
print(f"2) Gefundene Felder -> Kontext: #{ctx_id}, Layers: #{ngl_id}")

# Kontext / Layers Block um ⚡ Auto-Fit Button und 2 Slider erweitern
target_pattern = rf'(<label[^>]*>Kontext\s*/\s*Layers</label>.*?</div>)'
replacement_block = f'''<div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
  <label class="fld" style="margin:0">Kontext / Layers</label>
  <button class="btn" id="btnAutoFitVram" style="padding:2px 8px;font-size:11px;border-color:#00d4ff;color:#00d4ff" title="Kontext & GPU-Layers automatisch an Modellgröße und 27 GB VRAM anpassen">⚡ Auto-Fit</button>
</div>
<div class="row" style="gap:6px">
  <input type="number" id="{ctx_id}" value="16384" step="1024" style="width:92px">
  <input type="number" id="{ngl_id}" value="99" min="0" max="99" style="width:62px">
</div>
<div style="margin-top:6px;display:grid;grid-template-columns:1fr 1fr;gap:8px;font-size:11px;color:#8b949e">
  <div>
    <div style="display:flex;justify-content:space-between"><span>Kontext</span><span id="lblCtxSlider">16k</span></div>
    <input type="range" id="rngCtx" min="2048" max="65536" step="2048" value="16384" style="width:100%;accent-color:#00d4ff;cursor:pointer">
  </div>
  <div>
    <div style="display:flex;justify-content:space-between"><span>GPU-Layers</span><span id="lblNglSlider">99</span></div>
    <input type="range" id="rngNgl" min="0" max="99" step="1" value="99" style="width:100%;accent-color:#3fb950;cursor:pointer">
  </div>
</div>'''

h, n_rep = re.subn(target_pattern, lambda m: replacement_block, h, count=1, flags=re.S)
print("3) Slider & Auto-Fit UI eingefügt:", n_rep)

autofit_js = f"""
<script>
window.addEventListener("DOMContentLoaded", () => {{
  const $ = id => document.getElementById(id);
  const ctxInp = $("{ctx_id}");
  const nglInp = $("{ngl_id}");
  const rngCtx = $("rngCtx");
  const rngNgl = $("rngNgl");

  function syncSlidersFromInputs() {{
    if (ctxInp && rngCtx) {{
      const v = parseInt(ctxInp.value, 10) || 8192;
      rngCtx.value = Math.min(65536, Math.max(2048, v));
      if ($("lblCtxSlider")) $("lblCtxSlider").textContent = Math.round(v / 1024) + "k";
    }}
    if (nglInp && rngNgl) {{
      const l = parseInt(nglInp.value, 10) || 0;
      rngNgl.value = Math.min(99, Math.max(0, l));
      if ($("lblNglSlider")) $("lblNglSlider").textContent = l;
    }}
  }}

  function triggerCliUpdate() {{
    if (ctxInp) ctxInp.dispatchEvent(new Event("input", {{ bubbles: true }}));
    if (nglInp) nglInp.dispatchEvent(new Event("input", {{ bubbles: true }}));
  }}

  if (rngCtx && ctxInp) {{
    rngCtx.oninput = () => {{
      ctxInp.value = rngCtx.value;
      if ($("lblCtxSlider")) $("lblCtxSlider").textContent = Math.round(rngCtx.value / 1024) + "k";
      triggerCliUpdate();
    }};
    ctxInp.addEventListener("input", syncSlidersFromInputs);
  }}

  if (rngNgl && nglInp) {{
    rngNgl.oninput = () => {{
      nglInp.value = rngNgl.value;
      if ($("lblNglSlider")) $("lblNglSlider").textContent = rngNgl.value;
      triggerCliUpdate();
    }};
    nglInp.addEventListener("input", syncSlidersFromInputs);
  }}

  async function runAutoFit(announce = true) {{
    if (!window.pywebview || !window.pywebview.api || !$("pModel")) return;
    const modPath = $("pModel").value.trim();
    if (!modPath) return;
    const res = await window.pywebview.api.analyze_model_fit(modPath);
    if (res && res.ok) {{
      if (ctxInp) ctxInp.value = res.ctx;
      if (nglInp) nglInp.value = res.layers;
      if ($("pSplit") && !$("pSplit").value.trim()) $("pSplit").value = res.split;
      syncSlidersFromInputs();
      triggerCliUpdate();
      if (announce && $("srvStatusMsg")) {{
        $("srvStatusMsg").innerHTML = `<span style="color:#00d4ff">⚡ Auto-Fit (${{res.size_gb}} GB):</span> ${{res.mode}} → <b>-c ${{res.ctx}} -ngl ${{res.layers}}</b>`;
      }}
    }}
  }}

  if ($("btnAutoFitVram")) {{
    $("btnAutoFitVram").onclick = () => runAutoFit(true);
  }}

  // Auch beim Laden eines Modells aus Tab 3 automatisch anpassen
  if ($("pModel")) {{
    $("pModel").addEventListener("change", () => runAutoFit(true));
  }}

  syncSlidersFromInputs();
}});
</script>
"""

if "btnAutoFitVram" in h and "runAutoFit" not in h:
    h = h.replace("</body>", autofit_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("4) Auto-Fit & Slider aktiv – starte UpgradeScope LLM Identify...")
