import pathlib, re

h = pathlib.Path("index.html").read_text("utf-8")
scripts = re.findall(r"<script[^>]*>(.*?)</script>", h, flags=re.S)
print("Anzahl <script>-Blöcke:", len(scripts))
if scripts:
    s0 = scripts[0]
    print("--- ERSTER SCRIPT-BLOCK (erste 40 Zeilen) ---")
    for i, line in enumerate(s0.splitlines()[:40], 1):
        print(f"{i:02d}: {line}")
    print("--- ERSTER SCRIPT-BLOCK (letzte 25 Zeilen) ---")
    lines = s0.splitlines()
    for i, line in enumerate(lines[-25:], max(1, len(lines)-24)):
        print(f"{i:02d}: {line}")
