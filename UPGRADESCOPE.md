# Projektanweisungen für den Coding-Agenten – vram-rechner

(Diese Datei liest der Agent bei jedem Start. Du kannst sie jederzeit ändern.)

## Ziel
- GGUF VRAM & KI-Modell Rechner: Berechnet aus Parametern, Quantisierung, Kontextgröße, KV-Cache-Format und MoE-Status Modellgewicht + KV-Cache (in GB) und vergleicht den Gesamtbedarf mit gängigen GPUs (Passt / Knapp / Zu viel).
- Statische Website ohne Build und ohne Abhängigkeiten: alles in einer `index.html` (Inline-CSS + Inline-JS).

## Regeln
- Antworten und Kommentare auf Deutsch.
- Kleine Schritte; nach jeder Änderung testen: `(kein Testbefehl – im Browser prüfen)`.
- Keine neuen Abhängigkeiten ohne Rückfrage.

## Stand
- **Fertig (2026-12-12):** Kompletter Rechner in `index.html` — Parameter-Slider (0,5–671 Mrd) mit Presets, Quantisierungs-Auswahl (Q2_K–FP16), Kontext-Slider, KV-Cache-Format, MoE-Checkbox, GPU-Vergleichsliste (10 GPUs) mit Fit-Badges, Ergebnis-Karten + gestapelter Balken.
- Formeln: Gewicht = (Parameter × Bits) / 8 × 1,08 · KV-Cache = (Kontext/1024) × (Parameter × 0,015) × KV-Faktor (× 0,6 bei MoE).
- Template-Reste `app.js` und `style.css` entfernt (von `index.html` nicht eingebunden).
