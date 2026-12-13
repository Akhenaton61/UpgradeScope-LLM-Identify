import pathlib, re, py_compile, subprocess

# 1. Laufende app.py-Instanz sauber beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. app.py: Preset-Datei per Dialog laden + gespeicherte Presets aus UpgradeScope AI Test & lokal finden
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

preset_io_py = '''    def load_preset_file(self):
        import json, pathlib
        path_str = ""
        try:
            try:
    import webview
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywebview"])
    import webview

            if webview.windows:
                res = webview.windows[0].create_file_dialog(
                    webview.OPEN_DIALOG,
                    file_types=("JSON Presets (*.json)", "Alle Dateien (*.*)")
                )
                if res:
                    path_str = res[0] if isinstance(res, (list, tuple)) else str(res)
        except Exception:
            pass
        if not path_str:
            try:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                path_str = filedialog.askopenfilename(
                    title="Preset-JSON auswählen",
                    filetypes=[("JSON Presets", "*.json"), ("Alle Dateien", "*.*")]
                )
                root.destroy()
            except Exception:
                pass
        if not path_str:
            return {"ok": False, "cancelled": True}
        return self.read_preset_json(path_str)

    def read_preset_json(self, path_str):
        import json, pathlib
        try:
            p = pathlib.Path(path_str.strip().strip('"'))
            raw = p.read_text("utf-8-sig")
            data = json.loads(raw)
            return {"ok": True, "path": str(p), "name": p.name, "data": data}
        except Exception as e:
            return {"ok": False, "error": f"Preset konnte nicht gelesen werden: {e}"}

    def discover_saved_presets(self):
        import json, pathlib
        found = []
        seen = set()
        home = pathlib.Path.home()
        suchorte = [
            pathlib.Path("."),
            home / "AppData" / "Roaming" / "UpgradeScope AI Test",
            home / "AppData" / "Roaming" / "UpgradeScope AI",
            pathlib.Path(r"D:\\Ollama Modelle")
        ]
        for base in suchorte:
            try:
                if not base.exists():
                    continue
                for jf in base.rglob("*.json"):
                    low = jf.name.lower()
                    if any(skip in low for skip in ("package", "tsconfig", "manifest", "locales", "translations")):
                        continue
                    key = str(jf.resolve()).lower()
                    if key in seen:
                        continue
                    try:
                        txt = jf.read_text("utf-8-sig")
                        if len(txt) > 500_000:
                            continue
                        obj = json.loads(txt)
                    except Exception:
                        continue

                    # Einzelnes Preset-Objekt
                    if isinstance(obj, dict) and any(k in obj for k in ("model", "modelPath", "model_path", "ctx_size", "contextSize", "n_gpu_layers", "gpuLayers", "tensor_split", "tensorSplit", "presets")):
                        if "presets" in obj and isinstance(obj["presets"], (list, dict)):
                            items = obj["presets"].values() if isinstance(obj["presets"], dict) else obj["presets"]
                            for idx, it in enumerate(items):
                                if isinstance(it, dict):
                                    pname = it.get("name") or it.get("title") or f"{jf.stem} #{idx+1}"
                                    seen.add(f"{key}#{idx}")
                                    found.append({"label": f"{pname} ({jf.parent.name})", "data": it})
                        else:
                            seen.add(key)
                            pname = obj.get("name") or obj.get("title") or jf.name
                            found.append({"label": f"{pname} ({jf.parent.name})", "data": obj})
                    elif isinstance(obj, list):
                        for idx, it in enumerate(obj):
                            if isinstance(it, dict) and any(k in it for k in ("model", "modelPath", "model_path", "ctx_size", "n_gpu_layers")):
                                pname = it.get("name") or it.get("title") or f"{jf.stem} #{idx+1}"
                                found.append({"label": f"{pname} ({jf.parent.name})", "data": it})
            except Exception:
                continue
        return found

    def analyze_model_fit('''

