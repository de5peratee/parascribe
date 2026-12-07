const form = document.querySelector("#upload-form");
const fileInput = document.querySelector("#file");
const dropzone = document.querySelector("#dropzone");
const dropTitle = document.querySelector("#drop-title");
const languageSelect = document.querySelector("#language");
const submitButton = document.querySelector("#submit");
const statusNode = document.querySelector("#status");
const progressWrap = document.querySelector("#progress-wrap");
const progressBar = document.querySelector("#progress-bar");
const transcriptPanel = document.querySelector("#transcript-panel");
const transcriptTitle = document.querySelector("#transcript-title");
const segmentsNode = document.querySelector("#segments");
const exportsNode = document.querySelector("#exports");

let selectedFile = null;
let pollTimer = null;

function setStatus(message, kind = "") {
  statusNode.textContent = message;
  statusNode.className = `status ${kind}`.trim();
}

function setProgress(value) {
  const clamped = Math.max(0, Math.min(100, value));
  progressWrap.hidden = false;
  progressBar.style.width = `${clamped}%`;
}

function formatTime(seconds) {
  const total = Math.max(0, Math.round(seconds));
  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const secs = total % 60;
  if (hours > 0) {
    return `${hours}:${String(minutes).padStart(2, "0")}:${String(secs).padStart(2, "0")}`;
  }
  return `${minutes}:${String(secs).padStart(2, "0")}`;
}

function formatBytes(bytes) {
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function selectFile(file) {
  if (!file) return;
  selectedFile = file;
  dropTitle.textContent = `${file.name} · ${formatBytes(file.size)}`;
  submitButton.disabled = false;
  setStatus("Ready to upload.");
}

function renderTranscript(payload) {
  transcriptPanel.hidden = false;
  transcriptTitle.textContent = payload.job.filename || "Your recording";
  segmentsNode.replaceChildren();

  for (const segment of payload.segments) {
    const article = document.createElement("article");
    article.className = "segment";

    const time = document.createElement("time");
    time.dateTime = `PT${Math.round(segment.start)}S`;
    time.textContent = formatTime(segment.start);

    const text = document.createElement("p");
    text.textContent = segment.text;

    article.append(time, text);
    segmentsNode.append(article);
  }

  exportsNode.replaceChildren();
  for (const format of ["srt", "vtt", "txt", "json"]) {
    const link = document.createElement("a");
    link.className = "export-link";
    link.href = `/api/jobs/${payload.job.id}/export?format=${format}`;
    link.textContent = format;
    link.download = `parascribe-${payload.job.id}.${format}`;
    exportsNode.append(link);
  }
}

async function fetchTranscript(jobId) {
  const response = await fetch(`/api/jobs/${jobId}/transcript`);
  if (!response.ok) {
    throw new Error("Could not load the transcript.");
  }
  const payload = await response.json();
  renderTranscript(payload);
  setStatus(`Done. ${payload.segments.length} segments.`, "is-done");
  setProgress(100);
}

async function pollJob(jobId) {
  window.clearTimeout(pollTimer);
  const response = await fetch(`/api/jobs/${jobId}`);
  if (!response.ok) {
    throw new Error("Could not read the job status.");
  }

  const job = await response.json();
  setProgress(job.progress);
  if (job.status === "completed") {
    await fetchTranscript(jobId);
    return;
  }
  if (job.status === "failed") {
    setStatus(job.error || "Transcription failed.", "is-error");
    return;
  }

  setStatus(
    job.status === "pending"
      ? "Queued. Waiting for a worker."
      : `Transcribing. ${job.progress}%`,
  );
  pollTimer = window.setTimeout(() => pollJob(jobId).catch(handleError), 1200);
}

function handleError(error) {
  setStatus(error.message || "Something went wrong.", "is-error");
  submitButton.disabled = !selectedFile;
}

async function upload(event) {
  event.preventDefault();
  if (!selectedFile) return;

  window.clearTimeout(pollTimer);
  submitButton.disabled = true;
  transcriptPanel.hidden = true;
  setProgress(0);
  setStatus("Uploading.");

  const body = new FormData();
  body.append("file", selectedFile);
  if (languageSelect.value) {
    body.append("language", languageSelect.value);
  }

  try {
    const response = await fetch("/api/jobs", { method: "POST", body });
    const payload = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(payload.detail || "Upload failed.");
    }
    setStatus("Accepted. Preparing audio.");
    await pollJob(payload.id);
  } catch (error) {
    handleError(error);
  } finally {
    submitButton.disabled = !selectedFile;
  }
}

dropzone.addEventListener("click", () => fileInput.click());
dropzone.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("is-dragging");
});
dropzone.addEventListener("dragleave", () => dropzone.classList.remove("is-dragging"));
dropzone.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("is-dragging");
  selectFile(event.dataTransfer.files[0]);
});

fileInput.addEventListener("change", () => selectFile(fileInput.files[0]));
form.addEventListener("submit", upload);
