import pathlib, py_compile

p = pathlib.Path("app.py")
src = p.read_text("utf-8")

# cmd /k benötigt bei mehreren Pfaden mit Leerzeichen äußere Doppel-Anführungszeichen: cmd /k ""exe" -m "model" ..."
src = src.replace(
    'subprocess.Popen(f\'start "UpgradeScope llama-server" cmd /k {cmd}\', shell=True)',
    'subprocess.Popen(f\'start "UpgradeScope llama-server" cmd /k "{cmd}"\', shell=True)'
)

p.write_text(src, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Quoting-Fix für D:\\Ollama Modelle eingespielt! Starte app.py...")
