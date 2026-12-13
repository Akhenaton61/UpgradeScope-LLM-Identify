import pathlib, re, py_compile, subprocess

# 1. Laufende app.py-Instanz sauber beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. app.py: Smart-Auto-Fit verbessern (berechnet jetzt auch nach ausgewähltem Kontext!)
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

smart_fit_py = '''    def analyze_model_fit(self, model_path, target_ctx=0):
        import pathlib
        p = pathlib.Path((model_path or "").strip().strip('"'))
        size_gb = round(p.stat().st_size / (1024 ** 3), 2) if p.exists() and p.is_file() else 0.0
        usable_vram = 25.0  # 27 GB Gesamt-VRAM minus Windows/Desktop-Puffer
        if size_gb <= 0:
            return {"ok": False, "size_gb": 0}

        # Wenn kein Wunsch-Kontext übergeben wurde, sinnvollen Standard je nach Modellgröße wählen
        if not target_ctx or target_ctx <= 0:
            if size_gb <= 14.5:
                ctx = 32768
            elif size_gb <= 21.0:
                ctx = 16384
            else:
                ctx = 8192
        else:
            ctx = int(target_ctx)

        # Grobe KV-Cache-Schätzung (mit Flash Attention / Q8/F16 Puffer)
        kv_gb = round((ctx / 8192.0) * (0.85 if size_gb > 20 else 0.55), 2)
        free_for_weights = max(8.0, usable_vram - kv_gb - 1.2)

        if size_gb <= free_for_weights:
            layers = 99
            mode = f"100% VRAM ({size_gb} GB + ~{kv_gb} GB KV-Cache passen komplett auf GPUs)"
        else:
            ratio = max(0.35, min(0.85, free_for_weights / size_gb))
            layers = max(16, int(round(48 * ratio)))
            mode = f"Hybrid-Split ({layers} Layer auf GPUs, Rest im 32GB-RAM – schützt Vulkan1)"

        return {
            "ok": True,
            "size_gb": size_gb,
            "ctx": ctx,
            "layers": layers,
            "split": "16,11",
            "mode": mode
        }

'''

app_src, n_fit = re.subn(
    r"    def analyze_model_fit\(self.*?(?=\n    def list_llama_builds\()",
    lambda m: smart_fit_py,
    app_src,
    count=1,
    flags=re.S
)
p_app.write_text(app_src, "utf-8")
py_compile.compile("app.py", doraise=True)
print("1) app.py Smart-Auto-Fit aktualisiert:", n_fit)

# 3. index.html: Tab 4 schön & übersichtlich neu gestalten (Nicht-linearer Regler 2k..128k..1M + Quick-Chips)
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# Bestehende Build-Optionen übernehmen, falls vorhanden
m_opts = re.search(r'<select[^>]*id="pBuildSelect"[^>]*>(.*?)</select>', h, re.S)
build_opts = m_opts.group(1) if m_opts else '<option value="llama-server.exe">System PATH</option>'

