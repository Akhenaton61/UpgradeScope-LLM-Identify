# UpgradeScope LLM Identify

Lokales Windows-Diagnose- und VRAM-Analyse-Tool für Multi-GPU-Setups und lokale LLMs (llama.cpp / Vulkan / CUDA).

## Features
- **Hardware- & Multi-GPU-Telemetrie:** Erkennt NVIDIA- und AMD-GPUs samt Gesamt-VRAM-Pool in Echtzeit
- **Multi-GPU & Context-Calculator:** Berechnet empfohlene Modellgrößen und Kontextlängen
- **GGUF-Scan & Presets:** Prüft lokale Modell-Dateien gegen deinen verfügbaren Grafikspeicher
- **TDRDelay-Fix:** Exportiert bei Bedarf eine .reg-Datei für längere GPU-Compute-Prompts unter Windows
- **Vulkan-Gerätereihenfolge:** Prüft die Device-Reihenfolge für --tensor-split

## Download (Windows 10/11)
Den fertigen Windows-Installer findest du rechts unter **[Releases](../../releases/latest)** (UpgradeScope_LLM_Identify_Setup.exe).