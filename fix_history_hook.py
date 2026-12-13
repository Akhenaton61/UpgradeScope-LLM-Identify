import pathlib, py_compile, subprocess

subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

patch_hist_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  const pyBenchHistory = [];
  let pyImgUrl = "";
  let pyImgName = "";

  // Bild-Auswahl sauber an diesen Scope binden
  if ($("btnPickBenchImg")) {
    $("btnPickBenchImg").onclick = async () => {
      const res = await window.pywebview.api.pick_image_base64();
      if (res && res.ok) {
        pyImgUrl = res.data_url;
        pyImgName = res.name;
        $("bmImgLabel").innerHTML = `<span style="color:#00d4ff">${res.name}</span>`;
        $("btnClearBenchImg").style.display = "inline-block";
      }
    };
  }
  if ($("btnClearBenchImg")) {
    $("btnClearBenchImg").onclick = () => {
      pyImgUrl = "";
      pyImgName = "";
      $("bmImgLabel").textContent = "Kein Bild (Text-Modus)";
      $("btnClearBenchImg").style.display = "none";
    };
  }

  function renderPyHistory() {
    const wrap = $("bmHistoryWrap");
    if (!wrap) return;
    if (!pyBenchHistory.length) {
      wrap.textContent = "Noch keine Benchmark-Läufe aufgezeichnet.";
      return;
    }
    const rows = pyBenchHistory.map((r, i) => `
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
        <th style="padding:6px 4px">#</th><th>Modell</th><th>Build</th><th>Split</th><th>PP Speed</th><th>TG Speed</th><th>Zeit</th>
      </tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
  }

  if ($("btnClearBenchHist")) {
    $("btnClearBenchHist").onclick = () => { pyBenchHistory.length = 0; renderPyHistory(); };
  }
  if ($("btnExportBenchCsv")) {
    $("btnExportBenchCsv").onclick = async () => {
      if (!pyBenchHistory.length) return;
      const header = "Nr;Modell;Build;TensorSplit;PP_Speed;TG_Speed;Gesamtzeit\\n";
      const csv = header + pyBenchHistory.map((r, i) => `${i + 1};"${r.model}";"${r.build}";"${r.split}";"${r.pp}";"${r.tg}";"${r.time}"`).join("\\n");
      const res = await window.pywebview.api.export_bench_csv(csv);
      if (res && res.ok) {
        $("bmStatus").innerHTML = `<span style="color:#3fb950">CSV gespeichert:</span> ${res.path}`;
      }
    };
  }

  if ($("btnRunBench")) {
    $("btnRunBench").onclick = async () => {
      const url = $("bmUrl").value.trim();
      const prompt = $("bmPrompt").value.trim();
      const maxTokens = parseInt($("bmMaxTok").value, 10) || 256;
      const temp = parseFloat($("bmTemp").value) || 0.7;

      const userContent = pyImgUrl
        ? [{ type: "text", text: prompt }, { type: "image_url", image_url: { url: pyImgUrl } }]
        : prompt;

      $("bmStatus").textContent = pyImgUrl ? `Sende Vision-Benchmark (${pyImgName})...` : "Benchmark läuft über Python-Backend...";
      $("bmOutput").textContent = "Generiere Antwort...";
      $("bmTgSpeed").textContent = "...";
      $("bmPpSpeed").textContent = "...";

      const res = await window.pywebview.api.run_llama_benchmark(url, {
        model: "local",
        messages: [{ role: "user", content: userContent }],
        max_tokens: maxTokens,
        temperature: temp,
        stream: false
      });

      if (!res || !res.ok) {
        $("bmStatus").innerHTML = `<span style="color:#f85149">Fehler:</span> ${res ? res.error : "Unbekannt"}`;
        $("bmOutput").textContent = "—";
        $("bmTgSpeed").textContent = "— t/s";
        $("bmPpSpeed").textContent = "—";
        return;
      }

      const data = res.data || {};
      const totalSec = res.elapsed || 0.1;
      const text = data.choices?.[0]?.message?.content || JSON.stringify(data, null, 2);
      $("bmOutput").textContent = text;
      $("bmTotalTime").textContent = totalSec.toFixed(2) + " s";

      const timings = data.timings || {};
      const usage = data.usage || {};
      const tgVal = timings.predicted_per_second || (usage.completion_tokens ? (usage.completion_tokens / totalSec) : 0);
      const ppText = timings.prompt_per_second ? `${timings.prompt_per_second.toFixed(1)} t/s` : "—";
      const tgText = tgVal ? `${tgVal.toFixed(2)} t/s` : "— t/s";

      $("bmTgSpeed").textContent = tgText;
      $("bmPpSpeed").textContent = ppText;
      $("bmDetails").textContent = `Modus: ${pyImgName ? 'Vision (' + pyImgName + ')' : 'Text'} | Prompt-Tokens: ${usage.prompt_tokens || timings.prompt_n || '?'} | Generierte Tokens: ${usage.completion_tokens || timings.predicted_n || '?'}`;
      $("bmStatus").innerHTML = `<span style="color:#3fb950">Benchmark abgeschlossen!</span>`;

      const modName = ($("pModel")?.value || "unbekannt").split(/[\\\\/]/).pop();
      const buildName = $("pBuildSelect")?.selectedOptions?.[0]?.textContent || "default";
      const splitVal = $("pSplit")?.value || "—";
      pyBenchHistory.unshift({ model: modName, build: buildName, split: splitVal, pp: ppText, tg: tgText, time: totalSec.toFixed(2) + " s" });
      renderPyHistory();
    };
  }
});
</script>
"""

if "renderPyHistory" not in h:
    h = h.replace("</body>", patch_hist_js + "\n</body>")

p_html.write_text(h, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Verlaufstabelle & Vision-Hook aktiviert – starte app.py...")
