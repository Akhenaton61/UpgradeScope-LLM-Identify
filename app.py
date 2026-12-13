# -*- coding: utf-8 -*-
"""
Multi-GPU LLM & VRAM Studio â€“ Python-Backend (Schritt 1)
=========================================================
Pywebview-Fenster + Api-Klasse (Bridge via window.pywebview.api):

  * get_live_gpus()           â€“ Live-Telemetrie (NVIDIA via nvidia-smi, AMD via WMI)
  * get_vram_processes()      â€“ Prozesse mit hohem VRAM-Verbrauch
  * check_tdr_delay()         â€“ TdrDelay aus der Registry lesen
  * export_tdr_reg()          â€“ TDR-Export (.reg-Datei, 20 s Timeout)
  * pick_folder()             â€“ nativer Ordnerdialog
  * scan_gguf_folder()        â€“ rekursiver GGUF-Scan (Shards, .part, Duplikate, SHA256)
  * inspect_gguf_header()     â€“ GGUF-Header parsen (Architektur, Layer, MoE, KV-Heads, Kontext)
  * count_folder_tokens()     â€“ Token-SchÃ¤tzung fÃ¼r Code-Ordner
  * check_local_endpoints()   â€“ llama-server / Ollama Endpunkte mit Latenz prÃ¼fen
  * dry_run_llama()           â€“ llama.cpp-Kurztest, Log-Zeilen zurÃ¼ckgeben
  * save_preset_with_backup() â€“ presets.json mit .bak-Backup schreiben
  * restore_preset_backup()   â€“ presets.json aus .bak wiederherstellen
  * save_history()            â€“ Eintrag in SQLite (history.db)
  * get_history()             â€“ Verlauf aus history.db

Statische Website ohne Build: alles in index.html (Inline-CSS + Inline-JS).
"""

import hashlib
import json
import os
import re
import shutil
import socket
import sqlite3
import struct
import subprocess
import sys
import time
import urllib.request
import winreg
from pathlib import Path

# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW â€“ kein Konsolenfenster bei Subprozessen

STANDARD_GGUF_ORDNER = r"D:\Ollama Modelle"

# Fallback-GPUs, falls weder nvidia-smi noch WMI etwas liefern
FALLBACK_GPUS = [
    {"name": "AMD Radeon RX 6900 XT", "vram_gesamt_mb": 16384, "vram_genutzt_mb": 0,
     "temperatur_c": None, "watt": None, "watt_limit": None,
     "pcie_gen": 4, "pcie_breite": 16, "quelle": "fallback"},
    {"name": "NVIDIA GeForce GTX 1080 Ti", "vram_gesamt_mb": 11264, "vram_genutzt_mb": 0,
     "temperatur_c": None, "watt": None, "watt_limit": None,
     "pcie_gen": 3, "pcie_breite": 16, "quelle": "fallback"},
]


def basis_pfad() -> Path:
    """Basisverzeichnis â€“ lÃ¤uft auch als PyInstaller-EXE (sys._MEIPASS)."""
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parent


def daten_pfad() -> Path:
    """Verzeichnis fÃ¼r history.db / presets.json (frozen: %LOCALAPPDATA%)."""
    if getattr(sys, "frozen", False):
        p = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MultiGPU-VRAM-Studio"
    else:
        p = basis_pfad()
    p.mkdir(parents=True, exist_ok=True)
    return p


def _laufe(cmd, timeout: float = 20.0):
    """FÃ¼hrt einen Befehl aus und gibt (stdout, stderr, returncode) zurÃ¼ck."""
    kwargs = dict(capture_output=True, text=True, timeout=timeout,
                  encoding="utf-8", errors="replace")
    if os.name == "nt":
        kwargs["creationflags"] = NO_WINDOW
    try:
        pass
    except Exception:
        pass
    try:
        p = subprocess.run(cmd, **kwargs)
        return p.stdout or "", p.stderr or "", p.returncode
    except FileNotFoundError:
        return "", f"Befehl nicht gefunden: {cmd[0]}", -1
    except subprocess.TimeoutExpired:
        return "", f"Timeout nach {timeout} s", -2


def _ps(script: str, timeout: float = 25.0):
    """PowerShell-Aufruf (kein Fenster, JSON-Ausgabe)."""
    return _laufe(["powershell", "-NoProfile", "-NonInteractive",
                   "-ExecutionPolicy", "Bypass", "-Command", script], timeout)

# ---------------------------------------------------------------------------
# Api-Klasse (Bridge: window.pywebview.api)
# ---------------------------------------------------------------------------

