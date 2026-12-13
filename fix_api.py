import pathlib
p = pathlib.Path("index.html")
h = p.read_text("utf-8")
h = h.replace('api("scan_gguf",d)', 'api("scan_gguf_folder",d)')
h = h.replace('api("save_preset",', 'api("save_preset_with_backup",')
p.write_text(h, "utf-8")
print("API-Verknuepfung aktualisiert!")
