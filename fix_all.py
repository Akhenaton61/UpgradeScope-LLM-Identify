import pathlib, py_compile

# 1. index.html: letztes <script> sauber und fehlerfrei neu schreiben
p = pathlib.Path("index.html")
h = p.read_text("utf-8")

start_scr = h.rfind("<script>")
end_body = h.rfind("</body>")

clean_script = """<script>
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
    $("presetOut").textContent = JSON.stringify({ model: m, ctx_size: c, n_gpu_layers: g, tensor_split: s, flash_attn: !!fa }, null, 2);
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

  if ($("btnPickGguf")) {
    $("btnPickGguf").onclick = async () => {
      $("ggufStatus").textContent = "Öffne Windows-Ordnerdialog...";
      try {
        const res = await window.pywebview.api.pick_folder();
        const path = typeof res === "string" ? res : Array.isArray(res) ? res[0] : (res && (res.path || res.folder || res.dir));
        if (path) {
          $("ggufDir").value = path;
          if ($("btnScanGguf")) $("btnScanGguf").click();
        } else {
          $("ggufStatus").textContent = "Auswahl abgebrochen.";
        }
      } catch (e) {
        $("ggufStatus").textContent = "Fehler: " + e;
      }
    };
  }

  if ($("btnScanGguf")) {
    $("btnScanGguf").onclick = async () => {
      const dir = $("ggufDir").value.trim();
      $("ggufStatus").textContent = "Scanne " + dir + " ...";
      try {
        const res = await window.pywebview.api.scan_gguf_folder(dir);
        const list = Array.isArray(res) ? res : (res && res.files ? res.files : []);
        const wrap = $("ggufTableWrap");
        wrap.innerHTML = "";
        if (!list.length) {
          wrap.textContent = "Keine .gguf-Dateien gefunden (auch in Unterordnern gesucht).";
        } else {
          list.forEach(x => {
            const name = x.name || x.file || String(x);
            const fullPath = x.path || (dir.replace(/[\\/]+$/, "") + "\\\\" + name);
            const gb = Number(x.size_gb || (x.size ? x.size / (1024 ** 3) : 0)).toFixed(2);
            const row = document.createElement("div");
            row.style.cssText = "display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid #21262d";
            const info = document.createElement("span");
            info.innerHTML = `${name} — <b>${gb} GB</b>`;
            const btn = document.createElement("button");
            btn.className = "btn";
            btn.textContent = "In CLI laden";
            btn.onclick = () => {
              $("pModel").value = fullPath;
              upd();
              const t4Btn = document.querySelector('[data-tab="t4"]') || Array.from(document.querySelectorAll("button, .tab-btn, nav a, nav div")).find(el => el.textContent.includes("Verlauf"));
              if (t4Btn) t4Btn.click();
            };
            row.append(info, btn);
            wrap.appendChild(row);
          });
        }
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

if start_scr != -1 and end_body != -1 and start_scr < end_body:
    h = h[:start_scr] + clean_script + h[end_body:]
    p.write_text(h, "utf-8")

py_compile.compile("app.py", doraise=True)
print("ALLES SAUBER REPARIERT!")