class Api:
    """Alle Methoden geben JSON-serialisierbare Dicts/Listen zurÃ¼ck."""

    # --- Live-Telemetrie & TDR ---------------------------------------------

    def get_live_gpus(self):
        """NVIDIA via nvidia-smi, sonst PowerShell/WMI, sonst Fallback-GPUs."""
        gpus = []
        out, _err, rc = _laufe([
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,temperature.gpu,"
            "power.draw,power.limit,pcie.link.gen.current,pcie.link.width.current",
            "--format=csv,noheader,nounits",
        ], timeout=10)
        if rc == 0:
            def zahl(x):
                try:
                    pass
                except Exception:
                    pass
                try:
                    return float(x)
                except ValueError:
                    return None
            for z in out.strip().splitlines():
                t = [x.strip() for x in z.split(",")]
                if len(t) >= 8:
                    gpus.append({"name": t[0], "vram_gesamt_mb": zahl(t[1]),
                                 "vram_genutzt_mb": zahl(t[2]), "temperatur_c": zahl(t[3]),
                                 "watt": zahl(t[4]), "watt_limit": zahl(t[5]),
                                 "pcie_gen": zahl(t[6]), "pcie_breite": zahl(t[7]),
                                 "quelle": "nvidia-smi"})
        # Zusätzlich AMD/Radeon GPUs über WMI ergänzen (parallel zu nvidia-smi)
        if not any("amd" in g["name"].lower() or "radeon" in g["name"].lower() for g in gpus):
            out_amd, _e_amd, rc_amd = _laufe([
                "powershell", "-NoProfile", "-Command",
                "Get-CimInstance Win32_VideoController | Where-Object { $_.Name -match 'AMD|Radeon' } | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress"
            ], timeout=10)
            if rc_amd == 0 and out_amd.strip():
                try:
                    pass
                except Exception:
                    pass
                try:
                    amd_data = json.loads(out_amd)
                    if isinstance(amd_data, dict):
                        amd_data = [amd_data]
                    for d in amd_data:
                        name = d.get("Name") or "AMD Radeon GPU"
                        raw_mb = int((d.get("AdapterRAM") or 0) / (1024 * 1024))
                        # WMI AdapterRAM ist bei 32-Bit auf 4095 MB gedeckelt
                        if raw_mb <= 4096:
                            if "6900" in name or "6800" in name or "7800" in name:
                                raw_mb = 16384
                            elif "7900 xtx" in name.lower():
                                raw_mb = 24576
                            elif "7900 xt" in name.lower():
                                raw_mb = 20480
                            elif "6700" in name or "6750" in name:
                                raw_mb = 12288
                        gpus.append({
                            "name": name,
                            "vram_gesamt_mb": raw_mb,
                            "vram_genutzt_mb": 0,
                            "temperatur_c": None,
                            "watt": None,
                            "watt_limit": None,
                            "pcie_gen": None,
                            "pcie_breite": None,
                            "treiber": d.get("DriverVersion"),
                            "quelle": "wmi-amd"
                        })
                except Exception:
                    pass

        if not gpus:
            # WMI-Fallback (AMD): AdapterRAM ist u32-begrenzt (ab 4 GB unzuverlÃ¤ssig)
            out, _e, rc = _ps("Get-CimInstance Win32_VideoController | "
                              "Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json")
            if rc == 0 and out.strip():
                try:
                    pass
                except Exception:
                    pass
                try:
                    daten = json.loads(out)
                    if isinstance(daten, dict):
                        daten = [daten]
                    for d in daten:
                        gpus.append({"name": d.get("Name", "Unbekannt"),
                                     "vram_gesamt_mb": int(d.get("AdapterRAM") or 0),
                                     "vram_genutzt_mb": 0, "temperatur_c": None,
                                     "watt": None, "watt_limit": None,
                                     "pcie_gen": None, "pcie_breite": None,
                                     "treiber": d.get("DriverVersion"), "quelle": "wmi"})
                except (json.JSONDecodeError, TypeError, ValueError):
                    pass
        if not gpus:
            gpus = [dict(g) for g in FALLBACK_GPUS]
        return {"gpus": gpus, "zeit": time.strftime("%H:%M:%S")}

    def get_vram_processes(self):
        """Prozesse mit VRAM-Verbrauch (NVIDIA: compute-apps + tasklist)."""
        procs = []
        out, _e, rc = _laufe(["nvidia-smi", "--query-compute-apps=pid,used_memory",
                              "--format=csv,noheader,nounits"], timeout=10)
        if rc == 0:
            namen = {}
            tl, _e2, tl_rc = _laufe(["tasklist", "/fo", "csv", "/nh"], timeout=15)
            if tl_rc == 0:
                for z in tl.splitlines():
                    f = [x.strip('"') for x in z.split('","')]
                    if len(f) >= 2:
                        namen[f[1]] = f[0]
            for z in out.strip().splitlines():
                t = [x.strip() for x in z.split(",")]
                if len(t) >= 2 and t[0].isdigit():
                    try:
                        pass
                    except Exception:
                        pass
                    try:
                        mb = float(t[1])
                    except ValueError:
                        mb = 0.0
                    procs.append({"pid": int(t[0]), "name": namen.get(t[0], "Unbekannt"),
                                  "vram_mb": round(mb, 1)})
            procs.sort(key=lambda p: -p["vram_mb"])
        return {"prozesse": procs[:20], "zeit": time.strftime("%H:%M:%S")}

    def check_tdr_delay(self):
        """Liest TdrDelay/TdrDdiDelay aus der Registry (Windows-Defaults: 2/5 s)."""
        ergebnis = {"tdr_delay": 2, "tdr_ddi_delay": 5, "quelle": "standard", "pfad": None}
        try:
            pass
        except Exception:
            pass
        try:
            pfad = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, pfad) as key:
                for name, feld in (("TdrDelay", "tdr_delay"), ("TdrDdiDelay", "tdr_ddi_delay")):
                    try:
                        pass
                    except Exception:
                        pass
                    try:
                        val, _ = winreg.QueryValueEx(key, name)
                        ergebnis[feld] = int(val)
                        ergebnis["quelle"] = "registry"
                    except OSError:
                        pass
            ergebnis["pfad"] = "HKLM\\" + pfad
        except OSError as e:
            ergebnis["fehler"] = str(e)
        return ergebnis

    # --- GGUF-Scan & Header -------------------------------------------------

    def check_server_health(self, base_url="http://127.0.0.1:8080"):
        import urllib.request, urllib.error, json
        url = base_url.split("/v1/")[0].rstrip("/") + "/health"
        try:
            pass
        except Exception:
            pass
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=3) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                data = json.loads(raw) if raw.strip().startswith("{") else {"status": raw}
                return {"online": True, "code": resp.status, "status": data.get("status", "ok")}
        except urllib.error.HTTPError as e:
            return {"online": True, "code": e.code, "status": "loading" if e.code == 503 else f"HTTP {e.code}"}
        except Exception:
            return {"online": False, "code": 0, "status": "offline"}

    def run_llama_benchmark(self, url, payload):
        import urllib.request, urllib.error, json, time
        t0 = time.perf_counter()
        try:
            pass
        except Exception:
            pass
        try:
            body = json.dumps(payload).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST"
            )
            with urllib.request.urlopen(req, timeout=300) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                elapsed = time.perf_counter() - t0
                return {"ok": True, "elapsed": elapsed, "data": json.loads(raw)}
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")
            if e.code == 503:
                return {"ok": False, "error": "Server lädt das Modell noch in den VRAM (HTTP 503) – bitte kurz warten."}
            return {"ok": False, "error": f"HTTP {e.code}: {err_body[:200]}"}
        except Exception as e:
            return {"ok": False, "error": f"Server auf Port 8080 nicht erreichbar ({e}). Bitte erst in Tab 4 starten."}

    def pick_image_base64(self):
        try:
            pass
        except Exception:
            pass
        try:
            import base64, pathlib, mimetypes
            fp = ""
            try:
                pass
            except Exception:
                pass
            try:
                try:
                    pass
                except Exception:
                    pass
                if webview.windows:
                    res = webview.windows[0].create_file_dialog(
                        webview.OPEN_DIALOG,
                        file_types=("Bilder (*.png;*.jpg;*.jpeg;*.webp)", "Alle Dateien (*.*)")
                    )
                    if res:
                        fp = res[0] if isinstance(res, (list, tuple)) else str(res)
            except Exception:
                pass
            if not fp:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes("-topmost", True)
                fp = filedialog.askopenfilename(title="Bild für Vision-Test wählen", filetypes=[("Bilder", "*.png *.jpg *.jpeg *.webp"), ("Alle Dateien", "*.*")])
                root.destroy()
            if not fp:
                return {"ok": False}
            p = pathlib.Path(fp)
            mime = mimetypes.guess_type(str(p))[0] or "image/png"
            b64 = base64.b64encode(p.read_bytes()).decode("ascii")
            return {"ok": True, "name": p.name, "data_url": f"data:{mime};base64,{b64}"}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_bench_csv(self, csv_text):
        try:
            pass
        except Exception:
            pass
        try:
            import pathlib, time
            out = pathlib.Path.cwd() / f"upgradescope_bench_{time.strftime('%Y%m%d_%H%M%S')}.csv"
            out.write_text(csv_text, encoding="utf-8-sig")
            return {"ok": True, "path": str(out)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def analyze_model_fit(self, model_path, target_ctx=0):
        import pathlib
        p = pathlib.Path((model_path or "").strip().strip('"'))
        size_gb = round(p.stat().st_size / (1024 ** 3), 2) if p.exists() and p.is_file() else 0.0
        usable_vram = 25.0  # 27 GB Gesamt-VRAM minus Windows/Desktop-Puffer
        if size_gb <= 0:
            return {"ok": False, "size_gb": 0}

        # Wenn kein Wunsch-Kontext übergeben wurde, sinnvollen Standard je nach Modellgröße wählen
        if not target_ctx or target_ctx <= 0:
            if size_gb <= 14.5:
                ctx = 32768
            elif size_gb <= 21.0:
                ctx = 16384
            else:
                ctx = 8192
        else:
            ctx = int(target_ctx)

        # Grobe KV-Cache-Schätzung (mit Flash Attention / Q8/F16 Puffer)
        kv_gb = round((ctx / 8192.0) * (0.85 if size_gb > 20 else 0.55), 2)
        free_for_weights = max(8.0, usable_vram - kv_gb - 1.2)

        if size_gb <= free_for_weights:
            layers = 99
            mode = f"100% VRAM ({size_gb} GB + ~{kv_gb} GB KV-Cache passen komplett auf GPUs)"
        else:
            ratio = max(0.35, min(0.85, free_for_weights / size_gb))
            layers = max(16, int(round(48 * ratio)))
            mode = f"Hybrid-Split ({layers} Layer auf GPUs, Rest im 32GB-RAM – schützt Vulkan1)"

        return {
            "ok": True,
            "size_gb": size_gb,
            "ctx": ctx,
            "layers": layers,
            "split": "16,11",
            "mode": mode
        }


    def get_bench_gpu_snapshot(self):
        import subprocess, json
        snap = {"gpus": []}
        try:
            pass
        except Exception:
            pass
        try:
            out = subprocess.check_output(
                ["nvidia-smi", "--query-gpu=name,memory.used,memory.total,temperature.gpu,power.draw", "--format=csv,noheader,nounits"],
                text=True, stderr=subprocess.DEVNULL, timeout=3
            )
            for line in out.strip().splitlines():
                parts = [x.strip() for x in line.split(",")]
                if len(parts) >= 4:
                    snap["gpus"].append({
                        "name": parts[0],
                        "vram_used_mb": parts[1],
                        "vram_total_mb": parts[2],
                        "temp_c": parts[3],
                        "power_w": parts[4] if len(parts) > 4 else "—"
                    })
        except Exception:
            pass
        try:
            pass
        except Exception:
            pass
        try:
            ps_cmd = "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM | ConvertTo-Json -Compress"
            raw = subprocess.check_output(["powershell", "-NoProfile", "-Command", ps_cmd], text=True, stderr=subprocess.DEVNULL, timeout=4)
            items = json.loads(raw) if raw.strip() else []
            if isinstance(items, dict):
                items = [items]
            for it in items:
                nm = (it.get("Name") or "").strip()
                if nm and not any(nm.lower() in g["name"].lower() for g in snap["gpus"]):
                    ram_mb = round((it.get("AdapterRAM") or 0) / (1024 * 1024))
                    snap["gpus"].append({
                        "name": nm,
                        "vram_used_mb": "—",
                        "vram_total_mb": str(ram_mb) if ram_mb > 0 else "—",
                        "temp_c": "—",
                        "power_w": "—"
                    })
        except Exception:
            pass
        return snap

    def list_llama_builds(self, extra_dir=""):
        import pathlib, re, os
        builds = []
        seen = set()
        home = pathlib.Path.home()
        suchorte = [
            home / "AppData" / "Roaming" / "UpgradeScope AI Test" / "engines",
            home / "AppData" / "Roaming" / "UpgradeScope AI" / "engines",
            home / "AppData" / "Local" / "Programs",
            home / "Downloads",
            home / "Desktop",
            pathlib.Path(r"D:\Ollama Modelle"),
            pathlib.Path("D:/")
        ]
        if extra_dir and extra_dir.strip():
            suchorte.insert(0, pathlib.Path(extra_dir.strip().strip('"')))

        for base in suchorte:
            try:
                pass
            except Exception:
                pass
            try:
                if not base.exists() or not base.is_dir():
                    continue
                # Auf Laufwerks-Root (D:\) max. 3 Ebenen tief suchen, sonst rekursiv
                if len(base.parts) <= 1:
                    candidates = []
                    for root, dirs, files in os.walk(base):
                        depth = len(pathlib.Path(root).parts) - len(base.parts)
                        dirs[:] = [d for d in dirs if not d.startswith("$") and d.lower() not in ("windows", "program files", "programdata", "node_modules", ".git")]
                        if "llama-server.exe" in [f.lower() for f in files]:
                            candidates.append(pathlib.Path(root) / "llama-server.exe")
                        if depth >= 3:
                            dirs.clear()
                else:
                    candidates = list(base.rglob("llama-server.exe"))

                for exe in candidates:
                    key = str(exe.resolve()).lower()
                    if key in seen:
                        continue
                    seen.add(key)
                    folder = exe.parent.name
                    low = folder.lower()
                    m_num = re.search(r"b(\d+)", folder, re.I)
                    build_nr = int(m_num.group(1)) if m_num else 0
                    is_vulkan = 1 if "vulkan" in low else 0
                    quelle = "AppData" if "appdata" in key else (exe.drive or "Lokal")
                    builds.append({
                        "label": f"{folder} ({quelle})",
                        "path": str(exe),
                        "build_nr": build_nr,
                        "is_vulkan": is_vulkan
                    })
            except Exception:
                continue

        # Vulkan-Builds zuerst, danach höchste Build-Nummer
        builds.sort(key=lambda x: (x["is_vulkan"], x["build_nr"]), reverse=True)
        if not builds:
            builds.append({"label": "System PATH (llama-server.exe)", "path": "llama-server.exe", "build_nr": 0, "is_vulkan": 0})
        return builds

    def pick_build_folder(self):
        try:
            pass
        except Exception:
            pass
        try:
            if webview.windows:
                res = webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG)
                if res:
                    return res[0] if isinstance(res, (list, tuple)) else str(res)
        except Exception:
            pass
        try:
            pass
        except Exception:
            pass
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="Ordner mit llama-server.exe wählen")
            root.destroy()
            return folder or ""
        except Exception:
            return ""


    def check_vulkan_devices(self, exe_path=""):
        try:
            pass
        except Exception:
            pass
        try:
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                exe = self.list_llama_builds()[0]["path"]
            out, err, rc = _laufe([exe, "--list-devices"], timeout=12)
            raw = (out + "\n" + err).strip()
            lines = [l.strip() for l in raw.splitlines() if any(k in l for k in ["Vulkan", "ggml_vulkan", "Device", "Radeon", "GeForce", "NVIDIA", "AMD"])]
            return {"ok": True, "lines": lines if lines else raw.splitlines()[-12:]}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def start_llama_server(self, cli_cmd, exe_path=""):
        try:
            pass
        except Exception:
            pass
        try:
            import subprocess
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                exe = self.list_llama_builds()[0]["path"]
            cmd = cli_cmd.strip()
            if cmd.startswith("llama-server"):
                cmd = f'"{exe}"' + cmd[len("llama-server"):]
            subprocess.Popen(f'start "UpgradeScope llama-server" cmd /k "{cmd}"', shell=True)
            return {"ok": True, "exe": exe}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def stop_llama_server(self):
        try:
            pass
        except Exception:
            pass
        try:
            import subprocess
            subprocess.run(["taskkill", "/F", "/IM", "llama-server.exe"], capture_output=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_bat_file(self, cli_cmd, model_path="", exe_path=""):
        try:
            pass
        except Exception:
            pass
        try:
            import pathlib
            stem = pathlib.Path(model_path).stem if model_path else "start_llm"
            safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in stem)
            bat_path = pathlib.Path.cwd() / f"run_{safe}.bat"
            exe = exe_path.strip() if exe_path else ""
            if not exe:
                exe = self.list_llama_builds()[0]["path"]
            cmd = cli_cmd.strip()
            if cmd.startswith("llama-server"):
                cmd = f'"{exe}"' + cmd[len("llama-server"):]
            bat_path.write_text(f"@echo off\ntitle UpgradeScope - {stem}\n{cmd}\npause\n", encoding="utf-8")
            return {"ok": True, "path": str(bat_path)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pick_gguf_file(self, *args):
        try:
            pass
        except Exception:
            pass
        try:
            if webview.windows:
                res = webview.windows[0].create_file_dialog(
                    webview.OPEN_DIALOG,
                    file_types=("GGUF Modelle (*.gguf)", "Alle Dateien (*.*)")
                )
                if res:
                    return res[0] if isinstance(res, (list, tuple)) else str(res)
        except Exception:
            pass
        try:
            pass
        except Exception:
            pass
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            f = filedialog.askopenfilename(title="GGUF-Modell auswählen", filetypes=[("GGUF Dateien", "*.gguf"), ("Alle Dateien", "*.*")])
            root.destroy()
            return f or ""
        except Exception as e:
            return {"error": str(e)}

    def pick_folder(self, *args):
        try:
            pass
        except Exception:
            pass
        try:
            if webview.windows:
                res = webview.windows[0].create_file_dialog(webview.FOLDER_DIALOG)
                if res:
                    return res[0] if isinstance(res, (list, tuple)) else str(res)
        except Exception:
            pass
        try:
            pass
        except Exception:
            pass
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            folder = filedialog.askdirectory(title="GGUF-Modellordner auswählen")
            root.destroy()
            return folder or ""
        except Exception as e:
            return {"error": str(e)}


    def scan_gguf_folder(self, ordner=""):
        import pathlib, re
        ziel = pathlib.Path((ordner or r"D:\Ollama Modelle").strip().strip('"'))
        if not ziel.exists() or not ziel.is_dir():
            return {"ok": False, "error": f"Ordner nicht gefunden: {ziel}", "items": [], "models": [], "dateien": [], "files": [], "results": []}

        gefunden = []
        for fp in sorted(ziel.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() != ".gguf":
                continue
            try:
                pass
            except Exception:
                pass
            try:
                size_bytes = fp.stat().st_size
                size_gb = round(size_bytes / (1024 ** 3), 2)
                name = fp.name
                m_quant = re.search(r"(IQ[1-4]_[A-Z]+|Q[2-8]_[0-9A-Z_]+|F16|F32|BF16)", name, re.I)
                quant = m_quant.group(1).upper() if m_quant else "GGUF"
                m_param = re.search(r"(\d+(?:\.\d+)?B)", name, re.I)
                params = m_param.group(1).upper() if m_param else "—"
                ist_mmproj = "mmproj" in name.lower()

                item = {
                    "name": name,
                    "filename": name,
                    "datei": name,
                    "pfad": str(fp),
                    "path": str(fp),
                    "full_path": str(fp),
                    "groesse_gb": size_gb,
                    "size_gb": size_gb,
                    "size": size_bytes,
                    "quant": quant,
                    "quantization": quant,
                    "params": params,
                    "parameters": params,
                    "typ": "Vision-Projektor (mmproj)" if ist_mmproj else "LLM-Modell",
                    "type": "mmproj" if ist_mmproj else "model",
                    "ist_mmproj": ist_mmproj,
                    "arch": "GGUF"
                }
                gefunden.append(item)
            except Exception:
                continue

        return {
            "ok": True,
            "ordner": str(ziel),
            "count": len(gefunden),
            "anzahl": len(gefunden),
            "items": gefunden,
            "models": gefunden,
            "dateien": gefunden,
            "files": gefunden,
            "results": gefunden
        }


    def inspect_gguf_header(self, file_path: str):
        """GGUF-Header: Magic, Version, Architektur, Layer, MoE, KV-Heads, Kontext."""
        p = Path(file_path)
        if not p.is_file():
            return {"fehler": f"Datei nicht gefunden: {p}"}
        ergebnis = {"datei": p.name, "groesse_gb": round(p.stat().st_size / 1073741824, 2)}

        def _val(f, t):
            if t == 10:  # string
                n = struct.unpack("<Q", f.read(8))[0]
                return f.read(n).decode("utf-8", "replace")
            if t == 4:
                return struct.unpack("<I", f.read(4))[0]
            if t == 5:
                return struct.unpack("<i", f.read(4))[0]
            if t == 6:
                return struct.unpack("<Q", f.read(8))[0]
            if t == 7:
                return struct.unpack("<q", f.read(8))[0]
            if t == 8:
                return struct.unpack("<f", f.read(4))[0]
            if t == 9:
                return bool(struct.unpack("<B", f.read(1))[0])
            raise ValueError(f"Typ {t}")

        try:
            pass
        except Exception:
            pass
        try:
            with open(p, "rb") as f:
                if f.read(4) != b"GGUF":
                    return {**ergebnis, "fehler": "Keine GGUF-Magic (0x46554747)"}
                version = struct.unpack("<I", f.read(4))[0]
                tensor_count = struct.unpack("<Q", f.read(8))[0]
                kv_count = struct.unpack("<Q", f.read(8))[0]
                meta = {}
                for _ in range(kv_count):
                    n = struct.unpack("<Q", f.read(8))[0]
                    key = f.read(n).decode("utf-8", "replace")
                    t = struct.unpack("<I", f.read(4))[0]
                    try:
                        pass
                    except Exception:
                        pass
                    try:
                        meta[key] = _val(f, t)
                    except ValueError:  # Array o. Ã„. â€“ Key behalten, Wert Ã¼berspringen
                        meta[key] = "â€¦"
                ergebnis.update({
                    "magic": "ok", "version": version, "tensoren": tensor_count,
                    "architektur": meta.get("general.architecture", "?"),
                    "layer": next((v for k, v in meta.items()
                                   if k.endswith(".block_count")), None),
                    "moe_experts": next((v for k, v in meta.items()
                                         if k.endswith(".expert_count")
                                         or k.endswith(".experts")), None),
                    "kv_heads": next((v for k, v in meta.items()
                                      if k.endswith(".head_count_kv")
                                      or k.endswith(".kv_head_count")), None),
                    "kontext": next((v for k, v in meta.items()
                                     if "context_length" in k), None),
                    "token_embedding": next((v for k, v in meta.items()
                                              if "token_embedding" in k
                                              or k.endswith(".vocab_size")), None),
                })
                if ergebnis["moe_experts"] is None:
                    ergebnis["moe_experts"] = "Ja" if any(
                        ".exp_" in k or ".exps" in k for k in meta) else "Nein"
        except (OSError, struct.error, ValueError) as e:
            ergebnis["fehler"] = f"Header-Fehler: {e}"
        return ergebnis

    def count_folder_tokens(self, folder_path: str):
        """Token-SchÃ¤tzung (~3,5 Zeichen/Token) fÃ¼r einen Code-/Text-Ordner."""
        ordner = Path(folder_path or STANDARD_GGUF_ORDNER)
        if not ordner.is_dir():
            return {"fehler": f"Ordner nicht gefunden: {ordner}"}
        endungen = {".py", ".js", ".ts", ".html", ".css", ".md", ".txt", ".json",
                    ".rs", ".c", ".cpp", ".h", ".java", ".go", ".sh", ".yaml", ".toml"}
        zeichen, dateien = 0, 0
        for p in ordner.rglob("*"):
            if p.is_file() and p.suffix.lower() in endungen and p.stat().st_size < 5 * 1024 * 1024:
                try:
                    pass
                except Exception:
                    pass
                try:
                    zeichen += len(p.read_text(encoding="utf-8", errors="replace"))
                    dateien += 1
                except OSError:
                    pass
        return {"dateien": dateien, "zeichen": zeichen, "token": int(zeichen / 3.5),
                "zeit": time.strftime("%H:%M:%S")}

    # --- Endpunkte, llama.cpp, TDR-Export ------------------------------------

    def check_local_endpoints(self):
        """llama-server (:8080) & Ollama (:11434) mit Latenz prÃ¼fen."""
        endpunkte = [("llama-server", "http://127.0.0.1:8080/health"),
                     ("Ollama", "http://127.0.0.1:11434/api/version")]
        ergebnisse = []
        for name, url in endpunkte:
            t0 = time.perf_counter()
            try:
                pass
            except Exception:
                pass
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "VRAM-Studio"})
                with urllib.request.urlopen(req, timeout=3) as r:
                    r.read(64)
                    ergebnisse.append({"name": name, "url": url, "online": True,
                                       "latenz_ms": round((time.perf_counter() - t0) * 1000),
                                       "status": r.status})
            except Exception as e:
                ergebnisse.append({"name": name, "url": url, "online": False,
                                   "latenz_ms": round((time.perf_counter() - t0) * 1000),
                                   "fehler": str(e)[:120]})
        return {"endpunkte": ergebnisse, "zeit": time.strftime("%H:%M:%S")}

    def dry_run_llama(self, exe: str = "", modell: str = ""):
        """llama.cpp-Kurztest: --help oder 1 Token mit Modell, Log-Zeilen zurÃ¼ck."""
        exe = exe or shutil.which("llama-cli") or shutil.which("llama-server") \
            or r"D:\llama.cpp\llama-cli.exe"
        if not shutil.which(exe) and not Path(exe).is_file():
            return {"ok": False, "log": [f"llama.cpp nicht gefunden: {exe}"]}
        cmd = [exe]
        if modell and Path(modell).is_file():
            cmd += ["-m", modell, "--ctx-size", "128", "-n", "1", "-p", "Test"]
        else:
            cmd += ["--help"]
        out, err, rc = _laufe(cmd, timeout=20)
        return {"ok": rc == 0, "returncode": rc,
                "log": (out + err).splitlines()[:40]}

    def export_tdr_reg(self, tdr_delay: int = 20):
        """TDR-Export: reg.exe exportiert den GraphicsDrivers-Key; sonst wird
        eine .reg-Datei mit neuem TdrDelay/TdrDdiDelay geschrieben (20 s Timeout)."""
        ziel = daten_pfad() / "tdr_export.reg"
        reg_pfad = r"SYSTEM\CurrentControlSet\Control\GraphicsDrivers"
        out, err, rc = _laufe(["reg", "export", "HKLM\\" + reg_pfad, str(ziel), "/y"],
                              timeout=20)
        if rc != 0:  # Fallback: Datei selbst schreiben
            ziel.write_text(
                'Windows Registry Editor Version 5.00\r\n\r\n'
                f'[HKEY_LOCAL_MACHINE\\{reg_pfad}]\r\n'
                f'"TdrDelay"=dword:{tdr_delay:08x}\r\n'
                f'"TdrDdiDelay"=dword:{tdr_delay + 5:08x}\r\n',
                encoding="utf-16")
            return {"ok": True, "pfad": str(ziel), "quelle": "generiert",
                    "tdr_delay": tdr_delay}
        return {"ok": True, "pfad": str(ziel), "quelle": "reg-export",
                "tdr_delay": tdr_delay}

    # --- Presets & Verlauf ----------------------------------------------------

    def save_preset_with_backup(self, preset_obj, target_path: str = ""):
        """Schreibt presets.json; vorhandene Datei wird vorher als .bak gesichert."""
        ziel = Path(target_path) if target_path else daten_pfad() / "presets.json"
        bak = ziel.with_suffix(ziel.suffix + ".bak")
        if ziel.is_file():
            shutil.copy2(ziel, bak)
        ziel.write_text(json.dumps(preset_obj, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        return {"ok": True, "pfad": str(ziel),
                "backup": str(bak) if bak.is_file() else None}

    def restore_preset_backup(self, target_path: str = ""):
        """presets.json aus der .bak-Datei wiederherstellen."""
        ziel = Path(target_path) if target_path else daten_pfad() / "presets.json"
        bak = ziel.with_suffix(ziel.suffix + ".bak")
        if not bak.is_file():
            return {"ok": False, "fehler": "Kein Backup gefunden"}
        shutil.copy2(bak, ziel)
        return {"ok": True, "pfad": str(ziel)}

    def _db(self):
        """SQLite-Verbindung + Tabelle anlegen (history.db im Datenpfad)."""
        con = sqlite3.connect(daten_pfad() / "history.db")
        con.execute("CREATE TABLE IF NOT EXISTS verlauf ("
                    "id INTEGER PRIMARY KEY AUTOINCREMENT, zeit TEXT, modell TEXT, "
                    "vram_gb REAL, kontext INTEGER, quantisierung TEXT, gpu TEXT, "
                    "urteil TEXT, details TEXT)")
        return con

    def save_history(self, entry):
        """Eintrag in history.db (Dict oder JSON-String)."""
        e = json.loads(entry) if isinstance(entry, str) else entry
        con = self._db()
        try:
            pass
        except Exception:
            pass
        try:
            con.execute("INSERT INTO verlauf (zeit, modell, vram_gb, kontext, "
                        "quantisierung, gpu, urteil, details) VALUES (?,?,?,?,?,?,?,?)",
                        (time.strftime("%Y-%m-%d %H:%M:%S"), e.get("modell", ""),
                         e.get("vram_gb"), e.get("kontext"), e.get("quantisierung", ""),
                         e.get("gpu", ""), e.get("urteil", ""),
                         json.dumps(e, ensure_ascii=False)))
            con.commit()
        finally:
            con.close()
        return {"ok": True}

    def get_history(self, limit: int = 100):
        """Verlauf aus history.db (neueste zuerst)."""
        spalten = ("zeit", "modell", "vram_gb", "kontext", "quantisierung", "gpu", "urteil")
        con = self._db()
        try:
            pass
        except Exception:
            pass
        try:
            rows = con.execute("SELECT zeit, modell, vram_gb, kontext, quantisierung, "
                               "gpu, urteil FROM verlauf ORDER BY id DESC LIMIT ?",
                               (int(limit),)).fetchall()
        finally:
            con.close()
        return {"eintraege": [dict(zip(spalten, r)) for r in rows]}


def main():
    """Pywebview-Fenster 1480x940, dunkler Hintergrund, lÃ¤dt index.html."""
    import webview
    html = basis_pfad() / "index.html"
    webview.create_window(
        "UpgradeScope LLM Identify",
        str(html),
        js_api=Api(),
        width=1480, height=940, min_size=(1100, 700),
        background_color="#0b0f14",
    )
    webview.start(icon=str(basis_pfad() / "app.ico"))


if __name__ == "__main__":
    main()
