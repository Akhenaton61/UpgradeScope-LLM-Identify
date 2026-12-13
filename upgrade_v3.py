import pathlib, re, py_compile

# ==========================================
# 1. app.py: Bild-Picker (Base64) & CSV-Export ergänzen
# ==========================================
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

v3_backend = '''    def pick_image_base64(self):
        try:
            import base64, pathlib, mimetypes
            fp = ""
            try:
                try:
    import webview
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywebview"])
    import webview

                if webview.windows:
                    res = webview.windows[0].create_file_dialog(
                        webview.OPEN_DIALOG,
                        file_types=("Bilder (*.png;*.jpg;*.jpeg;*.webp)", "Alle Dateien (*.*)")
                    )
                    if res:
                        fp = res[0] if isinstance(res, (list, tuple)) else str(res)
            except Exception:
                pass
            if not fp:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                fp = filedialog.askopenfilename(title="Bild für Vision-Test wählen", filetypes=[("Bilder", "*.png *.jpg *.jpeg *.webp"), ("Alle Dateien", "*.*")])
                root.destroy()
            if not fp:
                return {"ok": False}
            p = pathlib.Path(fp)
            mime = mimetypes.guess_type(str(p))[0] or "image/png"
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return {"ok": True, "name": p.name, "data_url": f"data:{mime};base64,{b64}"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_bench_csv(self, csv_text):
        try:
            import pathlib, time
            out = pathlib.Path.cwd() / f"upgradescope_bench_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            out.write_text(csv_text, encoding="utf-8-sig")
            return {"ok": True, "path": str(out)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def list_llama_builds('''

