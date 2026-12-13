import pathlib, re

# 1. index.html: sofortiges Status-Feedback & robuste Auswertung von pick_folder()
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

old_picker = re.search(r'if \(\$\("btnPickGguf"\)\) \{.*?\n  \}', h, flags=re.S)
new_picker = """if ($("btnPickGguf")) {
    $("btnPickGguf").onclick = async () => {
      $("ggufStatus").textContent = "Öffne Windows-Ordnerdialog...";
      try {
        const res = await window.pywebview.api.pick_folder();
        if (res && res.error) {
          $("ggufStatus").textContent = "Backend-Fehler: " + res.error;
          return;
        }
        const path = typeof res === "string"
          ? res
          : Array.isArray(res)
            ? res[0]
            : (res && (res.path || res.folder || res.dir || res.selected));
        if (path) {
          $("ggufDir").value = path;
          $("ggufStatus").textContent = "Gewählt: " + path;
          if ($("btnScanGguf")) $("btnScanGguf").click();
        } else {
          $("ggufStatus").textContent = "Auswahl abgebrochen (Rückgabe: " + JSON.stringify(res) + ").";
        }
      } catch (e) {
        $("ggufStatus").textContent = "Ordnerauswahl-Fehler: " + e;
      }
    };
  }"""

if old_picker:
    h = h[:old_picker.start()] + new_picker + h[old_picker.end():]
    p_html.write_text(h, "utf-8")

# 2. app.py: pick_folder prüfen & mit zuverlässigem Windows-Dialog absichern
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

m = re.search(r'(    def pick_folder\(self.*?\n)(?:        .*?\n)+', app_src)
if m:
    print("Alte pick_folder gefunden:\n" + m.group(0))
    safe_pick = '''    def pick_folder(self, *args):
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
            folder = filedialog.askdirectory(title="GGUF-Modellordner auswählen")
            root.destroy()
            return folder or ""
        except Exception as e:
            return {"error": str(e)}

'''
    app_src = app_src[:m.start()] + safe_pick + app_src[m.end():]
    p_app.write_text(app_src, "utf-8")
    print("pick_folder in app.py erfolgreich abgesichert!")
