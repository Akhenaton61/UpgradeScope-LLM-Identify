import pathlib, subprocess

p = pathlib.Path("build_setup_exe.py")
src = p.read_text("utf-8")

src = src.replace(
    "res = subprocess.run(cmd, capture_output=True, text=True)",
    "res = subprocess.run(cmd, capture_output=True)\n    res.stdout = res.stdout.decode('cp1252', errors='replace')\n    res.stderr = res.stderr.decode('cp1252', errors='replace')"
)
p.write_text(src, "utf-8")