if "def pick_image_base64" not in app_src and "    def list_llama_builds(" in app_src:
    app_src = app_src.replace("    def list_llama_builds(", v3_backend, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py v3-Methoden OK!")

# ==========================================
# 2. index.html: Auto-Refresh Toggle (Tab 1) + Vision, Stream & Vergleichstabelle (Tab 5)
# ==========================================
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# A) Auto-Refresh Checkbox in Tab 1 neben "Neu scannen"
if "chkAutoHw" not in h:
    h = h.replace(
        '<button class="btn" id="btnHwRefresh">↻ Neu scannen</button>',
        '<label style="display:flex;align-items:center;gap:6px;margin-right:10px;font-size:12px;cursor:pointer"><input type="checkbox" id="chkAutoHw"> Auto (3s)</label><button class="btn" id="btnHwRefresh">↻ Neu scannen</button>',
        1
    )

# B) Tab 5 um Vision-Bild-Auswahl, TTFT-Anzeige & Benchmark-Vergleichstabelle erweitern
t5_v3 = '''<section class="tab" id="t5">
  <div class="grid2">
    <div class="card">
      <h2>Live-Benchmark & Vision-Test (127.0.0.1:8080)</h2>
      <label class="fld">Server-URL</label>
      <input type="text" id="bmUrl" value="http://127.0.0.1:8080/v1/chat/completions" style="width:100%;margin-bottom:10px">
      <label class="fld">Test-Prompt</label>
      <textarea id="bmPrompt" rows="3" style="width:100%;background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:10px;font-family:inherit">Erkläre in 5 prägnanten Stichpunkten, wie Tensor-Split über zwei unterschiedliche GPUs in llama.cpp funktioniert.</textarea>
      <div class="row" style="margin-top:10px;gap:8px;align-items:center">
        <button class="btn" id="btnPickBenchImg">📷 Bild anhängen (Vision)</button>
        <button class="btn" id="btnClearBenchImg" style="display:none">×</button>
        <span id="bmImgLabel" class="muted" style="font-size:12px">Kein Bild (Text-Modus)</span>
      </div>
      <div class="row" style="margin-top:12px;gap:10px;align-items:center">
        <div>
          <label class="fld">Max Tokens</label>
          <input type="number" id="bmMaxTok" value="256" min="16" max="4096" style="width:95px">
        </div>
        <div>
          <label class="fld">Temperatur</label>
          <input type="number" id="bmTemp" value="0.7" min="0" max="2" step="0.1" style="width:85px">
        </div>
        <label style="display:flex;align-items:center;gap:6px;margin-top:18px;font-size:12px;cursor:pointer">
          <input type="checkbox" id="bmStream" checked> Live-Stream
        </label>
        <button class="btn" id="btnRunBench" style="margin-top:18px;border-color:#00d4ff;color:#00d4ff">⚡ Benchmark starten</button>
      </div>
      <div id="bmStatus" class="muted" style="margin-top:8px;font-size:12px">Bereit (Server muss auf Port 8080 laufen).</div>
    </div>
    <div class="card">
      <h2>Telemetrie & Geschwindigkeit</h2>
      <div class="grid3" style="margin-bottom:14px">
        <div><div class="muted">Generation (TG)</div><div class="big" id="bmTgSpeed" style="color:#3fb950">— t/s</div></div>
        <div><div class="muted">Prompt (PP) / TTFT</div><div class="big" id="bmPpSpeed" style="color:#00d4ff">—</div></div>
        <div><div class="muted">Gesamtzeit</div><div class="big" id="bmTotalTime">— s</div></div>
      </div>
      <div id="bmDetails" class="muted" style="font-size:12px">Noch kein Lauf durchgeführt.</div>
    </div>
  </div>
  <div class="card">
    <h2>Modellantwort (Live-Stream)</h2>
    <pre id="bmOutput" style="white-space:pre-wrap;min-height:110px;max-height:260px;overflow-y:auto;margin:0;font-family:inherit;line-height:1.5">—</pre>
  </div>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <h2 style="margin:0">Benchmark-Verlauf & Vergleich</h2>
      <div class="row" style="gap:8px">
        <button class="btn" id="btnClearBenchHist">Liste leeren</button>
        <button class="btn" id="btnExportBenchCsv" style="border-color:#3fb950;color:#3fb950">Als CSV exportieren</button>
      </div>
    </div>
    <div id="bmHistoryWrap" class="muted" style="font-size:12px">Noch keine Benchmark-Läufe aufgezeichnet.</div>
  </div>
</section>'''

h, n_t5 = re.subn(r'<section class="tab" id="t5">.*?</section>', lambda m: t5_v3, h, count=1, flags=re.S)
print("2) Tab 5 v3 ersetzt:", n_t5)

# C) v3 JavaScript anhängen
v3_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  let autoHwTimer = null;
  let attachedImageDataUrl = "";
  let attachedImageName = "";
  const benchHistory = [];

  // 1. Auto-Refresh für Tab 1 (3 Sekunden)
  if ($("chkAutoHw")) {
    $("chkAutoHw").onchange = () => {
      if ($("chkAutoHw").checked) {
        if ($("btnHwRefresh")) $("btnHwRefresh").click();
        autoHwTimer = setInterval(() => {
          if ($("btnHwRefresh")) $("btnHwRefresh").click();
        }, 3000);
      } else if (autoHwTimer) {
        clearInterval(autoHwTimer);
        autoHwTimer = null;
      }
    };
  }

  // 2. Bild für Vision-Test auswählen / entfernen
  if ($("btnPickBenchImg")) {
    $("btnPickBenchImg").onclick = async () => {
      const res = await window.pywebview.api.pick_image_base64();
      if (res && res.ok) {
        attachedImageDataUrl = res.data_url;
        attachedImageName = res.name;
        $("bmImgLabel").innerHTML = `<span style="color:#00d4ff">${res.name}</span>`;
        $("btnClearBenchImg").style.display = "inline-block";
      }
    };
  }
  if ($("btnClearBenchImg")) {
    $("btnClearBenchImg").onclick = () => {
      attachedImageDataUrl = "";
      attachedImageName = "";
      $("bmImgLabel").textContent = "Kein Bild (Text-Modus)";
      $("btnClearBenchImg").style.display = "none";
    };
  }

  // 3. Benchmark-Verlauf rendern & CSV exportieren
  function renderBenchHistory() {
    const wrap = $("bmHistoryWrap");
    if (!wrap) return;
    if (!benchHistory.length) {
      wrap.textContent = "Noch keine Benchmark-Läufe aufgezeichnet.";
      return;
    }
    const rows = benchHistory.map((r, i) => `
      <tr style="border-bottom:1px solid #21262d">
        <td style="padding:6px 4px">${i + 1}</td>
        <td style="padding:6px 4px"><b>${r.model}</b></td>
        <td style="padding:6px 4px">${r.build}</td>
        <td style="padding:6px 4px">${r.split}</td>
@'
import pathlib, re, py_compile

# ==========================================
# 1. app.py: Bild-Picker (Base64) & CSV-Export ergänzen
# ==========================================
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

v3_backend = '''    def pick_image_base64(self):
        try:
            import base64, pathlib, mimetypes
            fp = ""
            try:
                import webview
                if webview.windows:
                    res = webview.windows[0].create_file_dialog(
                        webview.OPEN_DIALOG,
                        file_types=("Bilder (*.png;*.jpg;*.jpeg;*.webp)", "Alle Dateien (*.*)")
                    )
                    if res:
                        fp = res[0] if isinstance(res, (list, tuple)) else str(res)
            except Exception:
                pass
            if not fp:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                fp = filedialog.askopenfilename(title="Bild für Vision-Test wählen", filetypes=[("Bilder", "*.png *.jpg *.jpeg *.webp"), ("Alle Dateien", "*.*")])
                root.destroy()
            if not fp:
                return {"ok": False}
            p = pathlib.Path(fp)
            mime = mimetypes.guess_type(str(p))[0] or "image/png"
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return {"ok": True, "name": p.name, "data_url": f"data:{mime};base64,{b64}"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_bench_csv(self, csv_text):
        try:
            import pathlib, time
            out = pathlib.Path.cwd() / f"upgradescope_bench_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            out.write_text(csv_text, encoding="utf-8-sig")
            return {"ok": True, "path": str(out)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def list_llama_builds('''

if "def pick_image_base64" not in app_src and "    def list_llama_builds(" in app_src:
    app_src = app_src.replace("    def list_llama_builds(", v3_backend, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py v3-Methoden OK!")

# ==========================================
# 2. index.html: Auto-Refresh Toggle (Tab 1) + Vision, Stream & Vergleichstabelle (Tab 5)
# ==========================================
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# A) Auto-Refresh Checkbox in Tab 1 neben "Neu scannen"
if "chkAutoHw" not in h:
    h = h.replace(
        '<button class="btn" id="btnHwRefresh">↻ Neu scannen</button>',
        '<label style="display:flex;align-items:center;gap:6px;margin-right:10px;font-size:12px;cursor:pointer"><input type="checkbox" id="chkAutoHw"> Auto (3s)</label><button class="btn" id="btnHwRefresh">↻ Neu scannen</button>',
        1
    )

# B) Tab 5 um Vision-Bild-Auswahl, TTFT-Anzeige & Benchmark-Vergleichstabelle erweitern
t5_v3 = '''<section class="tab" id="t5">
  <div class="grid2">
    <div class="card">
      <h2>Live-Benchmark & Vision-Test (127.0.0.1:8080)</h2>
      <label class="fld">Server-URL</label>
      <input type="text" id="bmUrl" value="http://127.0.0.1:8080/v1/chat/completions" style="width:100%;margin-bottom:10px">
      <label class="fld">Test-Prompt</label>
      <textarea id="bmPrompt" rows="3" style="width:100%;background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:8px;padding:10px;font-family:inherit">Erkläre in 5 prägnanten Stichpunkten, wie Tensor-Split über zwei unterschiedliche GPUs in llama.cpp funktioniert.</textarea>
      <div class="row" style="margin-top:10px;gap:8px;align-items:center">
        <button class="btn" id="btnPickBenchImg">📷 Bild anhängen (Vision)</button>
        <button class="btn" id="btnClearBenchImg" style="display:none">×</button>
        <span id="bmImgLabel" class="muted" style="font-size:12px">Kein Bild (Text-Modus)</span>
      </div>
      <div class="row" style="margin-top:12px;gap:10px;align-items:center">
        <div>
          <label class="fld">Max Tokens</label>
          <input type="number" id="bmMaxTok" value="256" min="16" max="4096" style="width:95px">
        </div>
        <div>
          <label class="fld">Temperatur</label>
          <input type="number" id="bmTemp" value="0.7" min="0" max="2" step="0.1" style="width:85px">
        </div>
        <label style="display:flex;align-items:center;gap:6px;margin-top:18px;font-size:12px;cursor:pointer">
          <input type="checkbox" id="bmStream" checked> Live-Stream
        </label>
        <button class="btn" id="btnRunBench" style="margin-top:18px;border-color:#00d4ff;color:#00d4ff">⚡ Benchmark starten</button>
      </div>
      <div id="bmStatus" class="muted" style="margin-top:8px;font-size:12px">Bereit (Server muss auf Port 8080 laufen).</div>
    </div>
    <div class="card">
      <h2>Telemetrie & Geschwindigkeit</h2>
      <div class="grid3" style="margin-bottom:14px">
        <div><div class="muted">Generation (TG)</div><div class="big" id="bmTgSpeed" style="color:#3fb950">— t/s</div></div>
        <div><div class="muted">Prompt (PP) / TTFT</div><div class="big" id="bmPpSpeed" style="color:#00d4ff">—</div></div>
        <div><div class="muted">Gesamtzeit</div><div class="big" id="bmTotalTime">— s</div></div>
      </div>
      <div id="bmDetails" class="muted" style="font-size:12px">Noch kein Lauf durchgeführt.</div>
    </div>
  </div>
  <div class="card">
    <h2>Modellantwort (Live-Stream)</h2>
    <pre id="bmOutput" style="white-space:pre-wrap;min-height:110px;max-height:260px;overflow-y:auto;margin:0;font-family:inherit;line-height:1.5">—</pre>
  </div>
  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
      <h2 style="margin:0">Benchmark-Verlauf & Vergleich</h2>
      <div class="row" style="gap:8px">
        <button class="btn" id="btnClearBenchHist">Liste leeren</button>
        <button class="btn" id="btnExportBenchCsv" style="border-color:#3fb950;color:#3fb950">Als CSV exportieren</button>
      </div>
    </div>
    <div id="bmHistoryWrap" class="muted" style="font-size:12px">Noch keine Benchmark-Läufe aufgezeichnet.</div>
  </div>
</section>'''

h, n_t5 = re.subn(r'<section class="tab" id="t5">.*?</section>', lambda m: t5_v3, h, count=1, flags=re.S)
print("2) Tab 5 v3 ersetzt:", n_t5)

# C) v3 JavaScript anhängen
v3_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  let autoHwTimer = null;
  let attachedImageDataUrl = "";
  let attachedImageName = "";
  const benchHistory = [];

  // 1. Auto-Refresh für Tab 1 (3 Sekunden)
  if ($("chkAutoHw")) {
    $("chkAutoHw").onchange = () => {
      if ($("chkAutoHw").checked) {
        if ($("btnHwRefresh")) $("btnHwRefresh").click();
        autoHwTimer = setInterval(() => {
          if ($("btnHwRefresh")) $("btnHwRefresh").click();
        }, 3000);
      } else if (autoHwTimer) {
        clearInterval(autoHwTimer);
        autoHwTimer = null;
      }
    };
  }

  // 2. Bild für Vision-Test auswählen / entfernen
  if ($("btnPickBenchImg")) {
    $("btnPickBenchImg").onclick = async () => {
      const res = await window.pywebview.api.pick_image_base64();
      if (res && res.ok) {
        attachedImageDataUrl = res.data_url;
        attachedImageName = res.name;
        $("bmImgLabel").innerHTML = `<span style="color:#00d4ff">${res.name}</span>`;
        $("btnClearBenchImg").style.display = "inline-block";
      }
    };
  }
  if ($("btnClearBenchImg")) {
    $("btnClearBenchImg").onclick = () => {
      attachedImageDataUrl = "";
      attachedImageName = "";
      $("bmImgLabel").textContent = "Kein Bild (Text-Modus)";
      $("btnClearBenchImg").style.display = "none";
    };
  }

  // 3. Benchmark-Verlauf rendern & CSV exportieren
  function renderBenchHistory() {
    const wrap = $("bmHistoryWrap");
    if (!wrap) return;
    if (!benchHistory.length) {
      wrap.textContent = "Noch keine Benchmark-Läufe aufgezeichnet.";
      return;
    }
    const rows = benchHistory.map((r, i) => `
      <tr style="border-bottom:1px solid #21262d">
        <td style="padding:6px 4px">${i + 1}</td>
        <td style="padding:6px 4px"><b>${r.model}</b></td>
        <td style="padding:6px 4px">${r.build}</td>
        <td style="padding:6px 4px">${r.split}</td>
        <td style="padding:6px 4px;color:#00d4ff">${r.pp}</td>
        <td style="padding:6px 4px;color:#3fb950"><b>${r.tg}</b></td>
        <td style="padding:6px 4px">${r.time}</td>
      </tr>`).join("");
    wrap.innerHTML = `<table style="width:100%;border-collapse:collapse;text-align:left">
      <thead><tr style="border-bottom:1px solid #30363d;color:#8b949e">
        <th style="padding:6px 4px">#</th><th>Modell</th><th>Build</th><th>Split</th><th>PP / TTFT</th><th>TG Speed</th><th>Zeit</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
  }

  if ($("btnClearBenchHist")) {
    $("btnClearBenchHist").onclick = () => { benchHistory.length = 0; renderBenchHistory(); };
  }
  if ($("btnExportBenchCsv")) {
    $("btnExportBenchCsv").onclick = async () => {
      if (!benchHistory.length) return;
      const header = "Nr;Modell;Build;TensorSplit;PP_TTFT;TG_Speed;Gesamtzeit\\n";
      const csv = header + benchHistory.map((r, i) => `${i + 1};"${r.model}";"${r.build}";"${r.split}";"${r.pp}";"${r.tg}";"${r.time}"`).join("\\n");
      const res = await window.pywebview.api.export_bench_csv(csv);
      if (res && res.ok) {
        $("bmStatus").innerHTML = `<span style="color:#3fb950">CSV gespeichert:</span> ${res.path}`;
      }
    };
  }

  // 4. Live-Streaming + Non-Stream Benchmark überschreiben
  if ($("btnRunBench")) {
    $("btnRunBench").onclick = async () => {
      const url = $("bmUrl").value.trim();
      const prompt = $("bmPrompt").value.trim();
      const maxTokens = parseInt($("bmMaxTok").value, 10) || 256;
      const temp = parseFloat($("bmTemp").value) || 0.7;
      const useStream = $("bmStream") ? $("bmStream").checked : true;

      const userContent = attachedImageDataUrl
        ? [{ type: "text", text: prompt }, { type: "image_url", image_url: { url: attachedImageDataUrl } }]
        : prompt;

      $("bmStatus").textContent = attachedImageDataUrl ? `Sende Vision-Request (${attachedImageName})...` : "Sende Request an llama-server...";
      $("bmOutput").textContent = "";
      $("bmTgSpeed").textContent = "...";
      $("bmPpSpeed").textContent = "...";

      const t0 = performance.now();
      let ttftMs = null;
      let fullText = "";
      let chunkCount = 0;
      let finalTimings = null;
      let finalUsage = null;

      try {
        const resp = await fetch(url, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            model: "local",
            messages: [{ role: "user", content: userContent }],
            max_tokens: maxTokens,
            temperature: temp,
            stream: useStream
          })
        });

        if (useStream && resp.body) {
          const reader = resp.body.getReader();
          const decoder = new TextDecoder("utf-8");
          let buf = "";
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;
            buf += decoder.decode(value, { stream: true });
            const lines = buf.split("\\n");
            buf = lines.pop();
            for (const line of lines) {
              const trimmed = line.trim();
              if (!trimmed.startsWith("data:")) continue;
              const payload = trimmed.slice(5).trim();
              if (payload === "[DONE]") continue;
              try {
                const j = JSON.parse(payload);
                const delta = j.choices?.[0]?.delta?.content || "";
                if (delta) {
                  if (ttftMs === null) ttftMs = performance.now() - t0;
                  fullText += delta;
                  chunkCount++;
                  $("bmOutput").textContent = fullText;
                  const genSec = Math.max(0.05, (performance.now() - t0 - ttftMs) / 1000);
                  $("bmTgSpeed").textContent = (chunkCount / genSec).toFixed(2) + " t/s";
                }
                if (j.timings) finalTimings = j.timings;
                if (j.usage) finalUsage = j.usage;
              } catch (e) {}
            }
          }
        } else {
          const data = await resp.json();
          fullText = data.choices?.[0]?.message?.content || JSON.stringify(data, null, 2);
          $("bmOutput").textContent = fullText;
          finalTimings = data.timings || null;
          finalUsage = data.usage || null;
        }

        const totalSec = (performance.now() - t0) / 1000;
        $("bmTotalTime").textContent = totalSec.toFixed(2) + " s";

        const tgVal = finalTimings?.predicted_per_second
          || (finalUsage?.completion_tokens ? (finalUsage.completion_tokens / Math.max(0.05, totalSec - (ttftMs || 0) / 1000)) : (chunkCount / Math.max(0.05, totalSec - (ttftMs || 0) / 1000)));
        const ppText = finalTimings?.prompt_per_second
          ? `${finalTimings.prompt_per_second.toFixed(1)} t/s`
          : (ttftMs !== null ? `TTFT ${(ttftMs / 1000).toFixed(2)} s` : "—");
        const tgText = tgVal ? `${tgVal.toFixed(2)} t/s` : "— t/s";

        $("bmTgSpeed").textContent = tgText;
        $("bmPpSpeed").textContent = ppText;
        $("bmDetails").textContent = `Modus: ${attachedImageName ? 'Vision (' + attachedImageName + ')' : 'Text'} | Tokens: ${finalUsage?.completion_tokens || chunkCount}${ttftMs !== null ? ` | TTFT: ${(ttftMs / 1000).toFixed(2)} s` : ''}`;
        $("bmStatus").innerHTML = `<span style="color:#3fb950">Benchmark abgeschlossen!</span>`;

        const modName = ($("pModel")?.value || "unbekannt").split(/[\\\\/]/).pop();
        const buildName = $("pBuildSelect")?.selectedOptions?.[0]?.textContent || "default";
        const splitVal = $("pSplit")?.value || "—";
        benchHistory.unshift({ model: modName, build: buildName, split: splitVal, pp: ppText, tg: tgText, time: totalSec.toFixed(2) + " s" });
        renderBenchHistory();
      } catch (e) {
        $("bmStatus").innerHTML = `<span style="color:#f85149">Verbindungsfehler:</span> Läuft llama-server auf Port 8080? (${e})`;
        $("bmTgSpeed").textContent = "— t/s";
        $("bmPpSpeed").textContent = "— t/s";
      }
    };
  }
});
</script>
"""

if "pick_image_base64" not in h:
    h = h.replace("</body>", v3_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("3) UpgradeScope LLM Identify v3 bereit! Starte app.py...")
