import pathlib

# 1. app.py: Methode pick_gguf_file für direkte Dateiauswahl ergänzen
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

if "def pick_gguf_file" not in app_src:
    file_picker_py = '''    def pick_gguf_file(self, *args):
        try:
            try:
    import webview
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "pywebview"])
    import webview

            if webview.windows:
                res = webview.windows[0].create_file_dialog(
                    webview.OPEN_DIALOG,
                    file_types=("GGUF Modelle (*.gguf)", "Alle Dateien (*.*)")
                )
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
            f = filedialog.askopenfilename(title="GGUF-Modell auswählen", filetypes=[("GGUF Dateien", "*.gguf"), ("Alle Dateien", "*.*")])
            root.destroy()
            return f or ""
        except Exception as e:
            return {"error": str(e)}

    def pick_folder('''
    app_src = app_src.replace("    def pick_folder(", file_picker_py, 1)
    p_app.write_text(app_src, "utf-8")

# 2. index.html: Button "GGUF-Datei wählen..." ergänzen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

if "btnPickFile" not in h:
    h = h.replace(
        '<button class="btn" id="btnPickGguf">Ordner wählen...</button>',
        '<button class="btn" id="btnPickGguf">Ordner wählen...</button><button class="btn" id="btnPickFile">GGUF-Datei wählen...</button>',
        1
    )
    file_js = '''  if ($("btnPickFile")) {
    $("btnPickFile").onclick = async () => {
      try {
        const res = await window.pywebview.api.pick_gguf_file();
        const filePath = typeof res === "string" ? res : Array.isArray(res) ? res[0] : "";
        if (filePath) {
          $("pModel").value = filePath;
          upd();
          const t4Btn = document.querySelector('[data-tab="t4"]') || Array.from(document.querySelectorAll("button, .tab-btn, nav a, nav div")).find(el => el.textContent.includes("Verlauf"));
          if (t4Btn) t4Btn.click();
        }
      } catch (e) {
        $("ggufStatus").textContent = "Fehler: " + e;
      }
    };
  }

  if ($("btnPickGguf")) {'''
    h = h.replace('  if ($("btnPickGguf")) {', file_js, 1)
    p_html.write_text(h, "utf-8")

print("Direkte GGUF-Dateiauswahl eingebaut!")
