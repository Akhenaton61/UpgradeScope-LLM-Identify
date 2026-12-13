import pathlib, re

p = pathlib.Path("build_setup_exe.py")
txt = p.read_text("utf-8")

# Alle bestehenden res.stdout/res.stderr decode-Zeilen entfernen
txt = re.sub(r"\r?\n[ \t]*res\.(stdout|stderr)\s*=\s*res\.\1\.decode\([^\r\n]*\)", "", txt)

# subprocess.run-Zeile sauber mit passender Einrückung ersetzen
pattern = re.compile(r"^([ \t]*)res\s*=\s*subprocess\.run\(cmd[^\r\n]*\)", re.M)
m = pattern.search(txt)
if not m:
    raise RuntimeError("subprocess.run(cmd...) nicht gefunden.")

pad = m.group(1)
replacement = (
    f"{pad}res = subprocess.run(cmd, capture_output=True)\n"
    f"{pad}res.stdout = res.stdout.decode('cp1252', errors='replace')\n"
    f"{pad}res.stderr = res.stderr.decode('cp1252', errors='replace')"
)
txt = pattern.sub(replacement, txt, count=1)
p.write_text(txt, "utf-8")
print("build_setup_exe.py sauber aktualisiert.")
