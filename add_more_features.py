import pathlib, py_compile, subprocess

# 1. Laufende app.py-Prozesse beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_app = pathlib.Path("app.py")
p_html = pathlib.Path("index.html")
app_src = p_app.read_text("utf-8")
html_src = p_html.read_text("utf-8")

# 2. Backend-Helper in app.py: GPU-VRAM/Temp-Snapshot für Benchmarks bereitstellen
snapshot_py = '''    def get_bench_gpu_snapshot(self):
        import subprocess, json
        snap = {"gpus": []}
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
                text=True, stderr=subprocess.DEVNULL, timeout=3
            )
            for line in out.strip().splitlines():
                parts = [x.strip() for x in line.split(",")]
                if len(parts) >= 4:
                    snap["gpus"].append({
                        "name": parts[0],
                        "vram_used_mb": parts[1],
                        "vram_total_mb": parts[2],
                        "temp_c": parts[3],
                        "power_w": parts[4] if len(parts) > 4 else "—"
                    })
        except Exception:
            pass
        try:
            ps_cmd = "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"
            raw = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, stderr=subprocess.DEVNULL, timeout=4)
            items = json.loads(raw) if raw.strip() else []
            if isinstance(items, dict):
                items = [items]
            for it in items:
                nm = (it.get("Name") or "").strip()
                if nm and not any(nm.lower() in g["name"].lower() for g in snap["gpus"]):
                    ram_mb = round((it.get("AdapterRAM") or 0) / (1024 * 1024))
                    snap["gpus"].append({
                        "name": nm,
                        "vram_used_mb": "—",
                        "vram_total_mb": str(ram_mb) if ram_mb > 0 else "—",
                        "temp_c": "—",
                        "power_w": "—"
                    })
        except Exception:
            pass
        return snap

    def list_llama_builds('''