new_tab4_html = f'''<div id="tab-presets" class="tab-pane" style="display:none">
  <style>
    .us-grid-2 {{ display:grid; grid-template-columns:1.25fr 0.75fr; gap:14px; margin-bottom:14px; }}
    .us-card {{ background:#11161d; border:1px solid #21262d; border-radius:10px; padding:14px 16px; }}
    .us-card-hdr {{ display:flex; justify-content:space-between; align-items:center; margin-bottom:12px; gap:8px; flex-wrap:wrap; }}
    .us-card-title {{ font-size:12px; font-weight:700; letter-spacing:.06em; color:#00d4ff; text-transform:uppercase; }}
    .us-chip-row {{ display:flex; flex-wrap:wrap; gap:5px; margin-top:6px; }}
    .us-chip {{ background:#161b22; border:1px solid #30363d; color:#c9d1d9; border-radius:6px; padding:3px 8px; font-size:11px; cursor:pointer; transition:.15s; }}
    .us-chip:hover {{ border-color:#00d4ff; color:#fff; background:#1c2430; }}
    .us-chip.active {{ border-color:#00d4ff; background:rgba(0,212,255,.15); color:#00d4ff; font-weight:600; }}
    .us-chip.green:hover, .us-chip.green.active {{ border-color:#3fb950; background:rgba(63,185,80,.15); color:#3fb950; }}
    .us-slider-box {{ background:#0d1117; border:1px solid #21262d; border-radius:8px; padding:10px 12px; margin-bottom:10px; }}
    .us-badge {{ font-size:11px; padding:2px 8px; border-radius:999px; background:rgba(0,212,255,.12); color:#00d4ff; font-weight:600; }}
    .us-badge.green {{ background:rgba(63,185,80,.14); color:#3fb950; }}
    .us-action-bar {{ display:flex; flex-wrap:wrap; gap:8px; align-items:center; justify-content:space-between; background:#11161d; border:1px solid #21262d; border-radius:10px; padding:12px 16px; margin-bottom:14px; }}
  </style>

  <div class="us-grid-2">
    <!-- LINKE KARTE: MODELL, ENGINE & PROJEKTOR -->
    <div class="us-card">
      <div class="us-card-hdr">
        <span class="us-card-title">● Modell & Vulkan-Engine</span>
        <div class="row" style="gap:6px">
          <button class="btn" id="btnLoadPresetJson" style="padding:4px 10px;font-size:12px;border-color:#00d4ff;color:#00d4ff">📂 Preset laden</button>
          <select id="selSavedPresets" style="max-width:210px;font-size:12px;padding:4px 8px"><option value="">Gespeicherte Presets...</option></select>
          <button class="btn" id="btnRefreshPresets" style="padding:4px 8px;font-size:12px" title="Gespeicherte Presets aktualisieren">↻</button>
        </div>
      </div>

      <label class="fld">Modell-Datei (-m)</label>
      <input type="text" id="pModel" value="D:\\Ollama Modelle\\Qwen4-35B-A3B-Heretic-IQ2_XXS.gguf" style="margin-bottom:10px">

      <label class="fld">llama.cpp Engine / Vulkan-Build</label>
      <div class="row" style="gap:6px;margin-bottom:10px">
        <select id="pBuildSelect" style="flex:1">{build_opts}</select>
        <button class="btn" id="btnAutoScanBuilds" title="Alle Ordner automatisch nach Builds durchsuchen">🔍 Auto-Suche</button>
        <button class="btn" id="btnPickBuildDir" title="Eigenen Engine-Ordner wählen">Ordner...</button>
      </div>

      <label class="fld">Vision / Multimodal Projektor (--mmproj, optional)</label>
      <div class="row" style="gap:6px">
        <input type="text" id="pMmproj" placeholder="Optional: D:\\Ollama Modelle\\mmproj-....gguf" style="flex:1">
        <button class="btn" id="btnPickMmproj">Wählen...</button>
        <button class="btn" id="btnClearMmproj" title="Leeren">×</button>
      </div>
    </div>

    <!-- RECHTE KARTE: GPU-TUNING & KONTEXT-REGLER -->
    <div class="us-card">
      <div class="us-card-hdr">
        <span class="us-card-title">● GPU-Split & Kontext-Tuning</span>
        <button class="btn" id="btnAutoFitVram" style="padding:4px 10px;font-size:12px;border-color:#00d4ff;color:#00d4ff;font-weight:600">⚡ Smart Auto-Fit</button>
      </div>

      <!-- KONTEXT SLIDER (4k bis 128k fein, 128k bis 1M grober) -->
      <div class="us-slider-box">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <span style="font-size:12px;font-weight:600;color:#e6edf3">Kontextfenster (-c)</span>
          <div class="row" style="gap:6px">
            <span id="lblCtxTier" class="us-badge">Feinbereich (≤128k)</span>
            <input type="number" id="pCtx" value="16384" step="1024" style="width:94px;padding:3px 6px;font-size:12px;text-align:right">
          </div>
        </div>
        <input type="range" id="rngCtxMega" min="0" max="1000" step="1" value="125" style="width:100%;accent-color:#00d4ff;cursor:pointer">
        <div style="display:flex;justify-content:space-between;font-size:10px;color:#8b949e;margin-top:2px">
          <span>2k</span><span>32k</span><span>64k</span><span style="color:#00d4ff;font-weight:600">128k (50%)</span><span>256k</span><span>512k</span><span>1M</span>
        </div>
        <div class="us-chip-row" id="ctxQuickChips">
          <button type="button" class="us-chip" data-ctx="4096">4k</button>
          <button type="button" class="us-chip" data-ctx="8192">8k</button>
          <button type="button" class="us-chip" data-ctx="16384">16k</button>
          <button type="button" class="us-chip" data-ctx="32768">32k</button>
          <button type="button" class="us-chip" data-ctx="65536">64k</button>
          <button type="button" class="us-chip" data-ctx="131072">128k</button>
          <button type="button" class="us-chip" data-ctx="262144">256k</button>
          <button type="button" class="us-chip" data-ctx="524288">512k</button>
          <button type="button" class="us-chip" data-ctx="1048576">1M</button>
        </div>
      </div>

      <!-- GPU LAYERS SLIDER -->
      <div class="us-slider-box">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">
          <span style="font-size:12px;font-weight:600;color:#e6edf3">GPU-Layers (-ngl)</span>
          <div class="row" style="gap:6px">
            <span id="lblNglMode" class="us-badge green">Alle auf GPU</span>
            <input type="number" id="pNgl" value="99" min="0" max="99" style="width:68px;padding:3px 6px;font-size:12px;text-align:right">
          </div>
        </div>
        <input type="range" id="rngNgl" min="0" max="99" step="1" value="99" style="width:100%;accent-color:#3fb950;cursor:pointer">
        <div class="us-chip-row" id="nglQuickChips">
          <button type="button" class="us-chip green" data-ngl="0">0 (CPU)</button>
          <button type="button" class="us-chip green" data-ngl="20">20</button>
          <button type="button" class="us-chip green" data-ngl="32">32</button>
          <button type="button" class="us-chip green" data-ngl="40">40</button>
          <button type="button" class="us-chip green" data-ngl="99">99 (Max)</button>
        </div>
      </div>

      <!-- TENSOR SPLIT & FLASH ATTENTION -->
      <div style="display:flex;justify-content:space-between;align-items:center;gap:10px">
        <div style="flex:1">
          <label class="fld" style="margin-bottom:3px">Tensor-Split (6900 XT, 1080 Ti)</label>
          <div class="row" style="gap:6px">
            <input type="text" id="pSplit" value="16,11" style="width:90px;padding:4px 8px">
            <button type="button" class="us-chip" onclick="document.getElementById('pSplit').value='16,11';document.getElementById('pSplit').dispatchEvent(new Event('input',{bubbles:true}))">16,11</button>
            <button type="button" class="us-chip" onclick="document.getElementById('pSplit').value='11,16';document.getElementById('pSplit').dispatchEvent(new Event('input',{bubbles:true}))">11,16</button>
          </div>
        </div>
        <label style="display:flex;align-items:center;gap:6px;cursor:pointer;font-size:12px;margin-top:16px">
          <input type="checkbox" id="pFa" checked> Flash Attention (-fa on)
        </label>
      </div>
    </div>
  </div>

  <!-- AKTIONSLEISTE -->
  <div class="us-action-bar">
    <div class="row" style="gap:8px;flex-wrap:wrap">
      <button class="btn" id="btnStartServer" style="border-color:#3fb950;color:#3fb950;font-weight:700;padding:7px 16px">▶ Server starten</button>
      <button class="btn" id="btnStopServer" style="border-color:#f85149;color:#f85149;padding:7px 14px">■ Stopp</button>
      <button class="btn" id="btnCopyCli">CLI kopieren</button>
      <button class="btn" id="btnSavePreset">presets.json speichern</button>
      <button class="btn" id="btnSaveBat">.bat speichern</button>
    </div>
    <div id="srvStatusMsg" style="font-size:12px;color:#8b949e">Bereit – wähle ein Preset oder klicke ⚡ Smart Auto-Fit</div>
  </div>

  <!-- STARTBEFEHL & PRESETS.JSON NEBENEINANDER -->
  <div class="us-grid-2" style="grid-template-columns:1fr 1fr;margin-bottom:0">
    <div class="us-card">
      <div class="us-card-hdr"><span class="us-card-title">● Live-Startbefehl</span></div>
      <pre id="cliPreview" style="margin:0;white-space:pre-wrap;word-break:break-all;font-size:12px;color:#e6edf3;background:#0d1117;padding:10px;border-radius:6px;border:1px solid #21262d"></pre>
    </div>
    <div class="us-card">
      <div class="us-card-hdr"><span class="us-card-title">● Presets.json (Drag & Drop möglich)</span></div>
      <pre id="presetJsonPreview" style="margin:0;white-space:pre-wrap;word-break:break-all;font-size:12px;color:#8b949e;background:#0d1117;padding:10px;border-radius:6px;border:1px solid #21262d;max-height:130px;overflow:auto"></pre>
    </div>
  </div>
</div>'''

