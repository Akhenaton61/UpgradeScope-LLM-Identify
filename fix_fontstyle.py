import pathlib

p = pathlib.Path("build_setup_exe.py")
txt = p.read_text("utf-8")
txt = txt.replace("Font.Bold", "FontStyle.Bold")
p.write_text(txt, "utf-8")
print("FontStyle.Bold korrigiert – starte Setup-Build...")
