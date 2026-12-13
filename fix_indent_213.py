import pathlib, re

p = pathlib.Path("build_setup_exe.py")
lines = p.read_text("utf-8").splitlines()
fixed = []

for i, line in enumerate(lines):
    if "res.stdout = res.stdout.decode" in line or "res.stderr = res.stderr.decode" in line:
        # Gleiche Einrückung wie die vorherige Zeile nutzen
        prev_indent = re.match(r"^([ \t]*)", lines[i - 1]).group(1) if i > 0 else "    "
        fixed.append(prev_indent + line.lstrip())
    else:
        fixed.append(line)

p.write_text("\n".join(fixed) + "\n", "utf-8")
print("Zeilen-Einrückung korrigiert.")
