import pathlib, py_compile, subprocess

# 1. Laufende app.py-Prozesse beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. Syntax & Struktur von app.py und index.html prüfen
p_app = pathlib.Path("app.py")
p_html = pathlib.Path("index.html")

py_compile.compile("app.py", doraise=True)
app_txt = p_app.read_text("utf-8")
html_txt = p_html.read_text("utf-8") if p_html.exists() else ""

print("app.py Zeilen:", len(app_txt.splitlines()), "| create_window vorhanden:", "create_window" in app_txt)
print("index.html Zeichen:", len(html_txt), "| </html> vorhanden:", "</html>" in html_txt.lower())
