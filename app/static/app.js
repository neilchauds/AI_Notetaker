const $ = (id) => document.getElementById(id);

const els = {
  pdfFile: $("pdfFile"),
  uploadBtn: $("uploadBtn"),
  statusBtn: $("statusBtn"),
  textbookStatus: $("textbookStatus"),
  startBtn: $("startBtn"),
  stopBtn: $("stopBtn"),
  resetBtn: $("resetBtn"),
  manualSummaryBtn: $("manualSummaryBtn"),
  manualChunk: $("manualChunk"),
  sendChunkBtn: $("sendChunkBtn"),
  transcriptView: $("transcriptView"),
  summaryView: $("summaryView"),
  pointsView: $("pointsView"),
  contextView: $("contextView"),
  reviewBtn: $("reviewBtn"),
  reviewView: $("reviewView"),
};

let recognition = null;
let micActive = false;
let localTranscript = [];

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(body || `Request failed (${res.status})`);
  }
  return res.json();
}

function renderTranscript() {
  els.transcriptView.textContent = localTranscript.slice(-20).join("\n");
}

function renderSummary(data) {
  els.summaryView.textContent = data.summary || "No summary available.";

  els.pointsView.innerHTML = "";
  (data.key_points || []).forEach((point) => {
    const li = document.createElement("li");
    li.textContent = point;
    els.pointsView.appendChild(li);
  });

  els.contextView.innerHTML = "";
  (data.context || []).forEach((entry) => {
    const li = document.createElement("li");
    li.textContent = `${entry.source} (score: ${entry.score}) ${entry.excerpt}`;
    els.contextView.appendChild(li);
  });
}

async function uploadTextbook() {
  const file = els.pdfFile.files?.[0];
  if (!file) {
    alert("Select a PDF first.");
    return;
  }
  const form = new FormData();
  form.append("file", file);

  const res = await fetch("/api/textbook/upload", {
    method: "POST",
    body: form,
  });

  if (!res.ok) {
    alert("Upload failed.");
    return;
  }

  const data = await res.json();
  els.textbookStatus.textContent = `Indexed: ${data.indexed} | Chunks: ${data.chunk_count} | Title: ${data.title || "N/A"}`;
}

async function refreshTextbookStatus() {
  const data = await api("/api/textbook/status");
  els.textbookStatus.textContent = data.indexed
    ? `Indexed: true | Chunks: ${data.chunk_count} | Title: ${data.title}`
    : "No textbook indexed.";
}

async function sendChunk(text) {
  const normalized = (text || "").trim();
  if (!normalized) return;

  await api("/api/lecture/chunk", {
    method: "POST",
    body: JSON.stringify({ text: normalized }),
  });
  localTranscript.push(normalized);
  renderTranscript();
}

async function refreshSummary() {
  const data = await api("/api/lecture/summary");
  renderSummary(data);
}

function setupSpeechRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    return false;
  }

  recognition = new SR();
  recognition.continuous = true;
  recognition.interimResults = false;
  recognition.lang = "en-US";

  recognition.onresult = async (event) => {
    const results = Array.from(event.results);
    const latest = results[results.length - 1];
    const text = latest?.[0]?.transcript || "";
    if (text.trim()) {
      await sendChunk(text);
      await refreshSummary();
    }
  };

  recognition.onend = () => {
    if (micActive) recognition.start();
  };

  return true;
}

async function startMic() {
  if (!recognition && !setupSpeechRecognition()) {
    alert("SpeechRecognition is not available in this browser. Use manual transcript input.");
    return;
  }
  micActive = true;
  recognition.start();
  els.startBtn.disabled = true;
  els.stopBtn.disabled = false;
}

function stopMic() {
  micActive = false;
  if (recognition) recognition.stop();
  els.startBtn.disabled = false;
  els.stopBtn.disabled = true;
}

async function resetLecture() {
  await api("/api/lecture/reset", { method: "POST" });
  localTranscript = [];
  renderTranscript();
  els.summaryView.textContent = "No summary yet.";
  els.pointsView.innerHTML = "";
  els.contextView.innerHTML = "";
}

async function reviewSnapshot() {
  const data = await api("/api/review");
  els.reviewView.textContent = JSON.stringify(data, null, 2);
}

els.uploadBtn.addEventListener("click", () => uploadTextbook().catch((e) => alert(e.message)));
els.statusBtn.addEventListener("click", () => refreshTextbookStatus().catch((e) => alert(e.message)));
els.startBtn.addEventListener("click", () => startMic().catch((e) => alert(e.message)));
els.stopBtn.addEventListener("click", stopMic);
els.resetBtn.addEventListener("click", () => resetLecture().catch((e) => alert(e.message)));
els.manualSummaryBtn.addEventListener("click", () => refreshSummary().catch((e) => alert(e.message)));
els.sendChunkBtn.addEventListener("click", async () => {
  const text = els.manualChunk.value;
  els.manualChunk.value = "";
  await sendChunk(text);
  await refreshSummary();
});
els.reviewBtn.addEventListener("click", () => reviewSnapshot().catch((e) => alert(e.message)));

refreshTextbookStatus().catch(() => {
  els.textbookStatus.textContent = "Unable to fetch textbook status.";
});
