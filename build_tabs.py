import re, pathlib
p = pathlib.Path("index.html")
h = p.read_text("utf-8")

def replace_section(src, sec_id, new_html):
    marker = f'id="{sec_id}"'
    idx = src.find(marker)
    if idx == -1:
        return src
    start = src.rfind("<section", 0, idx)
    end = src.find("</section>", idx) + len("</section>")
    return src[:start] + new_html + src[end:]

t3 = '<section class="tab" id="t3"><div class="card"><h2>GGUF-Modellbibliothek</h2><div class="row"><input type="text" id="ggufDir" value="D:\\models" style="flex:1"><button class="btn" id="btnScanGguf">Ordner scannen</button></div><div class="muted" id="ggufStatus" style="margin-top:8px">Bereit.</div></div><div class="card"><h2>Gefundene Modelle</h2><div id="ggufTableWrap" class="muted">Noch kein Scan.</div></div></section>'
t4 = '<section class="tab" id="t4"><div class="card"><h2>llama-server CLI & Presets</h2><div class="grid3"><div><label class="fld">Modell (-m)</label><input type="text" id="pModel" value="D:\\models\\Qwen4-35B-A3B-IQ3_S.gguf" style="width:100%"></div><div><label class="fld">Tensor-Split</label><input type="text" id="pSplit" value="16,11" style="width:100%"></div><div><label class="fld">Kontext / Layers</label><div class="row"><input type="number" id="pCtx" value="32768" style="width:110px"><input type="number" id="pNgl" value="99" style="width:80px"></div></div></div><div class="row" style="margin-top:12px"><label><input type="checkbox" id="pFa" checked> -fa</label><button class="btn" id="btnCopyCli">CLI kopieren</button><button class="btn" id="btnSavePreset">presets.json speichern</button></div></div><div class="card"><h2>Startbefehl</h2><pre id="cliOut" style="white-space:pre-wrap;background:#0d1117;padding:10px;border-radius:8px"></pre></div><div class="card"><h2>presets.json</h2><pre id="presetOut" style="white-space:pre-wrap;background:#0d1117;padding:10px;border-radius:8px"></pre></div></section>'
js = '(function(){const $=i=>document.getElementById(i);function upd(){if(!$("cliOut"))return;const m=$("pModel").value,s=$("pSplit").value,c=$("pCtx").value,g=$("pNgl").value,f=$("pFa").checked?" -fa":"";$("cliOut").textContent=`llama-server -m "${m}" -c ${c} -ngl ${g} --tensor-split ${s}${f} --host 127.0.0.1 --port 8080`;$("presetOut").textContent=JSON.stringify({model:m,ctx_size:+c,n_gpu_layers:+g,tensor_split:s,flash_attn:$("pFa").checked},null,2)}["pModel","pSplit","pCtx","pNgl","pFa"].forEach(i=>$(i)&&$(i).addEventListener("input",upd));if($("btnCopyCli"))$("btnCopyCli").onclick=()=>{navigator.clipboard.writeText($("cliOut").textContent);$("btnCopyCli").textContent="Kopiert!";setTimeout(()=>$("btnCopyCli").textContent="CLI kopieren",1500)};if($("btnScanGguf"))$("btnScanGguf").onclick=async()=>{const d=$("ggufDir").value;$("ggufStatus").textContent="Scanne...";try{const r=await api("scan_gguf",d);const l=Array.isArray(r)?r:(r.files||[]);$("ggufTableWrap").innerHTML=l.length?l.map(x=>`<div>${x.name||x} (${(x.size_gb||0).toFixed(2)} GB)</div>`).join(""):"Keine GGUFs gefunden.";$("ggufStatus").textContent="Fertig."}catch(e){$("ggufStatus").textContent="Fehler: "+e}};if($("btnSavePreset"))$("btnSavePreset").onclick=async()=>{try{await api("save_preset",JSON.parse($("presetOut").textContent));alert("Gespeichert!")}catch(e){alert("Fehler: "+e)}};upd()})();'

h = replace_section(h, "t3", t3)
h = replace_section(h, "t4", t4)
if "btnCopyCli" not in h:
    h = h.replace("</script>", js + "</script>", 1)

p.write_text(h, "utf-8")
print("FERTIG! API-Methoden:", re.findall(r"def\s+([a-zA-Z0-9_]+)\s*\(self", pathlib.Path("app.py").read_text("utf-8")))
