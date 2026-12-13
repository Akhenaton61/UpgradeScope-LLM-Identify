import pathlib, re, py_compile

# 1. app.py: Methoden zum Starten/Stoppen von llama-server und Export als .bat ergänzen
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

server_py = '''    def start_llama_server(self, cli_cmd):
        try:
            import subprocess, pathlib
            # Sucht llama-server.exe automatisch in D:\\Ollama Modelle oder im PATH
            exe = "llama-server.exe"
            base = pathlib.Path(r"D:\\Ollama Modelle")
            if base.exists():
                found = sorted(base.rglob("llama-server.exe"), reverse=True)
                if found:
                    exe = str(found[0])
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

    def export_bat_file(self, cli_cmd, model_path=""):
        try:
            import pathlib
            stem = pathlib.Path(model_path).stem if model_path else "start_llm"
            safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in stem)
            bat_path = pathlib.Path.cwd() / f"run_{safe}.bat"
            exe = "llama-server.exe"
            base = pathlib.Path(r"D:\\Ollama Modelle")
            if base.exists():
                found = sorted(base.rglob("llama-server.exe"), reverse=True)
                if found:
                    exe = str(found[0])
            cmd = cli_cmd.strip()
            if cmd.startswith("llama-server"):
                cmd = f'"{exe}"' + cmd[len("llama-server"):]
            bat_path.write_text(f"@echo off\\ntitle UpgradeScope - {stem}\\n{cmd}\\npause\\n", encoding="utf-8")
            return {"ok": True, "path": str(bat_path)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pick_gguf_file('''

if "def start_llama_server" not in app_src and "    def pick_gguf_file(" in app_src:
    app_src = app_src.replace("    def pick_gguf_file(", server_py, 1)
    p_app.write_text(app_src, "utf-8")

# 2. index.html: Header-Logo nahtlos stylen + Server-Starter, .bat-Export & Modell-Auto-Detect ergänzen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# Header-Logo Rahmen entfernen & leicht vergrößern
h = re.sub(
    r'(<header[^>]*>.*?<img[^>]*style=")[^"]*(")',
    r'\1width:38px;height:38px;object-fit:contain;border:none;background:transparent;border-radius:8px\2',
    h,
    count=1,
    flags=re.S
)

# Buttons auf Tab 4 erweitern
old_t4_btns = '<button class="btn" id="btnSavePreset">presets.json speichern</button>'
new_t4_btns = (
    '<button class="btn" id="btnSavePreset">presets.json speichern</button>'
    '<button class="btn" id="btnExportBat">.bat speichern</button>'
    '<button class="btn" id="btnStartSrv" style="border-color:#3fb950;color:#3fb950">▶ Server starten</button>'
    '<button class="btn" id="btnStopSrv" style="border-color:#f85149;color:#f85149">■ Stopp</button>'
    '<div id="srvStatusMsg" class="muted" style="width:100%;font-size:12px;margin-top:6px"></div>'
)

if "btnStartSrv" not in h:
    h = h.replace(old_t4_btns, new_t4_btns, 1)

extra_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  // Modellname -> Parameter & BPW automatisch in Tab 2 übernehmen
  function autoFillCalcFromModel(path) {
    if (!path || !$("cParams")) return;
    const fn = path.split(/[\\\\/]/).pop().toLowerCase();
    const mParam = fn.match(/(\\d+(?:\\.\\d+)?)b\\b/);
    if (mParam && $("cParamsCustom")) {
      $("cParamsCustom").value = mParam[1];
    }
    if ($("cQuant")) {
      if (fn.includes("iq2") || fn.includes("q2_k")) $("cQuant").value = "2.0";
      else if (fn.includes("iq3") || fn.includes("q3_k")) $("cQuant").value = "3.0";
      else if (fn.includes("q4_k") || fn.includes("iq4")) $("cQuant").value = "4.0";
      else if (fn.includes("q5_k")) $("cQuant").value = "5.0";
      else if (fn.includes("q6_k")) $("cQuant").value = "6.0";
      else if (fn.includes("q8_0")) $("cQuant").value = "8.0";
      else if (fn.includes("f16")) $("cQuant").value = "16";
    }
    if ($("cParamsCustom")) $("cParamsCustom").dispatchEvent(new Event("input"));
  }

  if ($("pModel")) {
    $("pModel").addEventListener("change", () => autoFillCalcFromModel($("pModel").value));
  }

  if ($("btnStartSrv")) {
    $("btnStartSrv").onclick = async () => {
      const cmd = $("cliOut").textContent;
      $("srvStatusMsg").textContent = "Starte llama-server...";
      const res = await window.pywebview.api.start_llama_server(cmd);
      $("srvStatusMsg").innerHTML = res && res.ok
        ? `<span style="color:#3fb950">Gestartet über:</span> ${res.exe}`
        : `<span style="color:#f85149">Fehler:</span> ${res && res.error}`;
    };
  }

  if ($("btnStopSrv")) {
    $("btnStopSrv").onclick = async () => {
      await window.pywebview.api.stop_llama_server();
      $("srvStatusMsg").innerHTML = `<span style="color:#d29922">llama-server.exe beendet.</span>`;
    };
  }

  if ($("btnExportBat")) {
    $("btnExportBat").onclick = async () => {
      const cmd = $("cliOut").textContent;
      const mod = $("pModel").value.trim();
      const res = await window.pywebview.api.export_bat_file(cmd, mod);
      $("srvStatusMsg").innerHTML = res && res.ok
        ? `<span style="color:#3fb950">Start-Datei gespeichert:</span> ${res.path}`
        : `<span style="color:#f85149">Fehler:</span> ${res && res.error}`;
    };
  }
});
</script>
"""

if "btnStartSrv" in h and "start_llama_server" not in h:
    h = h.replace("</body>", extra_js + "\n</body>")

p_html.write_text(h, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Server-Starter, .bat-Export, Modell-Auto-Detect & Header-Logo aktualisiert!")
