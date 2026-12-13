import pathlib, re

p = pathlib.Path("index.html")
h = p.read_text("utf-8")

# Alten eingefügten Einzeiler-Block entfernen, falls er im ersten <script> gelandet ist
h = re.sub(r'\(function\(\)\{const \$=i=>document\.getElementById\(i\);function upd\(\).*?\}\)\(\);', '', h, flags=re.S)

clean_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  function upd() {
    if (!$("cliOut") || !$("presetOut")) return;
    const m = $("pModel").value.trim();
    const s = $("pSplit").value.trim();
    const c = Number($("pCtx").value) || 32768;
    const g = Number($("pNgl").value) || 99;
    const fa = $("pFa") && $("pFa").checked;
    $("cliOut").textContent = `llama-server -m "${m}" -c ${c} -ngl ${g} --tensor-split ${s}${fa ? " -fa" : ""} --host 127.0.0.1 --port 8080`;
    $("presetOut").textContent = JSON.stringify({
      model: m,
      ctx_size: c,
      n_gpu_layers: g,
      tensor_split: s,
      flash_attn: !!fa
    }, null, 2);
  }

  ["pModel", "pSplit", "pCtx", "pNgl", "pFa"].forEach(id => {
    if ($(id)) {
      $(id).addEventListener("input", upd);
      $(id).addEventListener("change", upd);
    }
  });

  if ($("btnCopyCli")) {
    $("btnCopyCli").onclick = () => {
      navigator.clipboard.writeText($("cliOut").textContent);
      $("btnCopyCli").textContent = "Kopiert!";
      setTimeout(() => $("btnCopyCli").textContent = "CLI kopieren", 1500);
    };
  }

  if ($("btnScanGguf")) {
    $("btnScanGguf").onclick = async () => {
      const dir = $("ggufDir").value.trim();
      $("ggufStatus").textContent = "Scanne " + dir + " ...";
      try {
        const res = await window.pywebview.api.scan_gguf_folder(dir);
        const list = Array.isArray(res) ? res : (res.files || []);
        $("ggufTableWrap").innerHTML = list.length
          ? list.map(x => `<div style="padding:6px 0;border-bottom:1px solid #21262d">${x.name || x.file || x} — <b>${Number(x.size_gb || 0).toFixed(2)} GB</b></div>`).join("")
          : "Keine .gguf-Dateien gefunden.";
        $("ggufStatus").textContent = `Fertig (${list.length} Dateien).`;
      } catch (e) {
        $("ggufStatus").textContent = "Fehler: " + e;
      }
    };
  }

  if ($("btnSavePreset")) {
    $("btnSavePreset").onclick = async () => {
      try {
        await window.pywebview.api.save_preset_with_backup(JSON.parse($("presetOut").textContent));
        $("btnSavePreset").textContent = "Gespeichert!";
        setTimeout(() => $("btnSavePreset").textContent = "presets.json speichern", 1500);
      } catch (e) {
        alert("Fehler beim Speichern: " + e);
      }
    };
  }

  upd();
});
</script>
"""

if "window.pywebview.api.scan_gguf_folder" not in h:
    h = h.replace("</body>", clean_js + "\n</body>")

p.write_text(h, "utf-8")
print("Bereinigt und neu verknuepft!")
