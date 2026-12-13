import pathlib, re

p = pathlib.Path("index.html")
h = p.read_text("utf-8")

# 1. Tab 1 sauber mit bekannten IDs im identischen Karten-Layout aufbauen
t1_new = """<section class="tab active" id="t1">
  <div class="grid2">
    <div class="card">
      <h2>System & GPUs</h2>
      <div id="hwSysList" class="muted">Scanne Hardware...</div>
    </div>
    <div class="card">
      <h2>Live-Status</h2>
      <div class="grid3">
        <div><div class="muted">GPUs erkannt</div><div class="big" id="hwGpuCount">—</div></div>
        <div><div class="muted">Letztes Update</div><div class="big" id="hwLastUpdate">—</div></div>
        <div style="display:flex;align-items:center;justify-content:flex-end"><button class="btn" id="btnHwRefresh">↻ Neu scannen</button></div>
      </div>
    </div>
  </div>
  <div class="card">
    <h2>Multi-GPU VRAM-Übersicht</h2>
    <div id="hwVramOverview" class="muted">Keine Daten – bitte „Neu scannen“.</div>
  </div>
  <div class="grid2">
    <div class="card">
      <h2>VRAM-Prozesse (NVIDIA)</h2>
      <div id="hwProcs" class="muted">Keine Daten.</div>
    </div>
    <div class="card">
      <h2>TdrDelay (Registry)</h2>
      <div id="hwTdr" class="muted">Wird gelesen...</div>
    </div>
  </div>
</section>"""

h = re.sub(r'<section[^>]*id="t1"[^>]*>.*?</section>', t1_new, h, count=1, flags=re.S)

