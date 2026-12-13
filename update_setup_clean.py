import ast, base64, pathlib, re

proj = pathlib.Path(r"D:\vram-rechner\vram-rechner")
logo_png = proj / "logo.png"
ico_path = proj / "app.ico"

# 1. Echtes PNG-Logo in index.html einbetten
b64 = base64.b64encode(logo_png.read_bytes()).decode("ascii")
logo_html = f'<img src="data:image/png;base64,{b64}" alt="UpgradeScope Logo" style="height:28px;width:28px;border-radius:6px;object-fit:contain;display:block">'
for hf in proj.rglob("index.html"):
    if any(p in {"build", "dist", "__pycache__", ".venv", "venv"} for p in hf.parts):
        continue
    txt = hf.read_text("utf-8")
    new_txt, n = re.subn(r"<img\b[^>]*>", lambda m: logo_html, txt, count=1, flags=re.I)
    if n == 0:
        new_txt, n = re.subn(r"(UpgradeScope\s*LLM\s*Identify)", lambda m: logo_html + "<span>" + m.group(1) + "</span>", txt, count=1)
    hf.write_text(new_txt, "utf-8")
    print("HTML aktualisiert:", hf)

# 2. app.py Syntax prüfen
app_src = (proj / "app.py").read_text("utf-8", errors="replace")
ast.parse(app_src)
print("OK: app.py Syntax ist gültig.")

# 3. build_setup_exe.py gezielt erweitern (Clean-Update, Deinstallieren-Button, Desktop/Startmenü-Icon, Setup-EXE-Icon)
setup_py = proj / "build_setup_exe.py"
s = setup_py.read_text("utf-8", errors="replace")

# 3a. Alte Version vor dem Entpacken sauber beenden & löschen
clean_cs = '''
                if (string.IsNullOrEmpty(target)) target = defaultDir;
                lblStatus.Text = "Alte Version wird bereinigt...";
                Application.DoEvents();
                try {
                    ProcessStartInfo psiClean = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \\"Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*UpgradeScope_LLM_Identify*' -or $_.CommandLine -like '*vram-rechner*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }\\"");
                    psiClean.CreateNoWindow = true;
                    psiClean.UseShellExecute = false;
                    Process pc = Process.Start(psiClean);
                    if (pc != null) pc.WaitForExit(4000);
                } catch { }
                try { if (Directory.Exists(target)) Directory.Delete(target, true); } catch { }
                try {
                    string oldDesk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "UpgradeScope LLM Identify.lnk");
                    if (File.Exists(oldDesk)) File.Delete(oldDesk);
                    string oldSm = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "UpgradeScope LLM Identify");
                    if (Directory.Exists(oldSm)) Directory.Delete(oldSm, true);
                } catch { }'''

if "Alte Version wird bereinigt..." not in s:
    s = s.replace("                if (string.IsNullOrEmpty(target)) target = defaultDir;", clean_cs, 1)

# 3b. Desktop- & Startmenü-Verknüpfungen mit app.ico verknüpfen & Icon-Cache aktualisieren
s = s.replace(
    "$sc.WorkingDirectory = '\" + target + \"'; $sc.Save(); ",
    "$sc.WorkingDirectory = '\" + target + \"'; $sc.IconLocation = '\" + target + \"\\\\app.ico,0'; $sc.Save(); ie4uinit.exe -show; "
)
s = s.replace(
    "$sc2.WorkingDirectory = '\" + target + \"'; $sc2.Save(); ",
    "$sc2.WorkingDirectory = '\" + target + \"'; $sc2.IconLocation = '\" + target + \"\\\\app.ico,0'; $sc2.Save(); ie4uinit.exe -show; "
)

# 3c. Deinstallieren-Button direkt im Setup-Fenster ergänzen
uninstall_ui = '''
            Button btnUninstall = new Button();
            btnUninstall.Text = "Deinstallieren";
            btnUninstall.Size = new Size(115, 34);
            btnUninstall.Location = new Point(btnInstall.Right + 10, btnInstall.Top);
            btnUninstall.FlatStyle = FlatStyle.Flat;
            btnUninstall.BackColor = Color.FromArgb(150, 45, 45);
            btnUninstall.ForeColor = Color.White;
            btnUninstall.Click += (s, e) => {
                string target = txtDir.Text.Trim();
                if (string.IsNullOrEmpty(target)) target = defaultDir;
                try {
                    ProcessStartInfo psiClean = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \\"Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*UpgradeScope_LLM_Identify*' -or $_.CommandLine -like '*vram-rechner*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }\\"");
                    psiClean.CreateNoWindow = true;
                    psiClean.UseShellExecute = false;
                    Process pc = Process.Start(psiClean);
                    if (pc != null) pc.WaitForExit(4000);
                } catch { }
                try { if (Directory.Exists(target)) Directory.Delete(target, true); } catch { }
                try {
                    string oldDesk = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "UpgradeScope LLM Identify.lnk");
                    if (File.Exists(oldDesk)) File.Delete(oldDesk);
                    string oldSm = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "UpgradeScope LLM Identify");
                    if (Directory.Exists(oldSm)) Directory.Delete(oldSm, true);
                } catch { }
                lblStatus.Text = "Deinstallation abgeschlossen.";
                MessageBox.Show("UpgradeScope LLM Identify wurde vollständig entfernt.", "Deinstalliert", MessageBoxButtons.OK, MessageBoxIcon.Information);
            };
            dlg.Controls.AddRange(new Control[] { lblTitle, lblSub, txtDir, btnBrowse, chkDesktop, chkStart, bar, lblStatus, btnInstall, btnUninstall, btnClose });'''

if "btnUninstall" not in s:
    s = s.replace(
        "            dlg.Controls.AddRange(new Control[] { lblTitle, lblSub, txtDir, btnBrowse, chkDesktop, chkStart, bar, lblStatus, btnInstall, btnClose });",
        uninstall_ui,
        1
    )

# 3d. Setup.exe selbst mit app.ico kompilieren
if "/win32icon:" not in s:
    s = s.replace('"/target:winexe",', f'"/target:winexe",\n        r"/win32icon:{ico_path}",', 1)

setup_py.write_text(s, "utf-8")
ast.parse(s)
print("OK: build_setup_exe.py aktualisiert.")