if "def load_preset_file" not in app_src and "    def analyze_model_fit(" in app_src:
    app_src = app_src.replace("    def analyze_model_fit(", preset_io_py, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py Preset-Loader & Auto-Discovery ergänzt!")

# 3. index.html: Upload-Button, Saved-Presets-Dropdown & Drag-and-Drop einbauen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

if "btnLoadPresetJson" not in h:
    h, n_p = re.subn(
        r'(<button[^>]*id="btnSavePreset"[^>]*>.*?</button>)',
        r'<button class="btn" id="btnLoadPresetJson" style="border-color:#00d4ff;color:#00d4ff" title="Eigene .json Preset-Datei hochladen und übernehmen">📂 Preset laden</button>\1',
        h,
        count=1
    )
    print("2) Preset-Laden-Button eingefügt:", n_p)

if "selSavedPresets" not in h:
    h, n_s = re.subn(
        r'(<label[^>]*>PRESETS\.JSON</label>)',
        r'<div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap"><label class="fld" style="margin:0">PRESETS.JSON (ODER .JSON HIER REINZIEHEN)</label><div class="row" style="gap:6px"><select id="selSavedPresets" style="max-width:320px;font-size:12px"><option value="">Gespeicherte Presets laden...</option></select><button class="btn" id="btnRefreshPresets" style="padding:4px 8px;font-size:12px" title="Gespeicherte Presets neu einlesen">↻</button></div></div>',
        h,
        count=1
    )
    print("3) Gespeicherte-Presets-Auswahl eingefügt:", n_s)

preset_loader_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  let discoveredPresets = [];

  function applyPresetObject(rawObj, sourceLabel = "Preset") {
    if (!rawObj || typeof rawObj !== "object") return;
    const d = rawObj.preset || rawObj.config || rawObj;

    // Alle gängigen Feldnamen (UpgradeScope LLM Identify & UpgradeScope AI Test) unterstützen
    const mod = d.model || d.modelPath || d.model_path || d.gguf || "";
    const ctx = d.ctx_size ?? d.contextSize ?? d.context_size ?? d.ctx ?? d.n_ctx;
    const ngl = d.n_gpu_layers ?? d.gpuLayers ?? d.gpu_layers ?? d.ngl ?? d.layers;
    const split = d.tensor_split ?? d.tensorSplit ?? d.split;
    const mmproj = d.mmproj || d.mmprojPath || d.mmproj_path || "";
    const fa = d.flash_attn ?? d.flashAttention ?? d.fa;
    const enginePath = d.enginePath || d.engine_path || d.serverPath || d.build || "";

    if (mod && $("pModel")) {
      $("pModel").value = mod;
    }
    if (ctx !== undefined && ctx !== null && $("pCtx")) {
      $("pCtx").value = parseInt(ctx, 10) || 16384;
      $("pCtx").dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (ngl !== undefined && ngl !== null && $("pNgl")) {
      $("pNgl").value = parseInt(ngl, 10);
      $("pNgl").dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (split !== undefined && split !== null && $("pSplit")) {
      $("pSplit").value = Array.isArray(split) ? split.join(",") : String(split);
      $("pSplit").dispatchEvent(new Event("input", { bubbles: true }));
    }
    if ($("pMmproj")) {
      $("pMmproj").value = mmproj || "";
      $("pMmproj").dispatchEvent(new Event("input", { bubbles: true }));
    }
    if (typeof fa === "boolean" && $("pFa")) {
      $("pFa").checked = fa;
      $("pFa").dispatchEvent(new Event("change", { bubbles: true }));
    }
    if (enginePath && $("pBuildSelect")) {
      const lowEng = String(enginePath).toLowerCase();
      for (const opt of $("pBuildSelect").options) {
        if (opt.value.toLowerCase() === lowEng || opt.textContent.toLowerCase().includes(lowEng)) {
          $("pBuildSelect").value = opt.value;
          break;
        }
      }
    }

    if ($("srvStatusMsg")) {
      $("srvStatusMsg").innerHTML = `<span style="color:#3fb950">✓ ${sourceLabel} geladen:</span> <b>${(mod || sourceLabel).split(/[\\\\/]/).pop()}</b> → bereit für <b>▶ Server starten</b>`;
    }
  }

  async function refreshDiscoveredPresets() {
    if (!window.pywebview || !window.pywebview.api || !$("selSavedPresets")) return;
    try {
      discoveredPresets = await window.pywebview.api.discover_saved_presets();
      const opts = ['<option value="">Gespeicherte Presets (' + discoveredPresets.length + ') wählen...</option>'];
      discoveredPresets.forEach((p, idx) => {
        opts.push(`<option value="${idx}">${p.label}</option>`);
      });
      $("selSavedPresets").innerHTML = opts.join("");
    } catch (e) {}
  }

  if ($("btnLoadPresetJson")) {
    $("btnLoadPresetJson").onclick = async () => {
      const res = await window.pywebview.api.load_preset_file();
      if (res && res.ok) {
        applyPresetObject(res.data, res.name);
      } else if (res && res.error && $("srvStatusMsg")) {
        $("srvStatusMsg").innerHTML = `<span style="color:#f85149">Fehler:</span> ${res.error}`;
      }
    };
  }

  if ($("selSavedPresets")) {
    $("selSavedPresets").onchange = () => {
      const idx = $("selSavedPresets").value;
      if (idx === "" || !discoveredPresets[idx]) return;
      applyPresetObject(discoveredPresets[idx].data, discoveredPresets[idx].label);
    };
  }

  if ($("btnRefreshPresets")) {
    $("btnRefreshPresets").onclick = refreshDiscoveredPresets;
  }

  // Drag & Drop für .json Preset-Dateien direkt auf den Tab 4 Bereich
  const dropTarget = $("tab-presets") || document.body;
  dropTarget.addEventListener("dragover", e => {
    e.preventDefault();
  });
  dropTarget.addEventListener("drop", async e => {
    const file = e.dataTransfer?.files?.[0];
    if (!file || !file.name.toLowerCase().endsWith(".json")) return;
    e.preventDefault();
    try {
      const text = await file.text();
      const parsed = JSON.parse(text);
      applyPresetObject(parsed, file.name);
    } catch (err) {
      if ($("srvStatusMsg")) {
        $("srvStatusMsg").innerHTML = `<span style="color:#f85149">JSON-Fehler in ${file.name}:</span> ${err.message}`;
      }
    }
  });

  if (window.pywebview && window.pywebview.api) refreshDiscoveredPresets();
  else window.addEventListener("pywebviewready", refreshDiscoveredPresets);
});
</script>
"""

if "btnLoadPresetJson" in h and "applyPresetObject" not in h:
    h = h.replace("</body>", preset_loader_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("4) Preset-Upload, Auto-Erkennung & Drag-and-Drop aktiv!")
