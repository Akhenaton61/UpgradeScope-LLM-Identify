import io, os, pathlib, zipfile, subprocess, base64

root = pathlib.Path.cwd()
desktop = pathlib.Path.home() / "Desktop"
out_exe = pathlib.Path(r"D:\vram-rechner") / "UpgradeScope_LLM_Identify_Setup.exe"

# 1. Projektdateien in ein ZIP-Archiv im Speicher packen
mem_zip = io.BytesIO()
skip_dirs = {"build", "dist", "__pycache__", ".git", ".venv", "venv", "node_modules"}
file_count = 0

with zipfile.ZipFile(mem_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    for item in root.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(root)
        if any(part in skip_dirs or part.startswith("_backup") for part in rel.parts):
            continue
        if item.name.endswith("_Setup.exe"):
            continue
        zf.write(item, arcname=str(rel))
        file_count += 1

with zipfile.ZipFile(mem_zip, "a", compression=zipfile.ZIP_DEFLATED) as _zfx:
    for _fn in ("app.ico", "logo.png"):
        _fp = root / _fn
        if _fp.exists() and _fn not in _zfx.namelist():
            _zfx.write(_fp, _fn)
            print("Asset ins Setup gepackt:", _fn)
payload_zip = pathlib.Path(os.environ.get("TEMP", ".")) / "UpgradeScope_payload.zip"
payload_zip.write_bytes(mem_zip.getvalue())
dist_dir = root / "dist"
with zipfile.ZipFile(mem_zip, "a", compression=zipfile.ZIP_DEFLATED) as _zfx:
    if (dist_dir / "UpgradeScope_LLM_Identify.exe").is_file():
        _zfx.write(dist_dir / "UpgradeScope_LLM_Identify.exe", arcname="UpgradeScope_LLM_Identify.exe")
        file_count += 1
    elif (dist_dir / "UpgradeScope_LLM_Identify" / "UpgradeScope_LLM_Identify.exe").is_file():
        _sub = dist_dir / "UpgradeScope_LLM_Identify"
        for _f in _sub.rglob("*"):
            if _f.is_file():
                _zfx.write(_f, arcname=str(_f.relative_to(_sub)))
                file_count += 1
    else:
        raise FileNotFoundError("Standalone-EXE in dist/ nicht gefunden!")
print(f"Gepackte Projektdateien (inkl. Standalone-EXE): {file_count}")
payload_zip.write_bytes(mem_zip.getvalue())

# 2. C#-Installer-Assistenten mit .NET csc.exe kompilieren
cs_code = r'''
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;

namespace UpgradeScopeSetup {
    static class Program {
        // Payload wird als binaere .NET-Ressource eingebettet

        [STAThread]
        static void Main() {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);

            Form dlg = new Form();
            dlg.Text = "UpgradeScope LLM Identify - Setup";
            dlg.Size = new Size(520, 270);
            dlg.StartPosition = FormStartPosition.CenterScreen;
            dlg.FormBorderStyle = FormBorderStyle.FixedDialog;
            dlg.MaximizeBox = false;
            dlg.BackColor = Color.FromArgb(13, 17, 23);
            dlg.ForeColor = Color.FromArgb(230, 237, 243);

            Label lblTitle = new Label();
            lblTitle.Text = "UpgradeScope LLM Identify installieren";
            lblTitle.Font = new Font("Segoe UI", 13, FontStyle.Bold);
            lblTitle.ForeColor = Color.FromArgb(0, 212, 255);
            lblTitle.SetBounds(20, 16, 460, 28);

            Label lblSub = new Label();
            lblSub.Text = "Zielordner für die Installation auf diesem PC / Laptop wählen:";
            lblSub.Font = new Font("Segoe UI", 9.5f);
            lblSub.SetBounds(20, 48, 460, 22);

            TextBox txtDir = new TextBox();
            string defaultDir = Path.Combine(
                Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                "UpgradeScope_LLM_Identify"
            );
            txtDir.Text = defaultDir;
            txtDir.Font = new Font("Segoe UI", 9.5f);
            txtDir.BackColor = Color.FromArgb(22, 27, 34);
            txtDir.ForeColor = Color.White;
            txtDir.SetBounds(20, 74, 365, 26);

            Button btnBrowse = new Button();
            btnBrowse.Text = "Ordner...";
            btnBrowse.BackColor = Color.FromArgb(33, 38, 45);
            btnBrowse.ForeColor = Color.White;
            btnBrowse.FlatStyle = FlatStyle.Flat;
            btnBrowse.SetBounds(395, 73, 90, 28);
            btnBrowse.Click += (s, e) => {
                using (var fbd = new FolderBrowserDialog()) {
                    fbd.SelectedPath = txtDir.Text;
                    if (fbd.ShowDialog() == DialogResult.OK) txtDir.Text = fbd.SelectedPath;
                }
            };

            CheckBox chkDesktop = new CheckBox();
            chkDesktop.Text = "Desktop-Verknüpfung erstellen";
            chkDesktop.Checked = true;
            chkDesktop.SetBounds(20, 110, 240, 22);

            CheckBox chkStart = new CheckBox();
            chkStart.Text = "Startmenü-Eintrag erstellen";
            chkStart.Checked = true;
            chkStart.SetBounds(265, 110, 220, 22);

            ProgressBar bar = new ProgressBar();
            bar.SetBounds(20, 142, 465, 18);

            Label lblStatus = new Label();
            lblStatus.Text = "Bereit zur Installation.";
            lblStatus.ForeColor = Color.FromArgb(139, 148, 158);
            lblStatus.SetBounds(20, 165, 465, 22);

            Button btnInstall = new Button();
            btnInstall.Text = "Jetzt installieren";
            btnInstall.BackColor = Color.FromArgb(35, 134, 54);
            btnInstall.ForeColor = Color.White;
            btnInstall.FlatStyle = FlatStyle.Flat;
            btnInstall.SetBounds(265, 194, 130, 32);

            Button btnClose = new Button();
            btnClose.Text = "Schließen";
            btnClose.BackColor = Color.FromArgb(33, 38, 45);
            btnClose.ForeColor = Color.White;
            btnClose.FlatStyle = FlatStyle.Flat;
            btnClose.SetBounds(405, 194, 80, 32);
            btnClose.Click += (s, e) => dlg.Close();

            btnInstall.Click += (s, e) => {
                try {
                    btnInstall.Enabled = false;
                    string target = txtDir.Text.Trim();
    
                if (string.IsNullOrEmpty(target)) target = defaultDir;
                lblStatus.Text = "Alte Version wird bereinigt...";
                Application.DoEvents();
                try {
                    ProcessStartInfo psiClean = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \"Get-CimInstance Win32_Process | Where-Object { $_.Name -notlike '*Setup*' -and ($_.CommandLine -like '*UpgradeScope_LLM_Identify*' -or $_.CommandLine -like '*vram-rechner*app.py*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }\"");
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
                    Directory.CreateDirectory(target);
                    bar.Value = 25;
                    lblStatus.Text = "Entpacke Programmdateien...";
                    Application.DoEvents();

                    byte[] zipBytes;
            using (Stream resStream = Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip")) {
                if (resStream == null) throw new Exception("Eingebettete Setup-Daten (payload.zip) nicht gefunden!");
                using (MemoryStream ms = new MemoryStream()) {
                    resStream.CopyTo(ms);
                    zipBytes = ms.ToArray();
                }
            }
                    string tmpZip = Path.Combine(Path.GetTempPath(), "us_llm_identify_setup.zip");
                    File.WriteAllBytes(tmpZip, zipBytes);

                    using (ZipArchive archive = ZipFile.OpenRead(tmpZip)) {
                        int total = Math.Max(1, archive.Entries.Count);
                        int idx = 0;
                        foreach (ZipArchiveEntry entry in archive.Entries) {
                            idx++;
                            string destPath = Path.Combine(target, entry.FullName.Replace('/', Path.DirectorySeparatorChar));
                            if (string.IsNullOrEmpty(entry.Name)) {
                                Directory.CreateDirectory(destPath);
                            } else {
                                Directory.CreateDirectory(Path.GetDirectoryName(destPath));
                                entry.ExtractToFile(destPath, true);
                            }
                            bar.Value = 25 + (int)((idx / (double)total) * 50);
                            Application.DoEvents();
                        }
                    }
                    try { File.Delete(tmpZip); } catch {}

                    string vbsPath = Path.Combine(target, "Start_App.vbs");
                    string exeTarget = Path.Combine(target, "UpgradeScope_LLM_Identify.exe").Replace("\"", "\"\"");
            string pyTarget = Path.Combine(target, "app.py").Replace("\"", "\"\"");
            string vbsContent =
                "Set WshShell = CreateObject(\"WScript.Shell\")\r\n" +
                "Set fso = CreateObject(\"Scripting.FileSystemObject\")\r\n" +
                "WshShell.CurrentDirectory = \"" + target.Replace("\"", "\"\"") + "\"\r\n" +
                "If fso.FileExists(\"" + exeTarget + "\") Then\r\n" +
                "  WshShell.Run \"cmd /c set WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--disable-gpu && start \"\"\"\" \"\"" + exeTarget + "\"\"\", 0, False\r\n" +
                "Else\r\n" +
                "  WshShell.Run \"cmd /c set WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--disable-gpu && start \"\"\"\" pythonw \"\"" + pyTarget + "\"\"\", 0, False\r\n" +
                "End If\r\n";
            File.WriteAllText(vbsPath, vbsContent, System.Text.Encoding.Default);

                    string uninstBat = Path.Combine(target, "Deinstallieren.bat");
                    File.WriteAllText(uninstBat, "@echo off\r\ntimeout /t 1 /nobreak >nul\r\nrmdir /s /q \"" + target + "\"\r\ndel \"%USERPROFILE%\\Desktop\\UpgradeScope LLM Identify.lnk\" >nul 2>&1\r\n", System.Text.Encoding.Default);

                    bar.Value = 85;
                    lblStatus.Text = "Erstelle Verknüpfungen...";
                    Application.DoEvents();

                    string psScript =
                        "$pyw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source; if (-not $pyw) { $pyw = 'pythonw.exe' }; $ws = New-Object -ComObject WScript.Shell; " +
                        (chkDesktop.Checked ? "$sc = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\\UpgradeScope LLM Identify.lnk'); $sc.TargetPath = 'wscript.exe'; $sc.Arguments = '\"" + vbsPath + "\"'; $sc.WorkingDirectory = '" + target + "'; $sc.IconLocation = '" + target + "\\app.ico,0'; $sc.Save(); ie4uinit.exe -show; " : "") +
                        (chkStart.Checked ? "$sm = Join-Path ([Environment]::GetFolderPath('StartMenu')) 'Programs\\UpgradeScope LLM Identify'; New-Item -ItemType Directory -Force -Path $sm | Out-Null; $sc2 = $ws.CreateShortcut((Join-Path $sm 'UpgradeScope LLM Identify.lnk')); $sc2.TargetPath = 'wscript.exe'; $sc2.Arguments = '\"" + vbsPath + "\"'; $sc2.WorkingDirectory = '" + target + "'; $sc2.IconLocation = '" + target + "\\app.ico,0'; $sc2.Save(); ie4uinit.exe -show; " : "");

                    ProcessStartInfo psi = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \"" + psScript.Replace("\"", "\\\"") + "\"");
                    psi.CreateNoWindow = true;
                    psi.UseShellExecute = false;
                    Process p = Process.Start(psi);
                    if (p != null) p.WaitForExit(8000);

                    bar.Value = 100;
                    lblStatus.Text = "Installation erfolgreich abgeschlossen!";
                    MessageBox.Show("UpgradeScope LLM Identify wurde installiert unter:\n" + target, "Fertig", MessageBoxButtons.OK, MessageBoxIcon.Information);
                } catch (Exception ex) {
                    btnInstall.Enabled = true;
                    lblStatus.Text = "Fehler bei der Installation.";
                    MessageBox.Show(ex.Message, "Installationsfehler", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            };


            Button btnUninstall = new Button();
            btnUninstall.Text = "Deinstallieren";
            btnUninstall.Size = new Size(115, btnInstall.Height);
            btnUninstall.Location = new Point(btnInstall.Right + 10, btnInstall.Top);
            btnUninstall.FlatStyle = FlatStyle.Flat;
            btnUninstall.BackColor = Color.FromArgb(150, 45, 45);
            btnUninstall.ForeColor = Color.White;
            if (btnClose.Left < btnUninstall.Right + 10) {
                btnClose.Left = btnUninstall.Right + 10;
                if (dlg.ClientSize.Width < btnClose.Right + 20) {
                    dlg.ClientSize = new Size(btnClose.Right + 20, dlg.ClientSize.Height);
                }
            }
            btnUninstall.Click += (senderU, argsU) => {
                string target = txtDir.Text.Trim();
                if (string.IsNullOrEmpty(target)) target = defaultDir;
                try {
                    ProcessStartInfo psiClean = new ProcessStartInfo("powershell", "-NoProfile -ExecutionPolicy Bypass -Command \"Get-CimInstance Win32_Process | Where-Object { $_.Name -notlike '*Setup*' -and ($_.CommandLine -like '*UpgradeScope_LLM_Identify*' -or $_.CommandLine -like '*vram-rechner*app.py*') } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }\"");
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
            dlg.Controls.AddRange(new Control[] { lblTitle, lblSub, txtDir, btnBrowse, chkDesktop, chkStart, bar, lblStatus, btnInstall, btnUninstall, btnClose });
            Application.Run(dlg);
        }
    }
}
'''

cs_file = root / "_installer_builder.cs"
cs_file.write_text(cs_code, encoding="utf-8")

csc = pathlib.Path(r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe")
cmd = [
    str(csc),
    f"/resource:{payload_zip},payload.zip",
    "/nologo",
    "/target:winexe",
        r"/win32icon:D:\vram-rechner\vram-rechner\app.ico",
    "/reference:System.Windows.Forms.dll",
    "/reference:System.Drawing.dll",
    "/reference:System.IO.Compression.dll",
    "/reference:System.IO.Compression.FileSystem.dll",
    f"/out:{out_exe}",
    str(cs_file)
]
res = subprocess.run(cmd, capture_output=True)
res.stdout = res.stdout.decode('cp1252', errors='replace')
res.stderr = res.stderr.decode('cp1252', errors='replace')
cs_file.unlink(missing_ok=True)
if res.returncode != 0:
    print("CSC Fehler:", res.stdout, res.stderr)
    raise SystemExit(1)

print("Installer erstellt unter:", out_exe)
