/*
 * Face Recognition – frontend controller
 * ---------------------------------------
 * If START SCAN does nothing, open DevTools (F12) and check:
 *   1. Console tab  – any red "ReferenceError" / "Failed to fetch"?
 *   2. Network tab  – clicking the button MUST show a POST to /start_scan
 *                     returning {"success": true}. Then GET /get_status
 *                     should be polled ~3x per second.
 *   3. The <img id="video-stream"> src must load /video_feed (status 200,
 *      type multipart/x-mixed-replace). If it 404s, Flask isn't running
 *      or the camera failed to open – check the python terminal.
 */

const $ = (id) => document.getElementById(id);

const scanBtn   = $("scan-btn");
const statusEl  = $("status");
const resultEl  = $("result");
const resultTxt = $("result-text");
const videoImg  = $("video-stream");

let pollTimer = null;

// Cache-bust the MJPEG stream on every page load so a stale connection
// from a previous tab doesn't leave the feed frozen.
if (videoImg) {
  videoImg.src = `/video_feed?t=${Date.now()}`;
  videoImg.onerror = () => {
    setStatus("⚠ Camera feed failed to load. Is the Flask server running?", "error");
  };
}

function setStatus(msg, kind = "info") {
  statusEl.textContent = msg;
  statusEl.className = `status ${kind}`;
}

async function startScan() {
  console.log("[scan] button clicked");
  scanBtn.disabled = true;
  resultEl.style.display = "none";
  setStatus("Starting scan…", "info");

  try {
    const res = await fetch("/start_scan", { method: "POST" });
    const data = await res.json();
    console.log("[scan] /start_scan ->", data);
    if (!data.success) throw new Error("Server refused to start scan");
    setStatus("Scanning… 0%", "scanning");
    pollStatus();
  } catch (err) {
    console.error("[scan] failed to start:", err);
    setStatus(`❌ Could not start scan: ${err.message}`, "error");
    scanBtn.disabled = false;
  }
}

function pollStatus() {
  if (pollTimer) clearInterval(pollTimer);
  pollTimer = setInterval(async () => {
    try {
      const res  = await fetch("/get_status");
      const data = await res.json();

      if (data.scanning) {
        const pct = Math.round((data.progress || 0) * 100);
        setStatus(`Scanning… ${pct}%`, "scanning");
        return;
      }

      // Scan finished
      clearInterval(pollTimer);
      pollTimer = null;
      scanBtn.disabled = false;

      if (data.result) {
        const { name, confidence } = data.result;
        const pct = (confidence * 100).toFixed(1);
        resultTxt.textContent = `✅ ${name}  (${pct}% confidence)`;
        resultEl.style.display = "block";
        setStatus("Scan complete.", "success");
      } else {
        resultTxt.textContent = "❌ No face detected.";
        resultEl.style.display = "block";
        setStatus("Scan complete – no match.", "info");
      }
    } catch (err) {
      console.error("[scan] poll error:", err);
      clearInterval(pollTimer);
      pollTimer = null;
      scanBtn.disabled = false;
      setStatus(`❌ Lost connection: ${err.message}`, "error");
    }
  }, 300);
}

async function resetResult() {
  try {
    await fetch("/reset_result", { method: "POST" });
  } catch (err) {
    console.warn("[scan] reset failed:", err);
  }
  resultEl.style.display = "none";
  setStatus("Ready", "info");
}

// Expose to inline onclick handlers in index.html
window.startScan = startScan;
window.resetResult = resetResult;

console.log("[scan] main.js loaded");
