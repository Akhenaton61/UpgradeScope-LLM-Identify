import pathlib, re, py_compile, subprocess

# 1. Alte app.py-Prozesse beenden
subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

# 2. app.py prüfen
try:
    py_compile.compile("app.py", doraise=True)
    print("1) app.py Syntax: OK")
except Exception as e:
    print("FEHLER in app.py:", e)
    raise SystemExit(1)

# 3. index.html prüfen & reparieren
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# Prüfen ob offene <script>-Tags oder doppelte tab-presets vorhanden sind
open_scripts = len(re.findall(r"<script\b", h, re.I))
close_scripts = len(re.findall(r"</script>", h, re.I))
print(f"2) index.html: {len(h)} Zeichen | <script>: {open_scripts} | </script>: {close_scripts}")

if open_scripts != close_scripts:
    print("WARNUNG: Ungleiche Anzahl von <script>-Tags erkannt – bereinige defekten Script-Block...")
    # Entferne ggf. halb eingefügte Skripte am Ende vor </body>
    h = re.sub(r"<script>\s*window\.addEventListener\(\"DOMContentLoaded\".*?(?=</body>)", "", h, flags=re.S)
    p_html.write_text(h, "utf-8")

# Prüfen ob das Haupt-Container-Div der Tabs noch intakt ist
has_presets = 'id="tab-presets"' in h
has_bench = 'id="tab-bench"' in h
print(f"3) Tabs intakt -> tab-presets: {has_presets} | tab-bench: {has_bench}")
