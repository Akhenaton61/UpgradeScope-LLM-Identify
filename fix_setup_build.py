import pathlib, re, subprocess

p = pathlib.Path("build_setup_exe.py")
src = p.read_text("utf-8")

# Alte fehlerhafte Decode-Zeilen entfernen, falls schon vorhanden
src = re.sub(r"\n[ \t]*res\.(stdout|stderr)\s*=\s*res\.\1\.decode\([^\n]*\)", "", src)

# Mit exakter Einrückung der subprocess.run-Zeile ersetzen
def repl(m):
    indent = m.group(1)
    return (
        f"{indent}res = subprocess.run(cmd, capture_output=True)\n"
        f"{indent}res.stdout = res.stdout.decode('cp1252', errors='replace')\n"
        f"{indent}res.stderr = res.stderr.decode('cp1252', errors='replace')"
    )

src_new, count = re.subn(r"^([ \t]*)res\s*=\s*subprocess\.run\(cmd,\s*capture_output=True,\s*text=True\)\s*$", repl, src, count=1, flags=re.M)
if count == 0:
    raise RuntimeError("subprocess.run-Zeile nicht gefunden.")

p.write_text(src_new, "utf-8")
print("Einrückung repariert, starte Build...")
