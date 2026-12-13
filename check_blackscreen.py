import pathlib, py_compile, subprocess

# 1. Alte hängende app.py-Prozesse beenden (ohne das aktuelle Skript zu treffen)
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. Syntax von app.py prüfen
try:
    py_compile.compile("app.py", doraise=True)
    print("app.py Syntax: OK")
except Exception as e:
    print("FEHLER in app.py:", e)
    raise SystemExit(1)

# 3. index.html auf Vollständigkeit prüfen
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8") if p_html.exists() else ""
print(f"index.html Größe: {len(h)} Zeichen | </html> vorhanden: {'</html>' in h.lower()}")

if len(h) < 1000 or "</html>" not in h.lower():
    print("WARNUNG: index.html ist unvollständig!")
