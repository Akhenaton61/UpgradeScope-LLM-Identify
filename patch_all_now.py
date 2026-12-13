import pathlib, re, py_compile, subprocess

# 1. Alte app.py-Instanz sauber beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_app = pathlib.Path("app.py")
src = p_app.read_text("utf-8")

# 2. Quoting-Fix für Pfade mit Leerzeichen ("D:\Ollama Modelle\...") beim Serverstart
src = src.replace(
    'subprocess.Popen(f\'start "UpgradeScope llama-server" cmd /k {cmd}\', shell=True)',
    'subprocess.Popen(f\'start "UpgradeScope llama-server" cmd /k "{cmd}"\', shell=True)'
)

# 3. GGUF-Scanner reparieren, damit alle .gguf-Dateien inkl. Qwen4 & MiniCPM-V angezeigt werden
m_fn = re.search(r"def (scan_gguf\w*)\(self", src)
fn_name = m_fn.group(1) if m_fn else "scan_gguf_folder"

new_scan_fn = f'''    def {fn_name}(self, ordner=""):
        import pathlib, re
        ziel = pathlib.Path((ordner or r"D:\\Ollama Modelle").strip().strip('"'))
        if not ziel.exists() or not ziel.is_dir():
            return {{"ok": False, "error": f"Ordner nicht gefunden: {{ziel}}", "dateien": [], "files": []}}

        gefunden = []
        for fp in sorted(ziel.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() != ".gguf":
                continue
            try:
                size_gb = round(fp.stat().st_size / (1024 ** 3), 2)
                name = fp.name
                m_quant = re.search(r"(IQ[1-4]_[A-Z]+|Q[2-8]_[0-9A-Z_]+|F16|F32|BF16)", name, re.I)
                quant = m_quant.group(1).upper() if m_quant else "GGUF"
                m_param = re.search(r"(\\d+(?:\\.\\d+)?B)", name, re.I)
                params = m_param.group(1).upper() if m_param else "—"
                ist_mmproj = "mmproj" in name.lower()

                gefunden.append({{
                    "name": name,
                    "pfad": str(fp),
                    "path": str(fp),
                    "groesse_gb": size_gb,
                    "size_gb": size_gb,
                    "quant": quant,
                    "params": params,
                    "typ": "Vision-Projektor (mmproj)" if ist_mmproj else "LLM-Modell",
                    "ist_mmproj": ist_mmproj,
                    "arch": "GGUF"
                }})
            except Exception:
                continue

        return {{
            "ok": True,
            "ordner": str(ziel),
            "anzahl": len(gefunden),
            "dateien": gefunden,
            "files": gefunden
        }}

'''

src, count = re.subn(
    rf"    def {fn_name}\(self.*?(?=\n    def |\nclass |\Z)",
    new_scan_fn,
    src,
    count=1,
    flags=re.S
)

p_app.write_text(src, "utf-8")
py_compile.compile("app.py", doraise=True)
print(f"Patch erfolgreich ({fn_name}, Treffer: {count}) – starte UpgradeScope LLM Identify...")
