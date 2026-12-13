import pathlib, re, py_compile, subprocess

# 1. Laufende app.py-Instanz sauber beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

# 2. Erweiterter Build-Scanner in app.py (Vulkan priorisiert + breite Auto-Suche + Ordner-Dialog)
new_build_methods = '''    def list_llama_builds(self, extra_dir=""):
        import pathlib, re, os
        builds = []
        seen = set()
        home = pathlib.Path.home()
        suchorte = [
            home / "AppData" / "Roaming" / "UpgradeScope AI Test" / "engines",
            home / "AppData" / "Roaming" / "UpgradeScope AI" / "engines",
            home / "AppData" / "Local" / "Programs",
            home / "Downloads",
            home / "Desktop",
            pathlib.Path(r"D:\\Ollama Modelle"),
            pathlib.Path(r"D:\\")
        ]
        if extra_dir and extra_dir.strip():
            suchorte.insert(0, pathlib.Path(extra_dir.strip().strip('"')))

        for base in suchorte:
            try:
                if not base.exists() or not base.is_dir():
                    continue
                # Auf Laufwerks-Root (D:\\) max. 3 Ebenen tief suchen, sonst rekursiv
                if len(base.parts) <= 1:
                    candidates = []
                    for root, dirs, files in os.walk(base):
                        depth = len(pathlib.Path(root).parts) - len(base.parts)
                        dirs[:] = [d for d in dirs if not d.startswith("$") and d.lower() not in ("windows", "program files", "programdata", "node_modules", ".git")]
                        if "llama-server.exe" in [f.lower() for f in files]:
                            candidates.append(pathlib.Path(root) / "llama-server.exe")
                        if depth >= 3:
                            dirs.clear()
                else:
                    candidates = list(base.rglob("llama-server.exe"))

                for exe in candidates:
                    key = str(exe.resolve()).lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    folder = exe.parent.name
                    low = folder.lower()
                    m_num = re.search(r"b(\\d+)", folder, re.I)
                    build_nr = int(m_num.group(1)) if m_num else 0
                    is_vulkan = 1 if "vulkan" in low else 0
                    quelle = "AppData" if "appdata" in key else (exe.drive or "Lokal")
                    builds.append({
                        "label": f"{folder} ({quelle})",
                        "path": str(exe),
                        "build_nr": build_nr,
                        "is_vulkan": is_vulkan
                    })
            except Exception:
                continue

        # Vulkan-Builds zuerst, danach höchste Build-Nummer
        builds.sort(key=lambda x: (x["is_vulkan"], x["build_nr"]), reverse=True)
        if not builds:
            builds.append({"label": "System PATH (llama-server.exe)", "path": "llama-server.exe", "build_nr": 0, "is_vulkan": 0})
        return builds

    def pick_build_folder(self):
        try:
            try:
    import webview
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywebview"])
    import webview

            if webview.windows:
                res = webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG)
                if res:
                    return res[0] if isinstance(res, (list, tuple)) else str(res)
        except Exception:
            pass
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Ordner mit llama-server.exe wählen")
            root.destroy()
            return folder or ""
        except Exception:
            return ""

'''

app_src, count = re.subn(
    r"    def list_llama_builds\(self.*?(?=\n    def check_vulkan_devices\()",
    lambda m: new_build_methods,
    app_src,
    count=1,
    flags=re.S
)

if count == 0:
    raise RuntimeError("list_llama_builds konnte in app.py nicht ersetzt werden.")

p_app.write_text(app_src, "utf-8")
py_compile.compile("app.py", doraise=True)
print("1) app.py Auto-Build-Scanner aktualisiert!")

# 3. index.html: Auto-Suche-Button neben #pBuildSelect einbauen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

if "btnAutoScanBuilds" not in h:
    h, n_btn = re.subn(
        r'(<select[^>]*id="pBuildSelect"[^>]*></select>)',
        r'<div class="row" style="gap:6px"><select id="pBuildSelect" style="flex:1"></select><button class="btn" id="btnAutoScanBuilds" title="Alle Ordner automatisch nach Vulkan-Builds durchsuchen">🔍 Auto-Suche</button><button class="btn" id="btnPickBuildDir" title="Eigenen Engine-Ordner wählen">Ordner...</button></div>',
        h,
        count=1
    )
    print("2) Auto-Suche Buttons eingefügt:", n_btn)

auto_build_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  async function refreshBuildsList(extraDir = "", announce = false) {
    if (!window.pywebview || !window.pywebview.api || !$("pBuildSelect")) return;
    if (announce && $("srvStatusMsg")) {
      $("srvStatusMsg").textContent = "Suche automatisch nach llama.cpp Vulkan-Builds...";
    }
    try {
      const builds = await window.pywebview.api.list_llama_builds(extraDir);
      $("pBuildSelect").innerHTML = builds
        .map(b => `<option value="${b.path.replace(/"/g, '"')}">${b.label}</option>`)
        .join("");
      if (announce && $("srvStatusMsg")) {
        $("srvStatusMsg").innerHTML = `<span style="color:#3fb950">✓ ${builds.length} Builds gefunden</span> – aktiv: <b>${builds[0]?.label || ""}</b>`;
      }
    } catch (e) {
      if (announce && $("srvStatusMsg")) {
        $("srvStatusMsg").innerHTML = `<span style="color:#f85149">Suchfehler:</span> ${e}`;
      }
    }
  }

  if ($("btnAutoScanBuilds")) {
    $("btnAutoScanBuilds").onclick = () => refreshBuildsList("", true);
  }

  if ($("btnPickBuildDir")) {
    $("btnPickBuildDir").onclick = async () => {
      const dir = await window.pywebview.api.pick_build_folder();
      if (dir) await refreshBuildsList(dir, true);
    };
  }

  if (window.pywebview && window.pywebview.api) refreshBuildsList("", false);
  else window.addEventListener("pywebviewready", () => refreshBuildsList("", false));
});
</script>
"""

if "btnAutoScanBuilds" in h and "refreshBuildsList" not in h:
    h = h.replace("</body>", auto_build_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("3) index.html fertig – starte UpgradeScope LLM Identify...")
