import pathlib, re, py_compile

p_app = pathlib.Path("app.py")
src = p_app.read_text("utf-8")

# Prüfen, wie die Scan-Funktion in app.py heißt
m_fn = re.search(r"def (scan_gguf\w*)\(self", src)
fn_name = m_fn.group(1) if m_fn else "scan_gguf_folder"
print("Gefundene Scan-Funktion:", fn_name)

new_scan_fn = f'''    def {fn_name}(self, ordner=""):
        import pathlib, re, struct
        ziel = pathlib.Path((ordner or r"D:\\Ollama Modelle").strip().strip('"'))
        if not ziel.exists() or not ziel.is_dir():
            return {{"ok": False, "error": f"Ordner nicht gefunden: {{ziel}}", "dateien": [], "files": []}}

        gefunden = []
        for fp in sorted(ziel.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() != ".gguf":
                continue
            try:
                size_bytes = fp.stat().st_size
                size_gb = round(size_bytes / (1024 ** 3), 2)
                name = fp.name
                low = name.lower()

                # Magic-Bytes kurz prüfen, aber Datei niemals verwerfen
                magic_ok = False
                try:
                    with fp.open("rb") as f:
                        magic_ok = (f.read(4) == b"GGUF")
                except Exception:
                    pass

                # Quantisierung & Parameter aus Dateinamen erkennen
                m_quant = re.search(r"(IQ[1-4]_[A-Z]+|Q[2-8]_[0-9A-Z_]+|F16|F32|BF16)", name, re.I)
                quant = m_quant.group(1).upper() if m_quant else "GGUF"
                m_param = re.search(r"(\\d+(?:\\.\\d+)?B)", name, re.I)
                params = m_param.group(1).upper() if m_param else "—"
                ist_mmproj = "mmproj" in low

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
                    "arch": "GGUF" if magic_ok else "GGUF-Datei"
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

# Bestehende scan_gguf*-Methode in app.py ersetzen
src_new, count = re.subn(
    rf"    def {fn_name}\(self.*?(?=\n    def |\nclass |\Z)",
    new_scan_fn,
    src,
    count=1,
    flags=re.S
)

if count == 0:
    raise RuntimeError(f"Methode {fn_name} konnte in app.py nicht ersetzt werden.")

p_app.write_text(src_new, "utf-8")
py_compile.compile("app.py", doraise=True)
print(f"Erfolgreich gepatcht ({fn_name}) – alle .gguf-Dateien werden jetzt erkannt!")
