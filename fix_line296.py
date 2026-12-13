import pathlib, re, py_compile

# 1. Doppelten Funktionskopf in app.py reparieren
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")
app_src = re.sub(r"def pick_gguf_file\(\s*def pick_gguf_file\(", "def pick_gguf_file(", app_src)
p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py erfolgreich kompiliert!")

# 2. index.html um Tab 5, Vulkan-Check, Build-Switcher & --mmproj erweitern
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# A) Nav-Button für Tab 5
if 'data-tab="t5"' not in h:
    h = re.sub(
        r'(<button[^>]*data-tab="t4"[^>]*>.*?</button>)',
        lambda m: m.group(1) + '<button data-tab="t5">Benchmark & Test</button>',
        h,
        count=1,
        flags=re.S
    )

# B) Vulkan-Device-Karte ans Ende von Tab 1 (#t1)
if "btnCheckVulkan" not in h:
    vulkan_card = '''  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <h2 style="margin:0">Vulkan-Gerätereihenfolge (llama.cpp --list-devices)</h2>
      <button class="btn" id="btnCheckVulkan">Vulkan-Index prüfen</button>
    </div>
    <div id="vulkanDevOut" class="muted" style="font-family:monospace;font-size:12px">Klicke auf „Vulkan-Index prüfen“, um Device 0 vs. Device 1 für --tensor-split zu prüfen.</div>
  </div>
</section>'''
    h = re.sub(
        r'(<section[^>]*id="t1"[^>]*>.*?)</section>',
        lambda m: m.group(1) + vulkan_card,
        h,
        count=1,
        flags=re.S
    )

# C) Build-Auswahl & --mmproj in Tab 4 (#t4)
if "pBuildSelect" not in h:
    build_mmproj_row = '''<div class="row" style="margin-top:12px;gap:12px;align-items:flex-end">
  <div style="flex:1">
    <label class="fld">llama.cpp Vulkan-Build</label>
    <select id="pBuildSelect" style="width:100%"></select>
  </div>
  <div style="flex:2">
    <label class="fld">Vision / Multimodal Projektor (--mmproj, optional)</label>
    <div class="row" style="gap:8px">
      <input type="text" id="pMmproj" placeholder="Optional: D:\\Ollama Modelle\\mmproj-....gguf" style="flex:1">
      <button class="btn" id="btnPickMmproj">Wählen...</button>
      <button class="btn" id="btnClearMmproj" title="Leeren">×</button>
    </div>
  </div>
</div>
'''
    h = re.sub(
        r'(<div[^>]*class="row"[^>]*>\s*(?:<label[^>]*>\s*)?<input[^>]*id="pFa")',
        lambda m: build_mmproj_row + m.group(1),
        h,
        count=1,
        flags=re.S
    )

