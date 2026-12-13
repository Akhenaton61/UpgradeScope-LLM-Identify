import pathlib, re, py_compile, subprocess

subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*app.py*' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"], capture_output=True)

p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# 1. Reasoning-Content im Benchmark-Output sauber anzeigen statt rohem JSON
old_extract = 'const text = data.choices?.[0]?.message?.content || JSON.stringify(data, null, 2);'
new_extract = '''const msgObj = data.choices?.[0]?.message || {};
      const text = msgObj.content
        ? msgObj.content
        : (msgObj.reasoning_content ? `[Thinking / Reasoning]\\n${msgObj.reasoning_content}` : JSON.stringify(data, null, 2));'''

if old_extract in h:
    h = h.replace(old_extract, new_extract, 1)

# 2. Kontext-Slider auf 2k..128k (fein) bis 1M (1048576) erweitern
if 'id="rngCtx"' in h and 'id="rngCtxMega"' not in h:
    h = h.replace(
        '<input type="range" id="rngCtx" min="2048" max="65536" step="2048" value="16384" style="width:100%;accent-color:#00d4ff;cursor:pointer">',
        '<input type="range" id="rngCtxMega" min="0" max="1000" step="1" value="125" style="width:100%;accent-color:#00d4ff;cursor:pointer">'
    )
    mega_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);
  const ctxInp = $("pCtx");
  const rngMega = $("rngCtxMega");
  const lbl = $("lblCtxSlider");
  if (!ctxInp || !rngMega) return;

  function posToCtx(pos) {
    pos = Number(pos);
    if (pos <= 500) return Math.max(2048, Math.round((2048 + (pos / 500) * (131072 - 2048)) / 2048) * 2048);
    if (pos <= 750) return Math.round((131072 + ((pos - 500) / 250) * (262144 - 131072)) / 8192) * 8192;
    return Math.round((262144 + ((pos - 750) / 250) * (1048576 - 262144)) / 32768) * 32768;
  }
  function ctxToPos(c) {
    c = Math.max(2048, Math.min(1048576, Number(c) || 8192));
    if (c <= 131072) return Math.round(((c - 2048) / (131072 - 2048)) * 500);
    if (c <= 262144) return Math.round(500 + ((c - 131072) / (262144 - 131072)) * 250);
    return Math.round(750 + ((c - 262144) / (1048576 - 262144)) * 250);
  }
  function fmt(c) { return c >= 1048576 ? "1M" : Math.round(c / 1024) + "k"; }

  rngMega.oninput = () => {
    const v = posToCtx(rngMega.value);
    ctxInp.value = v;
    if (lbl) lbl.textContent = fmt(v) + (v > 131072 ? " (Ultra)" : "");
    ctxInp.dispatchEvent(new Event("input", { bubbles: true }));
  };
  ctxInp.addEventListener("input", () => {
    const v = parseInt(ctxInp.value, 10) || 8192;
    rngMega.value = ctxToPos(v);
    if (lbl) lbl.textContent = fmt(v) + (v > 131072 ? " (Ultra)" : "");
  });
  rngMega.value = ctxToPos(ctxInp.value);
  if (lbl) lbl.textContent = fmt(parseInt(ctxInp.value, 10) || 8192);
});
</script>
"""
    h = h.replace("</body>", mega_js + "\n</body>")

p_html.write_text(h, "utf-8")
py_compile.compile("app.py", doraise=True)
print("Reasoning-Anzeige & 1M-Kontext-Slider aktiviert!")
