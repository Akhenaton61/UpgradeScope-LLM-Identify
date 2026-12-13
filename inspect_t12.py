import pathlib, re

h = pathlib.Path("index.html").read_text("utf-8")
for sec in ["t1", "t2"]:
    m = re.search(rf'<section[^>]*id="{sec}"[^>]*>.*?</section>', h, flags=re.S)
    print(f"=== {sec.upper()} HTML ===")
    print(m.group(0) if m else "Nicht gefunden")

app = pathlib.Path("app.py").read_text("utf-8")
for fn in ["get_live_gpus", "get_vram_processes", "check_tdr_delay"]:
    m = re.search(rf"    def {fn}\(.*?(?=\n    def |\nclass |\Z)", app, flags=re.S)
    print(f"=== {fn} ===")
    print(m.group(0) if m else "Nicht gefunden")
