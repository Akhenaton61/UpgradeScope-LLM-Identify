import pathlib, re, py_compile

# 1. Trailing-Backslash-Bug in app.py beheben
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")
app_src = app_src.replace('pathlib.Path(r"D:\\")', 'pathlib.Path("D:/")')
app_src = app_src.replace('pathlib.Path(r"D:\\\\")', 'pathlib.Path("D:/")')
p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py erfolgreich repariert und kompiliert!")

# 2. index.html um Auto-Suche & Ordner-Button ergänzen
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
