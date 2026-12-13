import pathlib

p = pathlib.Path("index.html")
h = p.read_text("utf-8")

old_row = '<input type="text" id="ggufDir" value="D:\\models" style="flex:1"><button class="btn" id="btnScanGguf">Ordner scannen</button>'
new_row = '<input type="text" id="ggufDir" value="D:\\models" style="flex:1"><button class="btn" id="btnPickGguf">Ordner wählen...</button><button class="btn" id="btnScanGguf">Ordner scannen</button>'

picker_js = """  if ($("btnPickGguf")) {
    $("btnPickGguf").onclick = async () => {
      try {
        const res = await window.pywebview.api.pick_folder();
        const path = typeof res === "string" ? res : (res && (res.path || res.folder || res[0]));
        if (path) {
          $("ggufDir").value = path;
          if ($("btnScanGguf")) $("btnScanGguf").click();
        }
      } catch (e) {
        $("ggufStatus").textContent = "Ordnerauswahl fehlgeschlagen: " + e;
      }
    };
  }

  if ($("btnScanGguf")) {"""

if "btnPickGguf" not in h:
    h = h.replace(old_row, new_row, 1)
    h = h.replace('  if ($("btnScanGguf")) {', picker_js, 1)

p.write_text(h, "utf-8")
print("Ordner-Auswahl eingebaut!")
