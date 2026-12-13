import pathlib, re, py_compile

# 1. app.py: AMD-GPU (RX 6900 XT) zusätzlich zu nvidia-smi einlesen
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

amd_addon = '''        # Zusätzlich AMD/Radeon GPUs über WMI ergänzen (parallel zu nvidia-smi)
        if not any("amd" in g["name"].lower() or "radeon" in g["name"].lower() for g in gpus):
            out_amd, _e_amd, rc_amd = _laufe([
                "powershell", "-NoProfile", "-Command",
                "Get-CimInstance Win32_VideoController | Where-Object { $_.Name -match 'AMD|Radeon' } | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress"
            ], timeout=10)
            if rc_amd == 0 and out_amd.strip():
                try:
                    amd_data = json.loads(out_amd)
                    if isinstance(amd_data, dict):
                        amd_data = [amd_data]
                    for d in amd_data:
                        name = d.get("Name") or "AMD Radeon GPU"
                        raw_mb = int((d.get("AdapterRAM") or 0) / (1024 * 1024))
                        # WMI AdapterRAM ist bei 32-Bit auf 4095 MB gedeckelt
                        if raw_mb <= 4096:
                            if "6900" in name or "6800" in name or "7800" in name:
                                raw_mb = 16384
                            elif "7900 xtx" in name.lower():
                                raw_mb = 24576
                            elif "7900 xt" in name.lower():
                                raw_mb = 20480
                            elif "6700" in name or "6750" in name:
                                raw_mb = 12288
                        gpus.append({
                            "name": name,
                            "vram_gesamt_mb": raw_mb,
                            "vram_genutzt_mb": 0,
                            "temperatur_c": None,
                            "watt": None,
                            "watt_limit": None,
                            "pcie_gen": None,
                            "pcie_breite": None,
                            "treiber": d.get("DriverVersion"),
                            "quelle": "wmi-amd"
                        })
                except Exception:
                    pass

        if not gpus:'''

if "wmi-amd" not in app_src and "        if not gpus:" in app_src:
    app_src = app_src.replace("        if not gpus:", amd_addon, 1)
    p_app.write_text(app_src, "utf-8")

# 2. index.html: Gesamt-VRAM-Anzeige + TdrDelay-Export-Button in Tab 1 verdrahten
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

old_tdr_card = '''    <div class="card">
      <h2>TdrDelay (Registry)</h2>
      <div id="hwTdr" class="muted">Wird gelesen...</div>
    </div>'''

new_tdr_card = '''    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <h2 style="margin:0">TdrDelay (Registry)</h2>
        <button class="btn" id="btnExportTdr">30s .reg exportieren</button>
      </div>
      <div id="hwTdr" class="muted">Wird gelesen...</div>
      <div id="hwTdrExportMsg" class="muted" style="font-size:12px;margin-top:6px"></div>
    </div>'''

if "btnExportTdr" not in h:
    h = h.replace(old_tdr_card, new_tdr_card, 1)

old_vram_render = '''      if ($("hwVramOverview")) {
        $("hwVramOverview").innerHTML = gpus.length
          ? gpus.map(g => {'''

new_vram_render = '''      if ($("hwVramOverview")) {
        const poolGb = gpus.reduce((s, g) => s + ((g.vram_gesamt_mb || 0) / 1024), 0);
        const poolHeader = gpus.length
          ? `<div style="margin-bottom:12px;padding-bottom:8px;border-bottom:1px solid #21262d;display:flex;justify-content:space-between"><span>Aktiver Multi-GPU-Pool (${gpus.length} GPUs)</span><b style="color:#00d4ff">${poolGb.toFixed(2)} GB Gesamt-VRAM</b></div>`
          : "";
        $("hwVramOverview").innerHTML = gpus.length
          ? poolHeader + gpus.map(g => {'''

if "Aktiver Multi-GPU-Pool" not in h:
    h = h.replace(old_vram_render, new_vram_render, 1)

tdr_btn_js = '''  if ($("btnExportTdr")) {
    $("btnExportTdr").onclick = async () => {
      try {
        const res = await window.pywebview.api.export_tdr_reg(30);
        const pfad = typeof res === "string" ? res : (res && (res.pfad || res.path || res.datei || JSON.stringify(res)));
        $("hwTdrExportMsg").innerHTML = `<span style="color:#3fb950">Exportiert:</span> ${pfad} (Doppelklick zum Eintragen in Registry)`;
      } catch (e) {
        $("hwTdrExportMsg").textContent = "Export-Fehler: " + e;
      }
    };
  }

  if ($("btnHwRefresh")) $("btnHwRefresh").onclick = refreshHardware;'''

if 'if ($("btnExportTdr"))' not in h:
    h = h.replace('  if ($("btnHwRefresh")) $("btnHwRefresh").onclick = refreshHardware;', tdr_btn_js, 1)

p_html.write_text(h, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Multi-GPU-Telemetrie (RX 6900 XT + GTX 1080 Ti) & TdrDelay-Export aktiviert!")