# Bestehenden #tab-presets Block sauber ersetzen
h, n_tab = re.subn(
    r'<div id="tab-presets"[^>]*>.*?(?=<div id="tab-bench")',
    lambda m: new_tab4_html + "\n\n",
    h,
    count=1,
    flags=re.S
)
print("2) Tab 4 neu gestaltet:", n_tab)

# Nicht-lineares Slider-Skript (0..500 = 2k..128k in 2k-Schritten; 500..1000 = 128k..1M in größeren Schritten)
mega_slider_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  const ctxInp = $("pCtx");
  const nglInp = $("pNgl");
  const rngCtx = $("rngCtxMega");
  const rngNgl = $("rngNgl");

  // Position 0..500 -> 2.048 .. 131.072 (128k, feine Schritte)
  // Position 500..750 -> 131.072 (128k) .. 262.144 (256k)
  // Position 750..1000 -> 262.144 (256k) .. 1.048.576 (1M)
  function sliderPosToCtx(pos) {
    pos = Number(pos);
    if (pos <= 500) {
      const raw = 2048 + (pos / 500) * (131072 - 2048);
      return Math.max(2048, Math.round(raw / 2048) * 2048);
    } else if (pos <= 750) {
      const raw = 131072 + ((pos - 500) / 250) * (262144 - 131072);
      return Math.round(raw / 8192) * 8192;
    } else {
      const raw = 262144 + ((pos - 750) / 250) * (1048576 - 262144);
      return Math.round(raw / 32768) * 32768;
    }
  }

  function ctxToSliderPos(ctx) {
    ctx = Math.max(2048, Math.min(1048576, Number(ctx) || 16384));
    if (ctx <= 131072) {
      return Math.round(((ctx - 2048) / (131072 - 2048)) * 500);
    } else if (ctx <= 262144) {
      return Math.round(500 + ((ctx - 131072) / (262144 - 131072)) * 250);
    } else {
      return Math.round(750 + ((ctx - 262144) / (1048576 - 262144)) * 250);
    }
  }

  function formatTokens(v) {
    if (v >= 1048576) return "1M";
    if (v >= 1024) return Math.round(v / 1024) + "k";
    return String(v);
  }

  function updateBadgesAndChips() {
    const c = parseInt(ctxInp?.value, 10) || 16384;
    const l = parseInt(nglInp?.value, 10) || 0;

    if (rngCtx) rngCtx.value = ctxToSliderPos(c);
    if ($("lblCtxTier")) {
      if (c <= 131072) {
        $("lblCtxTier").textContent = `${formatTokens(c)} · Feinbereich (≤128k)`;
        $("lblCtxTier").style.color = "#00d4ff";
      } else {
        $("lblCtxTier").textContent = `${formatTokens(c)} · Ultra-Kontext (>128k)`;
        $("lblCtxTier").style.color = "#d29922";
      }
    }

    if (rngNgl) rngNgl.value = Math.min(99, Math.max(0, l));
    if ($("lblNglMode")) {
      $("lblNglMode").textContent = l >= 99 ? "Alle auf GPU" : (l === 0 ? "Nur CPU" : `${l} Layer GPU`);
    }

    document.querySelectorAll("#ctxQuickChips .us-chip").forEach(btn => {
      btn.classList.toggle("active", parseInt(btn.dataset.ctx, 10) === c);
    });
    document.querySelectorAll("#nglQuickChips .us-chip").forEach(btn => {
      btn.classList.toggle("active", parseInt(btn.dataset.ngl, 10) === l);
    });
  }

  function emitCliRefresh() {
    if (ctxInp) ctxInp.dispatchEvent(new Event("input", { bubbles: true }));
    if (nglInp) nglInp.dispatchEvent(new Event("input", { bubbles: true }));
    updateBadgesAndChips();
  }

  if (rngCtx && ctxInp) {
    rngCtx.oninput = () => {
      ctxInp.value = sliderPosToCtx(rngCtx.value);
      emitCliRefresh();
    };
    ctxInp.addEventListener("input", updateBadgesAndChips);
  }

  if (rngNgl && nglInp) {
    rngNgl.oninput = () => {
      nglInp.value = rngNgl.value;
      emitCliRefresh();
    };
    nglInp.addEventListener("input", updateBadgesAndChips);
  }

  document.querySelectorAll("#ctxQuickChips .us-chip").forEach(btn => {
    btn.onclick = () => {
      ctxInp.value = btn.dataset.ctx;
      emitCliRefresh();
    };
  });

  document.querySelectorAll("#nglQuickChips .us-chip").forEach(btn => {
    btn.onclick = () => {
      nglInp.value = btn.dataset.ngl;
      emitCliRefresh();
    };
  });

  if ($("btnAutoFitVram")) {
    $("btnAutoFitVram").onclick = async () => {
      if (!window.pywebview || !window.pywebview.api || !$("pModel")) return;
      const modPath = $("pModel").value.trim();
      const targetCtx = parseInt(ctxInp?.value, 10) || 0;
      const res = await window.pywebview.api.analyze_model_fit(modPath, targetCtx);
      if (res && res.ok) {
        ctxInp.value = res.ctx;
        nglInp.value = res.layers;
        emitCliRefresh();
        if ($("srvStatusMsg")) {
          $("srvStatusMsg").innerHTML = `<span style="color:#00d4ff">⚡ Smart Auto-Fit (${res.size_gb} GB):</span> ${res.mode}`;
        }
      }
    };
  }

  updateBadgesAndChips();
});
</script>
"""

if "sliderPosToCtx" not in h:
    h = h.replace("</body>", mega_slider_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("3) Neues 2-Spalten-Layout & 1M-Kontext-Regler aktiv – starte app.py...")