if "def get_bench_gpu_snapshot" not in app_src and "    def list_llama_builds(" in app_src:
    app_src = app_src.replace("    def list_llama_builds(", snapshot_py, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py GPU-Snapshot-Helper ergänzt!")

# 3. Frontend in index.html: Multi-Run (x3), Prompt-Presets, Reasoning-Formatierung & Best-Run-Highlight
extra_bench_ui = """
<style>
  .us-mini-btn { background:#161b22; border:1px solid #30363d; color:#c9d1d9; border-radius:6px; padding:4px 9px; font-size:11px; cursor:pointer; transition:.15s; }
  .us-mini-btn:hover { border-color:#00d4ff; color:#fff; background:#1c2430; }
  .us-best-row { background:rgba(63,185,80,.10) !important; }
  .us-pill-best { background:rgba(63,185,80,.2); color:#3fb950; border:1px solid rgba(63,185,80,.4); border-radius:999px; padding:1px 7px; font-size:10px; font-weight:700; margin-left:6px; }
  .us-reasoning-box { background:#0d1117; border-left:3px solid #d29922; padding:8px 10px; margin-bottom:10px; border-radius:4px; color:#c9d1d9; font-size:12px; white-space:pre-wrap; }
  .us-answer-box { color:#e6edf3; font-size:13px; white-space:pre-wrap; line-height:1.5; }
</style>

<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  const benchBtn = $("btnRunBench");
  const outBox = $("bmOutput");
  const histWrap = $("bmHistoryWrap");
  if (!benchBtn || !outBox) return;

  // 1. Prompt-Vorlagen & Multi-Run (1x / 3x) direkt über dem Benchmark-Button einfügen
  if (!$("usBenchExtras")) {
    const extras = document.createElement("div");
    extras.id = "usBenchExtras";
    extras.style.cssText = "margin-top:8px;padding-top:8px;border-top:1px solid #21262d;display:flex;flex-direction:column;gap:8px";
    extras.innerHTML = `
      <div style="display:flex;flex-wrap:wrap;gap:5px;align-items:center">
        <span style="font-size:11px;color:#8b949e;margin-right:2px">Vorlagen:</span>
        <button type="button" class="us-mini-btn" data-prompt="Erkläre in 5 präzisen Stichpunkten, wie Tensor-Split über zwei unterschiedliche GPUs in llama.cpp funktioniert.">5-Punkte Split</button>
        <button type="button" class="us-mini-btn" data-prompt="Schreibe eine saubere Python-Funktion mit Type-Hints, die GGUF-Dateigrößen analysiert und einen optimalen Tensor-Split für 16 GB AMD + 11 GB NVIDIA berechnet.">Python Code</button>
        <button type="button" class="us-mini-btn" data-prompt="Löse schrittweise: Ein Server verarbeitet 128 Anfragen pro Minute. Nach einem GPU-Upgrade steigt der Durchsatz um 45%, aber 12% der Anfragen brauchen doppelte Zeit. Wie viele Anfragen pro Minute schaffen die Normal- und Langsam-Anfragen?">Logik / Mathe</button>
        <button type="button" class="us-mini-btn" data-prompt="Beschreibe kurz und präzise, was auf diesem Bild zu sehen ist, inklusive Farben, Text und auffälligen Details.">Vision-Check</button>
      </div>
      <div style="display:flex;flex-wrap:wrap;gap:6px;align-items:center">
        <span style="font-size:11px;color:#8b949e">Durchläufe:</span>
        <select id="usRunCount" style="background:#0d1117;color:#e6edf3;border:1px solid #30363d;border-radius:6px;padding:4px 8px;font-size:12px">
          <option value="1" selected>1x Lauf (Standard)</option>
          <option value="3">3x Lauf (Cold + 2x Warmup)</option>
        </select>
        <button type="button" class="us-mini-btn" id="usBtnGpuSnap" title="Aktuelle GPU-VRAM- & Temperaturwerte abrufen">📊 GPU-Status</button>
        <span id="usGpuSnapLbl" style="font-size:11px;color:#8b949e"></span>
      </div>
    `;
    benchBtn.parentElement.appendChild(extras);

    extras.querySelectorAll("[data-prompt]").forEach(b => {
      b.onclick = () => {
        if ($("bmPrompt")) {
          $("bmPrompt").value = b.dataset.prompt;
          $("bmPrompt").dispatchEvent(new Event("input", { bubbles: true }));
        }
      };
    });

    if ($("usBtnGpuSnap")) {
      $("usBtnGpuSnap").onclick = async () => {
        if (!window.pywebview?.api?.get_bench_gpu_snapshot) return;
        const snap = await window.pywebview.api.get_bench_gpu_snapshot();
        if (snap?.gpus?.length) {
          const txt = snap.gpus.map(g => {
            const vram = (g.vram_used_mb !== "—" && g.vram_total_mb !== "—") ? `${g.vram_used_mb}/${g.vram_total_mb}MB` : (g.vram_total_mb !== "—" ? `${g.vram_total_mb}MB` : "");
            const temp = g.temp_c !== "—" ? ` ${g.temp_c}°C` : "";
            return `${g.name.replace(/NVIDIA GeForce |AMD Radeon /i, "")} [${vram}${temp}]`;
          }).join(" · ");
          $("usGpuSnapLbl").textContent = txt;
        }
      };
    }
  }

  // 2. Eigene History-Liste & saubere Reasoning-/Content-Darstellung
  const runs = [];
  let benchImgDataUrl = "";
  let benchImgName = "";

  if ($("btnPickBenchImg")) {
    $("btnPickBenchImg").onclick = async () => {
      const res = await window.pywebview.api.pick_image_base64();
      if (res && res.ok) {
        benchImgDataUrl = res.data_url;
        benchImgName = res.name;
        if ($("bmImgLabel")) $("bmImgLabel").innerHTML = `<span style="color:#00d4ff">${res.name}</span>`;
        if ($("btnClearBenchImg")) $("btnClearBenchImg").style.display = "inline-block";
      }
    };
  }
  if ($("btnClearBenchImg")) {
    $("btnClearBenchImg").onclick = () => {
      benchImgDataUrl = "";
      benchImgName = "";
      if ($("bmImgLabel")) $("bmImgLabel").textContent = "Kein Bild (Text-Modus)";
      if ($("btnClearBenchImg")) $("btnClearBenchImg").style.display = "none";
    };
  }

  function escapeHtml(s) {
    return String(s || "").replace(/&/g, "&").replace(/</g, "<").replace(/>/g, ">");
  }

  function renderFormattedOutput(msgObj, rawData) {
    const reasoning = msgObj?.reasoning_content || "";
    const content = msgObj?.content || "";
    if (!reasoning && !content) {
      outBox.innerHTML = `<div class="us-answer-box">${escapeHtml(JSON.stringify(rawData, null, 2))}</div>`;
      return;
    }
    let html = "";
    if (reasoning) {
      html += `<div class="us-reasoning-box"><b>🧠 Denkprozess (Reasoning):</b>\n${escapeHtml(reasoning)}</div>`;
    }
    if (content) {
      html += `<div class="us-answer-box"><b>✅ Antwort:</b>\n${escapeHtml(content)}</div>`;
    } else if (reasoning) {
      html += `<div style="font-size:11px;color:#d29922;margin-top:4px">Hinweis: Token-Limit (Max Tokens) wurde während des Denkprozesses erreicht – für die finale Antwort Max Tokens auf 512–1024 erhöhen.</div>`;
    }
    outBox.innerHTML = html;
  }

  function renderRunsTable() {
    if (!histWrap) return;
    if (!runs.length) {
      histWrap.textContent = "Noch keine Benchmark-Läufe aufgezeichnet.";
      return;
    }
    const maxTg = Math.max(...runs.map(r => r.tgNum || 0));
    const rows = runs.map((r, idx) => {
      const isBest = maxTg > 0 && r.tgNum === maxTg;
      return `
        <tr class="${isBest ? "us-best-row" : ""}" style="border-bottom:1px solid #21262d">
          <td style="padding:6px 5px">${runs.length - idx}</td>
          <td style="padding:6px 5px"><b>${escapeHtml(r.model)}</b>${isBest ? '<span class="us-pill-best">BEST TG</span>' : ""}</td>
          <td style="padding:6px 5px;color:#8b949e">${escapeHtml(r.build)}</td>
          <td style="padding:6px 5px">${escapeHtml(r.split)} · c=${r.ctx} · ngl=${r.ngl}</td>
          <td style="padding:6px 5px;color:#00d4ff">${r.ppText}</td>
          <td style="padding:6px 5px;color:#3fb950"><b>${r.tgText}</b></td>
          <td style="padding:6px 5px">${r.timeText}</td>
        </tr>`;
    }).join("");

    histWrap.innerHTML = `
      <table style="width:100%;border-collapse:collapse;text-align:left;font-size:12px">
        <thead>
          <tr style="border-bottom:1px solid #30363d;color:#8b949e">
            <th style="padding:6px 5px">#</th>
            <th style="padding:6px 5px">Modell</th>
            <th style="padding:6px 5px">Engine / Build</th>
            <th style="padding:6px 5px">Config</th>
            <th style="padding:6px 5px">Prompt (PP)</th>
            <th style="padding:6px 5px">Generation (TG)</th>
            <th style="padding:6px 5px">Zeit</th>
          </tr>
        </thead>
        <tbody>${rows}</tbody>
      </table>`;
  }

  if ($("btnClearBenchHist")) {
    $("btnClearBenchHist").onclick = () => { runs.length = 0; renderRunsTable(); };
  }
  if ($("btnExportBenchCsv")) {
    $("btnExportBenchCsv").onclick = async () => {
      if (!runs.length) return;
      const header = "Lauf;Modell;Build;TensorSplit;Kontext;GPULayers;PP_Speed;TG_Speed;Gesamtzeit\\n";
      const body = runs.slice().reverse().map((r, i) =>
        `${i + 1};"${r.model}";"${r.build}";"${r.split}";${r.ctx};${r.ngl};"${r.ppText}";"${r.tgText}";"${r.timeText}"`
      ).join("\\n");
      const res = await window.pywebview.api.export_bench_csv(header + body);
      if (res?.ok && $("bmStatus")) {
        $("bmStatus").innerHTML = `<span style="color:#3fb950">CSV exportiert:</span> ${escapeHtml(res.path)}`;
      }
    };
  }

  // Capture-Phase Listener überschreibt ältere Click-Handler zuverlässig
  benchBtn.addEventListener("click", async (ev) => {
    ev.preventDefault();
    ev.stopImmediatePropagation();

    const url = ($("bmUrl")?.value || "http://127.0.0.1:8080/v1/chat/completions").trim();
    const prompt = ($("bmPrompt")?.value || "").trim();
    const maxTokens = parseInt($("bmMaxTok")?.value, 10) || 512;
    const temp = parseFloat($("bmTemp")?.value) || 0.7;
    const totalRuns = parseInt($("usRunCount")?.value, 10) || 1;

    const userContent = benchImgDataUrl
      ? [{ type: "text", text: prompt }, { type: "image_url", image_url: { url: benchImgDataUrl } }]
      : prompt;

    const modName = ($("pModel")?.value || "Modell").split(/[\\\\/]/).pop();
    const buildName = $("pBuildSelect")?.selectedOptions?.[0]?.textContent || "default";
    const splitVal = $("pSplit")?.value || "16,11";
    const ctxVal = $("pCtx")?.value || "8192";
    const nglVal = $("pNgl")?.value || "99";

    const batchTg = [];
    const batchPp = [];

    for (let rIdx = 1; rIdx <= totalRuns; rIdx++) {
      if ($("bmStatus")) {
        $("bmStatus").textContent = totalRuns > 1
          ? `Durchlauf ${rIdx} von ${totalRuns} läuft...`
          : "Benchmark läuft...";
      }
      if ($("bmTgSpeed")) $("bmTgSpeed").textContent = "...";
      if ($("bmPpSpeed")) $("bmPpSpeed").textContent = "...";

      const res = await window.pywebview.api.run_llama_benchmark(url, {
        model: "local",
        messages: [{ role: "user", content: userContent }],
        max_tokens: maxTokens,
        temperature: temp,
        stream: false
      });

      if (!res || !res.ok) {
        if ($("bmStatus")) $("bmStatus").innerHTML = `<span style="color:#f85149">Fehler:</span> ${escapeHtml(res?.error || "Verbindung fehlgeschlagen")}`;
        return;
      }

      const data = res.data || {};
      const sec = res.elapsed || 0.01;
      const msgObj = data.choices?.[0]?.message || {};
      const timings = data.timings || {};
      const usage = data.usage || {};

      const tgVal = timings.predicted_per_second || (usage.completion_tokens ? (usage.completion_tokens / sec) : 0);
      const ppVal = timings.prompt_per_second || 0;
      const tgText = tgVal ? `${tgVal.toFixed(2)} t/s` : "— t/s";
      const ppText = ppVal ? `${ppVal.toFixed(1)} t/s` : "—";
      const timeText = `${sec.toFixed(2)} s`;

      batchTg.push(tgVal);
      if (ppVal) batchPp.push(ppVal);

      if ($("bmTgSpeed")) $("bmTgSpeed").textContent = tgText;
      if ($("bmPpSpeed")) $("bmPpSpeed").textContent = ppText;
      if ($("bmTotalTime")) $("bmTotalTime").textContent = timeText;
      if ($("bmDetails")) {
        const avgTg = batchTg.reduce((a, b) => a + b, 0) / batchTg.length;
        const avgStr = totalRuns > 1 ? ` | Ø TG (${batchTg.length}/${totalRuns}): ${avgTg.toFixed(2)} t/s` : "";
        $("bmDetails").textContent = `Prompt-Tokens: ${usage.prompt_tokens || timings.prompt_n || "?"} | Generierte Tokens: ${usage.completion_tokens || timings.predicted_n || "?"}${avgStr}`;
      }

      renderFormattedOutput(msgObj, data);
      runs.unshift({
        model: `${modName}${totalRuns > 1 ? ` (#${rIdx}/${totalRuns})` : ""}`,
        build: buildName,
        split: splitVal,
        ctx: ctxVal,
        ngl: nglVal,
        ppText,
        tgText,
        tgNum: tgVal,
        timeText
      });
      renderRunsTable();
    }

    if ($("bmStatus")) {
      const avgTg = batchTg.reduce((a, b) => a + b, 0) / batchTg.length;
      $("bmStatus").innerHTML = totalRuns > 1
        ? `<span style="color:#3fb950">✓ ${totalRuns} Läufe fertig!</span> Ø Generation: <b>${avgTg.toFixed(2)} t/s</b>`
        : `<span style="color:#3fb950">✓ Benchmark abgeschlossen!</span>`;
    }
  }, true);
});
</script>
"""

if "usBenchExtras" not in html_src:
    html_src = html_src.replace("</body>", extra_bench_ui + "\n</body>")
    p_html.write_text(html_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("2) Neue Benchmark-Funktionen (3x Run, Prompt-Vorlagen, Reasoning-Format, Best-Run-Highlight) aktiv!")