# 2. Vollständige Logik für Tab 1 (Telemetrie) + Tab 2 (Multi-GPU Calc) vor </body> einfügen
t12_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  let detectedGpus = [];

  // --- TAB 2: MULTI-GPU & CONTEXT-CALC ---
  function addGpuRow(name = "GPU", vramGb = 16, share = 50) {
    const list = $("splitList");
    if (!list) return;
    const row = document.createElement("div");
    row.className = "row gpu-split-row";
    row.style.cssText = "margin-bottom:8px;gap:8px;align-items:center";
    row.innerHTML = `
      <input type="text" class="g-name" value="${name}" style="flex:2" placeholder="GPU-Name">
      <input type="number" class="g-vram" value="${vramGb}" min="1" step="0.5" style="width:85px" title="VRAM (GB)">
      <span class="muted">GB</span>
      <input type="number" class="g-share" value="${share}" min="0" max="100" step="1" style="width:80px" title="Anteil %">
      <span class="muted">%</span>
      <button class="btn g-del" style="padding:4px 10px">×</button>
    `;
    row.querySelector(".g-del").onclick = () => { row.remove(); calcVram(); };
    row.querySelectorAll("input").forEach(inp => inp.addEventListener("input", calcVram));
    list.appendChild(row);
    calcVram();
  }

  function normalizeSplits() {
    const rows = Array.from(document.querySelectorAll(".gpu-split-row"));
    if (!rows.length) return;
    const totalVram = rows.reduce((s, r) => s + (parseFloat(r.querySelector(".g-vram").value) || 0), 0);
    if (totalVram > 0) {
      let rest = 100;
      rows.forEach((r, idx) => {
        if (idx === rows.length - 1) {
          r.querySelector(".g-share").value = Math.max(0, Math.round(rest));
        } else {
          const pct = Math.round(((parseFloat(r.querySelector(".g-vram").value) || 0) / totalVram) * 100);
          r.querySelector(".g-share").value = pct;
          rest -= pct;
        }
      });
    }
    calcVram();
  }

  function calcVram() {
    if (!$("cParams") || !$("rWeights")) return;
    const customP = parseFloat($("cParamsCustom")?.value);
    const paramsB = (!isNaN(customP) && customP > 0) ? customP : (parseFloat($("cParams").value) || 32);
    const bpw = parseFloat($("cQuant").value) || 4.0;
    const ctx = parseInt($("cCtx").value, 10) || 32768;
    const kvBytes = parseFloat($("cKv").value) || 2;
    const overheadPct = parseFloat($("cOverhead").value) || 12;
    if ($("cOverheadLbl")) $("cOverheadLbl").textContent = overheadPct + " %";

    const weightsGb = (paramsB * bpw) / 8.0;
    // GQA-skalierte KV-Cache-Näherung für moderne LLMs (Qwen / Llama)
    const kvGb = paramsB * 0.000018 * ctx * kvBytes;
    const totalGb = weightsGb * (1 + overheadPct / 100.0) + kvGb;

    $("rWeights").textContent = weightsGb.toFixed(2) + " GB";
    $("rKvCache").textContent = kvGb.toFixed(2) + " GB";
    $("rTotal").textContent = totalGb.toFixed(2) + " GB";

    const rows = Array.from(document.querySelectorAll(".gpu-split-row"));
    const splitRes = $("splitResult");
    const verdict = $("verdictBox");
    if (!rows.length) {
      if (splitRes) splitRes.innerHTML = "";
      if (verdict) verdict.innerHTML = `<div class="muted" style="margin-top:12px">Bitte mindestens eine GPU hinzufügen oder Hardware scannen.</div>`;
      return;
    }

    const shares = rows.map(r => Math.max(0, parseFloat(r.querySelector(".g-share").value) || 0));
    const sumShares = shares.reduce((a, b) => a + b, 0) || 1;
    let totalAvailVram = 0;
    let overflowAny = false;
    let html = `<div style="margin-top:14px">`;

    rows.forEach((r, idx) => {
      const gName = r.querySelector(".g-name").value || `GPU ${idx + 1}`;
      const gVram = parseFloat(r.querySelector(".g-vram").value) || 0;
      totalAvailVram += gVram;
      const ratio = shares[idx] / sumShares;
      const needGb = totalGb * ratio;
      const pctFill = gVram > 0 ? Math.min(100, (needGb / gVram) * 100) : 100;
      const over = needGb > gVram;
      if (over) overflowAny = true;
      html += `
        <div style="margin-bottom:8px">
          <div style="display:flex;justify-content:space-between;font-size:13px;margin-bottom:3px">
            <span><b>${gName}</b> (${Math.round(ratio * 100)} %)</span>
            <span style="color:${over ? '#f85149' : '#3fb950'}">${needGb.toFixed(2)} / ${gVram.toFixed(1)} GB</span>
          </div>
          <div style="height:8px;background:#161b22;border-radius:4px;overflow:hidden">
            <div style="height:100%;width:${pctFill.toFixed(1)}%;background:${over ? '#f85149' : '#00d4ff'}"></div>
          </div>
        </div>`;
    });

    const splitParam = rows.map(r => Math.round(parseFloat(r.querySelector(".g-vram").value) || 0)).join(",");
    html += `<div class="row" style="margin-top:10px;justify-content:space-between;align-items:center">
      <span class="muted">Empfohlener <code>--tensor-split</code>: <b>${splitParam}</b></span>
      <button class="btn" id="btnApplySplitToCli">In CLI übernehmen</button>
    </div></div>`;

    if (splitRes) {
      splitRes.innerHTML = html;
      const applyBtn = $("btnApplySplitToCli");
      if (applyBtn) {
        applyBtn.onclick = () => {
          if ($("pSplit")) {
            $("pSplit").value = splitParam;
            $("pSplit").dispatchEvent(new Event("input"));
          }
          if ($("pCtx")) {
            $("pCtx").value = ctx;
            $("pCtx").dispatchEvent(new Event("input"));
          }
          const t4Btn = document.querySelector('button[data-tab="t4"]');
          if (t4Btn) t4Btn.click();
        };
      }
    }

    if (verdict) {
      const fits = !overflowAny && totalGb <= totalAvailVram;
      verdict.innerHTML = `<div style="margin-top:12px;padding:10px 12px;border-radius:8px;background:${fits ? 'rgba(63,185,80,0.12)' : 'rgba(248,81,73,0.12)'};border:1px solid ${fits ? '#3fb950' : '#f85149'}">
        <b>${fits ? 'Passt komplett in den GPU-VRAM!' : 'Achtung: VRAM-Überlauf (Vulkan/RAM-Spillover)'}</b>
        <div class="muted" style="margin-top:4px">Benötigt: ${totalGb.toFixed(2)} GB | Verfügbar gesamt: ${totalAvailVram.toFixed(1)} GB</div>
      </div>`;
    }
  }

  ["cParams", "cParamsCustom", "cQuant", "cCtx", "cKv", "cOverhead"].forEach(id => {
    if ($(id)) {
      $(id).addEventListener("input", calcVram);
      $(id).addEventListener("change", calcVram);
    }
  });
  if ($("btnSplitAdd")) $("btnSplitAdd").onclick = () => addGpuRow("Zusatz-GPU", 8, 25);
  if ($("btnSplitNorm")) $("btnSplitNorm").onclick = normalizeSplits;

  // --- TAB 1: LIVE TELEMETRIE ---
  async function refreshHardware() {
    if (!window.pywebview || !window.pywebview.api) return;
    try {
      const [gpuRes, procRes, tdrRes] = await Promise.all([
        window.pywebview.api.get_live_gpus(),
        window.pywebview.api.get_vram_processes(),
        window.pywebview.api.check_tdr_delay()
      ]);

      const gpus = (gpuRes && gpuRes.gpus) ? gpuRes.gpus : [];
      detectedGpus = gpus;
      if ($("hwGpuCount")) $("hwGpuCount").textContent = String(gpus.length);
      if ($("hwLastUpdate")) $("hwLastUpdate").textContent = (gpuRes && gpuRes.zeit) || new Date().toLocaleTimeString();

      if ($("hwSysList")) {
        $("hwSysList").innerHTML = gpus.length
          ? gpus.map((g, i) => `<div style="padding:6px 0;border-bottom:1px solid #21262d"><b>GPU ${i}: ${g.name}</b><br><span style="font-size:12px">Treiber: ${g.treiber || '—'} | Quelle: ${g.quelle || '—'}${g.pcie_gen ? ` | PCIe Gen${g.pcie_gen} x${g.pcie_breite}` : ''}</span></div>`).join("")
          : "Keine GPUs erkannt.";
      }

      if ($("hwVramOverview")) {
        $("hwVramOverview").innerHTML = gpus.length
          ? gpus.map(g => {
              const totGb = (g.vram_gesamt_mb || 0) / 1024;
              const usedGb = (g.vram_genutzt_mb || 0) / 1024;
              const pct = totGb > 0 ? Math.min(100, (usedGb / totGb) * 100) : 0;
              const extra = [
                g.temperatur_c != null ? `${g.temperatur_c} °C` : null,
                g.watt != null ? `${g.watt} W` : null
              ].filter(Boolean).join(" • ");
              return `<div style="margin-bottom:12px">
                <div style="display:flex;justify-content:space-between;margin-bottom:4px">
                  <span><b>${g.name}</b> ${extra ? `<span class="muted">(${extra})</span>` : ""}</span>
                  <span><b>${usedGb.toFixed(2)}</b> / ${totGb.toFixed(2)} GB (${pct.toFixed(0)} %)</span>
                </div>
                <div style="height:10px;background:#161b22;border-radius:5px;overflow:hidden">
                  <div style="height:100%;width:${pct.toFixed(1)}%;background:#00d4ff"></div>
                </div>
              </div>`;
            }).join("")
          : "Keine VRAM-Daten verfügbar.";
      }

      // Rechner in Tab 2 automatisch mit den echten GPUs vorbefüllen, falls noch leer
      if ($("splitList") && $("splitList").children.length === 0 && gpus.length) {
        gpus.forEach(g => {
          const gb = Math.max(1, Math.round(((g.vram_gesamt_mb || 0) / 1024) * 10) / 10);
          addGpuRow(g.name, gb, 50);
        });
        normalizeSplits();
      }

      const procs = (procRes && procRes.prozesse) ? procRes.prozesse : [];
      if ($("hwProcs")) {
        $("hwProcs").innerHTML = procs.length
          ? procs.map(pr => `<div style="display:flex;justify-content:space-between;padding:4px 0;border-bottom:1px solid #21262d"><span>${pr.name} <span class="muted">(PID ${pr.pid})</span></span><b>${pr.vram_mb} MB</b></div>`).join("")
          : "Keine aktiven NVIDIA-VRAM-Prozesse.";
      }

      if ($("hwTdr") && tdrRes) {
        const ok = (tdrRes.tdr_delay || 2) >= 10;
        $("hwTdr").innerHTML = `
          <div>TdrDelay: <b style="color:${ok ? '#3fb950' : '#d29922'}">${tdrRes.tdr_delay} s</b> | TdrDdiDelay: <b>${tdrRes.tdr_ddi_delay} s</b></div>
          <div style="font-size:12px;margin-top:4px">Quelle: ${tdrRes.quelle || 'Standard'} ${ok ? '(Optimal für große LLMs)' : '(Standardwert – bei langen Prompts evtl. erhöhen)'}</div>
        `;
      }
    } catch (e) {
      if ($("hwSysList")) $("hwSysList").textContent = "Telemetrie-Fehler: " + e;
    }
  }

  if ($("btnHwRefresh")) $("btnHwRefresh").onclick = refreshHardware;

  // Fallback-Initialisierung für Tab 2 & Start des Hardware-Scans sobald pywebview bereit ist
  if (window.pywebview && window.pywebview.api) {
    refreshHardware();
  } else {
    window.addEventListener("pywebviewready", refreshHardware);
    setTimeout(() => {
      if ($("splitList") && $("splitList").children.length === 0) {
        addGpuRow("AMD Radeon RX 6900 XT", 16, 59);
        addGpuRow("NVIDIA GeForce GTX 1080 Ti", 11, 41);
      }
      calcVram();
    }, 600);
  }
});
</script>
"""

if "refreshHardware" not in h:
    h = h.replace("</body>", t12_js + "\n</body>")

p.write_text(h, "utf-8")
print("Tab 1 Telemetrie & Tab 2 Multi-GPU Rechner komplett eingebaut!")
