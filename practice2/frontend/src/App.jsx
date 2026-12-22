import { useEffect, useMemo, useState } from "react";

const API_BASE = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000").replace(/\/$/, "");
const CODECS = [
  { value: "h264", label: "H.264", container: "MP4" },
  { value: "vp8", label: "VP8", container: "WebM" },
  { value: "vp9", label: "VP9", container: "WebM" },
  { value: "h265", label: "H.265", container: "MP4" },
  { value: "av1", label: "AV1", container: "MP4" },
];

function formatBytes(bytes) {
  if (!Number.isFinite(bytes) || bytes < 1024) return `${bytes || 0} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes;
  let unit = -1;
  do {
    value /= 1024;
    unit += 1;
  } while (value >= 1024 && unit < units.length - 1);
  return `${value.toFixed(value >= 10 ? 1 : 2)} ${units[unit]}`;
}

function downloadName(operation, codec, fileName) {
  const stem = (fileName || "video").replace(/\.[^/.]+$/, "");
  if (operation === "ladder") return `${stem}_${codec}_ladder.zip`;
  const extension = ["vp8", "vp9"].includes(codec) ? "webm" : "mp4";
  return `${stem}_${codec}.${extension}`;
}

function uploadToApi({ operation, file, codec, bitrate, onProgress, onUploadComplete }) {
  const request = new XMLHttpRequest();
  const form = new FormData();
  form.append("file", file);
  form.append("codec", codec);
  if (operation === "convert") form.append("bitrate", String(bitrate));

  return new Promise((resolve, reject) => {
    request.open("POST", `${API_BASE}/video/${operation}`);
    request.responseType = "blob";
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
    };
    request.upload.onload = () => {
      onProgress(100);
      onUploadComplete();
    };
    request.onload = () => {
      if (request.status >= 200 && request.status < 300) {
        resolve({ blob: request.response, contentType: request.getResponseHeader("content-type") || "" });
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        try {
          const parsed = JSON.parse(reader.result);
          reject(new Error(parsed.detail || `API error (${request.status})`));
        } catch {
          reject(new Error(`API error (${request.status})`));
        }
      };
      reader.readAsText(request.response);
    };
    request.onerror = () => reject(new Error("Could not connect to the API"));
    request.ontimeout = () => reject(new Error("The API request timed out"));
    request.timeout = operation === "ladder" ? 1_800_000 : 600_000;
    request.send(form);
  });
}

export default function App() {
  const [operation, setOperation] = useState("convert");
  const [file, setFile] = useState(null);
  const [codec, setCodec] = useState("h264");
  const [bitrate, setBitrate] = useState(2000);
  const [status, setStatus] = useState("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const selectedCodec = useMemo(() => CODECS.find((item) => item.value === codec), [codec]);

  useEffect(() => () => {
    if (result?.url) URL.revokeObjectURL(result.url);
  }, [result]);

  function chooseFile(event) {
    const nextFile = event.target.files?.[0] || null;
    setFile(nextFile);
    setResult(null);
    setError("");
    setStatus("idle");
    setProgress(0);
  }

  function changeOperation(nextOperation) {
    setOperation(nextOperation);
    setResult(null);
    setError("");
    setStatus("idle");
    setProgress(0);
  }

  async function submit(event) {
    event.preventDefault();
    if (!file) {
      setError("Choose a video before starting.");
      return;
    }
    setError("");
    setResult(null);
    setProgress(0);
    setStatus("uploading");
    try {
      const response = await uploadToApi({
        operation,
        file,
        codec,
        bitrate,
        onProgress: setProgress,
        onUploadComplete: () => setStatus("processing"),
      });
      const url = URL.createObjectURL(response.blob);
      setResult({
        url,
        size: response.blob.size,
        contentType: response.contentType,
        name: downloadName(operation, codec, file.name),
        sourceName: file.name,
      });
      setStatus("success");
    } catch (requestError) {
      setStatus("error");
      setError(requestError.message);
    }
  }

  const busy = status === "uploading" || status === "processing";

  return (
    <main className="shell">
      <header className="hero">
        <div className="eyebrow">PRACTICE 2 · VIDEO LAB</div>
        <h1>Encode with intent.</h1>
        <p>Upload a source video, choose a codec or an encoding ladder, and inspect the generated artifact.</p>
        <div className="api-pill"><span className="status-dot" /> API target: <code>{API_BASE}</code></div>
      </header>

      <section className="workspace">
        <form className="panel controls" onSubmit={submit}>
          <div className="panel-heading">
            <span className="step">01</span>
            <div><h2>Configure a job</h2><p>The API performs the FFmpeg work in the backend.</p></div>
          </div>

          <div className="mode-switch" role="tablist" aria-label="Encoding operation">
            <button type="button" className={operation === "convert" ? "active" : ""} onClick={() => changeOperation("convert")}>Single codec</button>
            <button type="button" className={operation === "ladder" ? "active" : ""} onClick={() => changeOperation("ladder")}>Encoding ladder</button>
          </div>

          <label className="drop-zone" htmlFor="video-file">
            <span className="upload-icon">↥</span>
            <strong>{file ? file.name : "Drop a video here"}</strong>
            <span>{file ? formatBytes(file.size) : "or click to browse · MP4, MOV, WebM"}</span>
            <input id="video-file" type="file" accept="video/*,.mp4,.mov,.webm" onChange={chooseFile} />
          </label>

          <div className="field-grid">
            <label className="field">
              <span>Codec</span>
              <select value={codec} onChange={(event) => setCodec(event.target.value)}>
                {CODECS.map((item) => <option value={item.value} key={item.value}>{item.label} · {item.container}</option>)}
              </select>
            </label>
            {operation === "convert" ? (
              <label className="field">
                <span>Video bitrate</span>
                <div className="input-suffix"><input type="number" min="100" max="20000" step="100" value={bitrate} onChange={(event) => setBitrate(event.target.value)} /><em>kbps</em></div>
              </label>
            ) : (
              <div className="field read-only"><span>Rungs</span><strong>1080p · 720p · 480p · 360p</strong><small>Keyframes every 2 seconds</small></div>
            )}
          </div>

          <button className="primary" disabled={busy} type="submit">{busy ? "Working…" : operation === "convert" ? "Start conversion" : "Build ladder"}<span>→</span></button>
          <p className="hint">Large videos can take a few minutes. Keep this tab open while FFmpeg is processing.</p>
        </form>

        <section className="panel progress-panel">
          <div className="panel-heading"><span className="step">02</span><div><h2>Job progress</h2><p>Upload progress is measured in the browser.</p></div></div>
          <div className="progress-track"><div className="progress-fill" style={{ width: `${progress}%` }} /></div>
          <div className="progress-meta"><strong>{status === "idle" ? "Waiting for a video" : status === "uploading" ? "Uploading source" : status === "processing" ? "FFmpeg is processing" : status === "success" ? "Finished" : "Request failed"}</strong><span>{status === "uploading" ? `${progress}%` : status === "success" ? "100%" : "—"}</span></div>
          {busy && <div className="pulse"><span /><span /><span /> Processing continues on the backend</div>}
          {error && <div className="notice error">{error}</div>}
          {status === "idle" && <div className="empty-state"><span>◎</span><p>Your result will appear here with its exact selected parameters.</p></div>}
        </section>

        <section className="panel result-panel">
          <div className="panel-heading"><span className="step">03</span><div><h2>Result</h2><p>Download or preview the generated media.</p></div></div>
          {result ? (
            <>
              <div className="result-banner"><span className="check">✓</span><div><strong>Output ready</strong><small>{result.name}</small></div><b>{formatBytes(result.size)}</b></div>
              <div className="parameter-grid">
                <div><span>Operation</span><strong>{operation === "convert" ? "Single codec" : "Encoding ladder"}</strong></div>
                <div><span>Codec</span><strong>{selectedCodec.label}</strong></div>
                {operation === "convert" && <div><span>Bitrate</span><strong>{bitrate} kbps</strong></div>}
                <div><span>Source</span><strong title={result.sourceName}>{result.sourceName}</strong></div>
              </div>
              {operation === "convert" && result.contentType.startsWith("video/") && <video className="preview" controls src={result.url} />}
              <a className="download" href={result.url} download={result.name}>Download result <span>↓</span></a>
            </>
          ) : <div className="empty-state"><span>◌</span><p>Nothing generated yet. Configure a job on the left.</p></div>}
        </section>
      </section>
      <footer>FastAPI + FFmpeg · Practice 2 <span>·</span> Results are generated on demand</footer>
    </main>
  );
}
