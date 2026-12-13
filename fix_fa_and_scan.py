import pathlib, re, py_compile, subprocess

# 1. Laufende app.py-Prozesse beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_app = pathlib.Path("app.py")
p_html = pathlib.Path("index.html")
app_src = p_app.read_text("utf-8")
html_src = p_html.read_text("utf-8")

# 2. Fix für "-fa" -> "-fa on" in index.html (für llama.cpp b12977+)
html_src = html_src.replace('? " -fa" : ""', '? " -fa on" : ""')
html_src = html_src.replace('"-fa" : ""', '"-fa on" : ""')
html_src = html_src.replace(' -fa --host', ' -fa on --host')
p_html.write_text(html_src, "utf-8")
print("1) CLI-Flag '-fa on' in index.html aktualisiert.")

# 3. Exakten API-Funktionsnamen aus index.html auslesen & alle gängigen Rückgabe-Keys liefern
m_api = re.search(r"window\.pywebview\.api\.(scan\w*|find_gguf\w*|list_gguf\w*)\(", html_src)
api_fn = m_api.group(1) if m_api else "scan_gguf_folder"
print("2) GGUF-API-Aufruf in index.html gefunden:", api_fn)

scan_impl = f'''    def {api_fn}(self, ordner=""):
        import pathlib, re
        ziel = pathlib.Path((ordner or r"D:\\Ollama Modelle").strip().strip('"'))
        if not ziel.exists() or not ziel.is_dir():
            return {{"ok": False, "error": f"Ordner nicht gefunden: {{ziel}}", "items": [], "models": [], "dateien": [], "files": [], "results": []}}

        gefunden = []
        for fp in sorted(ziel.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() != ".gguf":
                continue
            try:
                size_bytes = fp.stat().st_size
                size_gb = round(size_bytes / (1024 ** 3), 2)
                name = fp.name
                m_quant = re.search(r"(IQ[1-4]_[A-Z]+|Q[2-8]_[0-9A-Z_]+|F16|F32|BF16)", name, re.I)
                quant = m_quant.group(1).upper() if m_quant else "GGUF"
                m_param = re.search(r"(\\d+(?:\\.\\d+)?B)", name, re.I)
                params = m_param.group(1).upper() if m_param else "—"
                ist_mmproj = "mmproj" in name.lower()

                item = {{
                    "name": name,
                    "filename": name,
                    "datei": name,
                    "pfad": str(fp),
                    "path": str(fp),
                    "full_path": str(fp),
                    "groesse_gb": size_gb,
                    "size_gb": size_gb,
                    "size": size_bytes,
                    "quant": quant,
                    "quantization": quant,
                    "params": params,
                    "parameters": params,
                    "typ": "Vision-Projektor (mmproj)" if ist_mmproj else "LLM-Modell",
                    "type": "mmproj" if ist_mmproj else "model",
                    "ist_mmproj": ist_mmproj,
                    "arch": "GGUF"
                }}
                gefunden.append(item)
            except Exception:
                continue

        return {{
            "ok": True,
            "ordner": str(ziel),
            "count": len(gefunden),
            "anzahl": len(gefunden),
            "items": gefunden,
            "models": gefunden,
            "dateien": gefunden,
            "files": gefunden,
            "results": gefunden
        }}

'''

if f"def {api_fn}(" in app_src:
    app_src = re.sub(
        rf"    def {api_fn}\(self.*?(?=\n    def |\nclass |\Z)",
        lambda m: scan_impl,
        app_src,
        count=1,
        flags=re.S
    )
else:
    app_src = app_src.replace("    def pick_gguf_file(", scan_impl + "    def pick_gguf_file(", 1)

p_app.write_text(app_src, "utf-8")
py_compile.compile("app.py", doraise=True)
print("3) app.py erfolgreich kompiliert – starte UpgradeScope LLM Identify...")
