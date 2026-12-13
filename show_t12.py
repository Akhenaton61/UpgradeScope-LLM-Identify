import pathlib, re
h = pathlib.Path("index.html").read_text("utf-8")
for sec in ["t1", "t2"]:
    m = re.search(rf'<section[^>]*id="{sec}"[^>]*>.*?</section>', h, flags=re.S)
    print(f"=== {sec.upper()} ===")
    print(m.group(0) if m else "Nicht gefunden")
