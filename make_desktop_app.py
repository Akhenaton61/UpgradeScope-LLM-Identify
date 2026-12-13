import pathlib, py_compile, subprocess, shutil, sys

root = pathlib.Path.cwd()
print("Arbeitsordner:", root)

# 1. Alte app.py-Prozesse sauber beenden
subprocess.run([
    "powershell", "-NoProfile", "-Command",
    "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"
], capture_output=True)

# 2. app.py prüfen
p_app = root / "app.py"
if not p_app.exists():
    print("FEHLER: app.py nicht gefunden in", root)
    sys.exit(1)

try:
    py_compile.compile(str(p_app), doraise=True)
    print("1) app.py Syntax: OK")
except Exception as e:
    print("FEHLER in app.py:", e)
    sys.exit(1)

# 3. index.html prüfen & falls nötig bereinigen
p_html = root / "index.html"
if p_html.exists():
    h = p_html.read_text("utf-8")
    import re
    open_s = len(re.findall(r"<script\b", h, re.I))
    close_s = len(re.findall(r"</script>", h, re.I))
    print(f"2) index.html: {len(h)} Zeichen | <script>: {open_s} | </script>: {close_s}")
    if open_s != close_s:
        h = re.sub(r"<script>\s*window\.addEventListener\(\"DOMContentLoaded\".*?(?=</body>)", "", h, flags=re.S)
        p_html.write_text(h, "utf-8")
        print("   -> Script-Block bereinigt.")

# 4. Echte Desktop-App-Verknüpfung + .bat / .vbs Launcher anlegen
desktop = pathlib.Path.home() / "Desktop"
vbs_path = root / "UpgradeScope_LLM_Identify_App.vbs"
vbs_code = f'''Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "{str(root)}"
WshShell.Run "cmd /c set WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--disable-gpu && start """" pythonw ""{str(p_app)}""", 0, False
'''
vbs_path.write_text(vbs_code, encoding="ansi")

# Desktop-Verknüpfung (.lnk) über PowerShell erzeugen
lnk_path = desktop / "UpgradeScope LLM Identify.lnk"
ps_lnk = f'''
$ws = New-Object -ComObject WScript.Shell
$sc = $ws.CreateShortcut("{str(lnk_path)}")
$sc.TargetPath = "wscript.exe"
$sc.Arguments = '"{str(vbs_path)}"'
$sc.WorkingDirectory = "{str(root)}"
$sc.Description = "UpgradeScope LLM Identify Desktop App"
$sc.Save()
'''
subprocess.run(["powershell", "-NoProfile", "-Command", ps_lnk], capture_output=True)
print("3) Desktop-App Verknüpfung angelegt:", lnk_path)
