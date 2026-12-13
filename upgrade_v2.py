import pathlib, re, py_compile

# ==========================================
# 1. app.py erweitern (Builds, Vulkan-Devices, Server-Start mit gewähltem Build)
# ==========================================
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

new_backend_methods = '''    def list_llama_builds(self):
        import pathlib
        builds = []
        base = pathlib.Path(r"D:\\Ollama Modelle")
        if base.exists():
            for exe in sorted(base.rglob("llama-server.exe"), reverse=True):
                builds.append({"label": exe.parent.name, "path": str(exe)})
        if not builds:
            builds.append({"label": "System PATH (llama-server.exe)", "path": "llama-server.exe"})
        return builds

    def check_vulkan_devices(self, exe_path=""):
        try:
            import pathlib
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                builds = self.list_llama_builds()
                exe = builds[0]["path"]
            out, err, rc = _laufe([exe, "--list-devices"], timeout=12)
            raw = (out + "\\n" + err).strip()
            lines = [l.strip() for l in raw.splitlines() if "Vulkan" in l or "ggml_vulkan" in l or "Device" in l or "Radeon" in l or "GeForce" in l or "NVIDIA" in l or "AMD" in l]
            return {"ok": True, "lines": lines if lines else raw.splitlines()[-10:]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def start_llama_server(self, cli_cmd, exe_path=""):
        try:
            import subprocess, pathlib
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                builds = self.list_llama_builds()
                exe = builds[0]["path"]
            cmd = cli_cmd.strip()
            if cmd.startswith("llama-server"):
                cmd = f'"{exe}"' + cmd[len("llama-server"):]
            subprocess.Popen(f'start "UpgradeScope llama-server" cmd /k {cmd}', shell=True)
            return {"ok": True, "exe": exe}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def stop_llama_server(self):
        try:
            import subprocess
            subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_bat_file(self, cli_cmd, model_path="", exe_path=""):
        try:
            import pathlib
            stem = pathlib.Path(model_path).stem if model_path else "start_llm"
            safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in stem)
            bat_path = pathlib.Path.cwd() / f"run_{safe}.bat"
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                builds = self.list_llama_builds()
                exe = builds[0]["path"]
            cmd = cli_cmd.strip()
            if cmd.startswith("llama-server"):
                cmd = f'"{exe}"' + cmd[len("llama-server"):]
            bat_path.write_text(f"@echo off\\ntitle UpgradeScope - {stem}\\n{cmd}\\npause\\n", encoding="utf-8")
            return {"ok": True, "path": str(bat_path)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pick_gguf_file('''

# Alte start_llama_server .. pick_gguf_file ersetzen
app_src = re.sub(
    r'    def start_llama_server\(self.*?(?=    def pick_gguf_file\()',
    new_backend_methods,
    app_src,
    count=1,
    flags=re.S
)
p_app.write_text(app_src, "utf-8")

# ==========================================
# 2. index.html erweitern (Vulkan-Devices, Build-Selector, --mmproj, Tab 5 Benchmark)
# ==========================================
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# A) Nav-Tab 5 hinzufügen
if 'data-tab="t5"' not in h:
    h = h.replace(
        '<button data-tab="t4">Verlauf & Presets</button>',
        '<button data-tab="t4">Verlauf & Presets</button><button data-tab="t5">Benchmark & Test</button>',
        1
    )

# B) Vulkan-Device-Check-Karte in Tab 1 ergänzen
vulkan_card_html = '''  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <h2 style="margin:0">Vulkan-Gerätereihenfolge (llama.cpp --list-devices)</h2>
      <button class="btn" id="btnCheckVulkan">Vulkan-Index prüfen</button>
    </div>
    <div id="vulkanDevOut" class="muted" style="font-family:monospace;font-size:12px">Klicke auf „Vulkan-Index prüfen“, um Device 0 vs. Device 1 für --tensor-split zu verifizieren.</div>
  </div>
</section>'''

if "btnCheckVulkan" not in h:
    h = re.sub(r'</section>(\s*<!--|\s*<section class="tab" id="t2")', vulkan_card_html + r'\1', h, count=1)

# C) Build-Auswahl & --mmproj in Tab 4 ergänzen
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
</div>'''
    h = h.replace('<div class="row" style="margin-top:12px">\n      <label style="display:flex', build_mmproj_row + '\n<div class="row" style="margin-top:12px">\n      <label style="display:flex', 1)

# D) Tab 5 Sektion (Benchmark & Live-Chat) vor </body> einfügen
t5_section = '''<section class="tab" id="t5">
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

if 'id="t5"' not in h:
    h = h.replace('<script>', t5_section + '\n<script>', 1)

# E) JavaScript für Build-Switcher, --mmproj, Vulkan-Devices und Tab 5 Benchmark anhängen
pro_v2_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  // 1. CLI-Update um --mmproj erweitern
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

  // 2. Builds laden & Server-Start mit gewähltem Build verdrahten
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

  // 3. Vulkan Device-Index prüfen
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

  // 4. Tab 5: Live-Benchmark gegen lokalen llama-server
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

if "btnRunBench" in h and "check_vulkan_devices" not in h:
    h = h.replace("</body>", pro_v2_js + "\n</body>")

p_html.write_text(h, "utf-8")
py_compile.compile("app.py", doraise=True)
print("UpgradeScope LLM Identify v2 (Build-Switcher, --mmproj, Vulkan-Check & Live-Benchmark) fertig!")
