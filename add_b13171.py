import pathlib, re, py_compile, subprocess

subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_app = pathlib.Path("app.py")
src = p_app.read_text("utf-8")

new_builds_fn = '''    def list_llama_builds(self):
        import pathlib, re
        builds = []
        seen = set()
        suchorte = [
            pathlib.Path.home() / "AppData" / "Roaming" / "UpgradeScope AI Test" / "engines",
            pathlib.Path.home() / "AppData" / "Roaming" / "UpgradeScope AI" / "engines",
            pathlib.Path(r"D:\\Ollama Modelle")
        ]
        for base in suchorte:
            if not base.exists():
                continue
            for exe in base.rglob("llama-server.exe"):
                key = str(exe.resolve()).lower()
                if key in seen:
                    continue
                seen.add(key)
                m_num = re.search(r"b(\\d+)", exe.parent.name, re.I)
                build_nr = int(m_num.group(1)) if m_num else 0
                quelle = "AppData" if "AppData" in str(exe) else "D:\\Ollama"
                builds.append({
                    "label": f"{exe.parent.name} ({quelle})",
                    "path": str(exe),
                    "build_nr": build_nr
                })
        builds.sort(key=lambda x: x["build_nr"], reverse=True)
        if not builds:
            builds.append({"label": "System PATH (llama-server.exe)", "path": "llama-server.exe"})
        return builds

'''

src_new, count = re.subn(
    r"    def list_llama_builds\(self.*?(?=\n    def )",
    lambda m: new_builds_fn,
    src,
    count=1,
    flags=re.S
)

if count == 0:
    raise RuntimeError("list_llama_builds konnte in app.py nicht gefunden werden.")

p_app.write_text(src_new, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Build-Scanner aktualisiert – vulkan-b13171 steht jetzt ganz oben!")
