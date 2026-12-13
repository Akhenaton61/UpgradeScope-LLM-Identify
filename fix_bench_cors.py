import pathlib, re, py_compile

# 1. app.py: Backend-Benchmark ohne Browser-CORS + Server-Health-Check
p_app = pathlib.Path("app.py")
app_src = p_app.read_text("utf-8")

bench_py = '''    def check_server_health(self, base_url="http://127.0.0.1:8080"):
        import urllib.request, urllib.error, json
        url = base_url.split("/v1/")[0].rstrip("/") + "/health"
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

    def pick_image_base64('''

if "def run_llama_benchmark" not in app_src and "    def pick_image_base64(" in app_src:
    app_src = app_src.replace("    def pick_image_base64(", bench_py, 1)
    p_app.write_text(app_src, "utf-8")

py_compile.compile("app.py", doraise=True)
print("1) app.py Benchmark-Backend OK!")

# 2. index.html: Standardpfad korrigieren + Backend-Benchmark & Health-Badge verdrahten
p_html = pathlib.Path("index.html")
h = p_html.read_text("utf-8")

# Standardpfad D:\models -> D:\Ollama Modelle korrigieren
h = h.replace(r"D:\models\Qwen4-35B-A3B-IQ3_S.gguf", r"D:\Ollama Modelle\Qwen4-35B-A3B-Uncensored-AD-IQ3_S.gguf")
h = h.replace(r"D:\\models\\Qwen4-35B-A3B-IQ3_S.gguf", r"D:\\Ollama Modelle\\Qwen4-35B-A3B-Uncensored-AD-IQ3_S.gguf")
h = h.replace('value="D:\\models"', 'value="D:\\Ollama Modelle"')

# Health-Anzeige neben Server-URL in Tab 5
if "bmHealthBadge" not in h:
    h = h.replace(
        '<label class="fld">Server-URL</label>',
        '<div style="display:flex;justify-content:space-between;align-items:center"><label class="fld">Server-URL</label><span id="bmHealthBadge" style="font-size:12px;color:#8b949e">● Prüfe Port 8080...</span></div>',
        1
    )

# JS für Python-Benchmark & automatischen Health-Check ergänzen
fix_bench_js = """
<script>
window.addEventListener("DOMContentLoaded", () => {
  const $ = id => document.getElementById(id);

  async function updateServerHealth() {
    if (!window.pywebview || !window.pywebview.api || !$("bmHealthBadge")) return;
    const url = $("bmUrl") ? $("bmUrl").value.trim() : "http://127.0.0.1:8080";
    try {
      const res = await window.pywebview.api.check_server_health(url);
      if (res && res.online && res.status === "ok") {
        $("bmHealthBadge").innerHTML = `<span style="color:#3fb950">● Server bereit (Port 8080)</span>`;
      } else if (res && res.online) {
        $("bmHealthBadge").innerHTML = `<span style="color:#d29922">● Server lädt Modell (${res.status})...</span>`;
      } else {
        $("bmHealthBadge").innerHTML = `<span style="color:#f85149">● Offline – erst in Tab 4 starten</span>`;
      }
    } catch (e) {}
  }

  setInterval(updateServerHealth, 3000);
  if (window.pywebview && window.pywebview.api) updateServerHealth();
  else window.addEventListener("pywebviewready", updateServerHealth);

  // Benchmark-Button über Python-API (ohne WebView2-CORS-Fehler)
  if ($("btnRunBench")) {
    $("btnRunBench").onclick = async () => {
      const url = $("bmUrl").value.trim();
      const prompt = $("bmPrompt").value.trim();
      const maxTokens = parseInt($("bmMaxTok").value, 10) || 256;
      const temp = parseFloat($("bmTemp").value) || 0.7;

      $("bmStatus").textContent = "Sende Anfrage über Python-Backend an llama-server...";
      $("bmOutput").textContent = "Generiere Antwort...";
      $("bmTgSpeed").textContent = "...";
      $("bmPpSpeed").textContent = "...";

      const res = await window.pywebview.api.run_llama_benchmark(url, {
        model: "local",
        messages: [{ role: "user", content: prompt }],
        max_tokens: maxTokens,
        temperature: temp,
        stream: false
      });

      if (!res || !res.ok) {
        $("bmStatus").innerHTML = `<span style="color:#f85149">Fehler:</span> ${res ? res.error : "Unbekannt"}`;
        $("bmOutput").textContent = "—";
        $("bmTgSpeed").textContent = "— t/s";
        $("bmPpSpeed").textContent = "—";
        updateServerHealth();
        return;
      }

      const data = res.data || {};
      const totalSec = res.elapsed || 0.1;
      const text = data.choices?.[0]?.message?.content || JSON.stringify(data, null, 2);
      $("bmOutput").textContent = text;
      $("bmTotalTime").textContent = totalSec.toFixed(2) + " s";

      const timings = data.timings || {};
      const usage = data.usage || {};
      const tgVal = timings.predicted_per_second || (usage.completion_tokens ? (usage.completion_tokens / totalSec) : 0);
      const ppText = timings.prompt_per_second ? `${timings.prompt_per_second.toFixed(1)} t/s` : "—";
      const tgText = tgVal ? `${tgVal.toFixed(2)} t/s` : "— t/s";

      $("bmTgSpeed").textContent = tgText;
      $("bmPpSpeed").textContent = ppText;
      $("bmDetails").textContent = `Prompt-Tokens: ${usage.prompt_tokens || timings.prompt_n || '?'} | Generierte Tokens: ${usage.completion_tokens || timings.predicted_n || '?'}`;
      $("bmStatus").innerHTML = `<span style="color:#3fb950">Benchmark abgeschlossen!</span>`;
    };
  }
});
</script>
"""

if "run_llama_benchmark" not in h:
    h = h.replace("</body>", fix_bench_js + "\n</body>")

p_html.write_text(h, "utf-8")
print("2) CORS-freier Python-Benchmark & Server-Status-Anzeige aktiv!")
