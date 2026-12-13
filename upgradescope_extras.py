import json, pathlib, platform, subprocess, sys, winreg

MODEL_PRESETS = [
    {"model": "7B - 8B (Q4_K_M)", "min_vram_gb": 6, "recommended_ctx": 8192, "note": "Fluessig auf kompakten GPUs und Laptop-GPUs"},
    {"model": "14B (Q4_K_M)", "min_vram_gb": 11, "recommended_ctx": 4096, "note": "Gut fuer 12-16 GB VRAM oder Multi-GPU"},
    {"model": "32B (Q4_K_M)", "min_vram_gb": 22, "recommended_ctx": 4096, "note": "Passt in grosse VRAM-Pools wie 24-27 GB+"},
]

def get_tdr_settings():
    res = {"TdrDelay": None, "TdrDdiDelay": None}
    key_path = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key_path, 0, winreg.KEY_READ) as k:
            for name in ("TdrDelay", "TdrDdiDelay"):
                try:
                    val, _ = winreg.QueryValueEx(k, name)
                    res[name] = int(val)
                except FileNotFoundError:
                    res[name] = "Standard (nicht gesetzt)"
    except Exception as e:
        res["error"] = str(e)
    return res

def get_gpu_summary():
    gpus = []
    try:
        cmd = ["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion,AdapterRAM | ConvertTo-Json -Compress"]
        out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL).strip()
        if out:
            data = json.loads(out)
            items = data if isinstance(data, list) else [data]
            for it in items:
                ram_bytes = it.get("AdapterRAM") or 0
                vram_gb = round(int(ram_bytes) / (1024 ** 3), 2) if int(ram_bytes) > 0 else "unbekannt/WMI"
                gpus.append({"name": it.get("Name"), "driver": it.get("DriverVersion"), "vram_gb": vram_gb})
    except Exception as e:
        gpus.append({"error": str(e)})
    return gpus

def build_diagnostic_report(output_path=None):
    tdr = get_tdr_settings()
    gpus = get_gpu_summary()
    warnings = []
    if isinstance(tdr.get("TdrDelay"), int) and tdr["TdrDelay"] < 10:
        warnings.append("TdrDelay ist niedrig (<10s) - bei grossen LLM-Prompts oder GPU-Last kann es schneller zu Treiber-Timeouts kommen.")
    warnings.append("Tuning-Hinweis: Bei instabilem Undervolt/OC zuerst auf Standardwerte zurueckgehen und WHEA-Fehler pruefen.")
    report = {
        "machine": platform.node(),
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "python": sys.version.split()[0],
        "tdr": tdr,
        "gpus": gpus,
        "model_presets": MODEL_PRESETS,
        "stability_notes": warnings,
    }
    target = pathlib.Path(output_path) if output_path else (pathlib.Path(__file__).resolve().parent / "upgradescope_report.txt")
    lines = [
        "=== UpgradeScope LLM Identify - Diagnose- & Tuning-Report ===",
        "Rechner: " + str(report["machine"]) + " | OS: " + str(report["os"]) + " | Python: " + str(report["python"]),
        "TdrDelay: " + str(tdr.get("TdrDelay")) + " | TdrDdiDelay: " + str(tdr.get("TdrDdiDelay")),
        "",
        "--- Erkannte GPUs ---",
    ]
    for g in gpus:
        lines.append("- " + str(g.get("name")) + " | Treiber: " + str(g.get("driver")) + " | VRAM (WMI): " + str(g.get("vram_gb")) + " GB")
    lines += ["", "--- Modell-Presets (Richtwerte) ---"]
    for p in MODEL_PRESETS:
        lines.append("- " + str(p["model"]) + ": ab " + str(p["min_vram_gb"]) + " GB VRAM, empfohlener Kontext " + str(p["recommended_ctx"]) + " (" + str(p["note"]) + ")")
    lines += ["", "--- Stabilitaets- & Tuning-Hinweise ---"]
    for w in warnings:
        lines.append("* " + str(w))
    lines += ["", "--- JSON-Daten ---", json.dumps(report, indent=2, ensure_ascii=False)]
    sep = chr(10)
    target.write_text(sep.join(lines), encoding="utf-8")
    return str(target)

if __name__ == "__main__":
    print("Report erstellt:", build_diagnostic_report())