# D) Tab 5 Sektion direkt nach Tab 4 (#t4)
if 'id="t5"' not in h:
    t5_section = '''
<section class="tab" id="t5">
  <div class="grid2">
    <div class="card">
      <h2>Live-Benchmark & API-Test (127.0.0.1:8080)</h2>
      <label class="fld">Server-URL</label>
      <input type="text" id="bmUrl" value="http://127.0.0.1:8080/v1/chat/completions" style="width:100%;margin-bottom:10px">
      <label class="fld">Test-Prompt</label>
      <textarea id="bmPrompt" rows="4" style="width:100%;background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:10px;font-family:inherit">Erkläre in 5 prägnanten Stichpunkten, wie Tensor-Split über zwei unterschiedliche GPUs in llama.cpp funktioniert.</textarea>
      <div class="row" style="margin-top:12px;gap:10px;align-items:center">
        <div>
          <label class="fld">Max Tokens</label>
          <input type="number" id="bmMaxTok" value="256" min="16" max="4096" style="width:100px">
        </div>
        <div>
          <label class="fld">Temperatur</label>
          <input type="number" id="bmTemp" value="0.7" min="0" max="2" step="0.1" style="width:90px">
        </div>
        <button class="btn" id="btnRunBench" style="margin-top:18px;border-color:#00d4ff;color:#00d4ff">⚡ Benchmark starten</button>
      </div>
      <div id="bmStatus" class="muted" style="margin-top:8px;font-size:12px">Bereit (Server muss auf Port 8080 laufen).</div>
    </div>
    <div class="card">
      <h2>Telemetrie & Geschwindigkeit</h2>
      <div class="grid3" style="margin-bottom:14px">
        <div><div class="muted">Generation (TG)</div><div class="big" id="bmTgSpeed" style="color:#3fb950">— t/s</div></div>
        <div><div class="muted">Prompt (PP)</div><div class="big" id="bmPpSpeed" style="color:#00d4ff">— t/s</div></div>
        <div><div class="muted">Gesamtzeit</div><div class="big" id="bmTotalTime">— s</div></div>
      </div>
      <div id="bmDetails" class="muted" style="font-size:12px">Noch kein Lauf durchgeführt.</div>
    </div>
  </div>
  <div class="card">
    <h2>Modellantwort (Live-Stream)</h2>
    <pre id="bmOutput" style="white-space:pre-wrap;min-height:140px;max-height:360px;overflow-y:auto;margin:0;font-family:inherit;line-height:1.5">—</pre>
  </div>
</section>'''
    h = re.sub(
        r'(<section[^>]*id="t4"[^>]*>.*?</section>)',
        lambda m: m.group(1) + t5_section,
        h,
        count=1,
        flags=re.S
    )

# E) JavaScript vor </body> einfügen
pro_v2_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  function syncCliWithMmproj() {
    if (!$("cliOut") || !$("presetOut")) return;
    const m = $("pModel").value.trim();
    const s = $("pSplit").value.trim();
    const c = Number($("pCtx").value) || 32768;
    const g = Number($("pNgl").value) || 99;
    const fa = $("pFa") && $("pFa").checked;
    const mm = $("pMmproj") ? $("pMmproj").value.trim() : "";
    const mmFlag = mm ? ` --mmproj "${mm}"` : "";
    $("cliOut").textContent = `llama-server -m "${m}"${mmFlag} -c ${c} -ngl ${g} --tensor-split ${s}${fa ? " -fa" : ""} --host 127.0.0.1 --port 8080`;
    const obj = { model: m, ctx_size: c, n_gpu_layers: g, tensor_split: s, flash_attn: !!fa };
    if (mm) obj.mmproj = mm;
    $("presetOut").textContent = JSON.stringify(obj, null, 2);
  }

  ["pModel", "pSplit", "pCtx", "pNgl", "pFa", "pMmproj"].forEach(id => {
    if ($(id)) {
      $(id).addEventListener("input", syncCliWithMmproj);
      $(id).addEventListener("change", syncCliWithMmproj);
    }
  });

  if ($("btnPickMmproj")) {
    $("btnPickMmproj").onclick = async () => {
      const res = await window.pywebview.api.pick_gguf_file();
      const fp = typeof res === "string" ? res : Array.isArray(res) ? res[0] : "";
      if (fp && $("pMmproj")) {
        $("pMmproj").value = fp;
        syncCliWithMmproj();
      }
    };
  }
  if ($("btnClearMmproj")) {
    $("btnClearMmproj").onclick = () => {
      if ($("pMmproj")) { $("pMmproj").value = ""; syncCliWithMmproj(); }
    };
  }

  async function loadBuilds() {
    if (!window.pywebview || !window.pywebview.api || !$("pBuildSelect")) return;
    try {
      const builds = await window.pywebview.api.list_llama_builds();
      $("pBuildSelect").innerHTML = builds.map(b => `<option value="${b.path.replace(/"/g, '"')}">${b.label}</option>`).join("");
    } catch (e) {}
  }

  if ($("btnStartSrv")) {
    $("btnStartSrv").onclick = async () => {
      syncCliWithMmproj();
      const cmd = $("cliOut").textContent;
      const exe = $("pBuildSelect") ? $("pBuildSelect").value : "";
      $("srvStatusMsg").textContent = "Starte llama-server...";
      const res = await window.pywebview.api.start_llama_server(cmd, exe);
      $("srvStatusMsg").innerHTML = res && res.ok
        ? `<span style="color:#3fb950">Gestartet über:</span> ${res.exe}`
        : `<span style="color:#f85149">Fehler:</span> ${res && res.error}`;
    };
  }

  if ($("btnExportBat")) {
    $("btnExportBat").onclick = async () => {
      syncCliWithMmproj();
      const cmd = $("cliOut").textContent;
      const mod = $("pModel").value.trim();
      const exe = $("pBuildSelect") ? $("pBuildSelect").value : "";
      const res = await window.pywebview.api.export_bat_file(cmd, mod, exe);
      $("srvStatusMsg").innerHTML = res && res.ok
        ? `<span style="color:#3fb950">Start-Datei gespeichert:</span> ${res.path}`
        : `<span style="color:#f85149">Fehler:</span> ${res && res.error}`;
    };
  }

  if ($("btnCheckVulkan")) {
    $("btnCheckVulkan").onclick = async () => {
      $("vulkanDevOut").textContent = "Lese Vulkan-Geräte aus llama-server.exe...";
      const exe = $("pBuildSelect") ? $("pBuildSelect").value : "";
      const res = await window.pywebview.api.check_vulkan_devices(exe);
      if (res && res.ok) {
        $("vulkanDevOut").innerHTML = res.lines.map(l => `<div>${l}</div>`).join("");
      } else {
        $("vulkanDevOut").textContent = "Fehler: " + (res && res.error);
      }
    };
  }

  if ($("btnRunBench")) {
    $("btnRunBench").onclick = async () => {
      const url = $("bmUrl").value.trim();
      const prompt = $("bmPrompt").value.trim();
      const maxTokens = parseInt($("bmMaxTok").value, 10) || 256;
      const temp = parseFloat($("bmTemp").value) || 0.7;

      $("bmStatus").textContent = "Sende Request an llama-server...";
      $("bmOutput").textContent = "";
      $("bmTgSpeed").textContent = "...";
      $("bmPpSpeed").textContent = "...";
      const t0 = performance.now();

      try {
        const resp = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            model: "local",
            messages: [{ role: "user", content: prompt }],
            max_tokens: maxTokens,
            temperature: temp,
            stream: false
          })
        });
        const data = await resp.json();
        const elapsedSec = (performance.now() - t0) / 1000;
        const text = data.choices?.[0]?.message?.content || JSON.stringify(data, null, 2);
        $("bmOutput").textContent = text;
        $("bmTotalTime").textContent = elapsedSec.toFixed(2) + " s";

        const timings = data.timings || {};
        const usage = data.usage || {};
        const tg = timings.predicted_per_second || (usage.completion_tokens ? (usage.completion_tokens / elapsedSec) : 0);
        const pp = timings.prompt_per_second || 0;

        $("bmTgSpeed").textContent = tg ? tg.toFixed(2) + " t/s" : "— t/s";
        $("bmPpSpeed").textContent = pp ? pp.toFixed(1) + " t/s" : "— t/s";
        $("bmDetails").textContent = `Prompt-Tokens: ${usage.prompt_tokens || timings.prompt_n || '?'} | Generierte Tokens: ${usage.completion_tokens || timings.predicted_n || '?'}`;
        $("bmStatus").innerHTML = `<span style="color:#3fb950">Benchmark abgeschlossen!</span>`;
      } catch (e) {
        $("bmStatus").innerHTML = `<span style="color:#f85149">Verbindungsfehler:</span> Läuft llama-server auf Port 8080? (${e})`;
        $("bmTgSpeed").textContent = "— t/s";
        $("bmPpSpeed").textContent = "— t/s";
      }
    };
  }

  if (window.pywebview && window.pywebview.api) loadBuilds();
  else window.addEventListener("pywebviewready", loadBuilds);
});
</script>
"""

if "syncCliWithMmproj" not in h:
    h = h.replace("</body>", pro_v2_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("2) index.html fertig gepatcht! Starte app.py...")
