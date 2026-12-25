import { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Banner, ResultCard } from "../components/Common";

const MAX_MB = 20;

export default function AudioAnalysis() {
  const [file, setFile] = useState(null);
  const [url, setUrl] = useState("");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [over, setOver] = useState(false);
  const [roundTrip, setRoundTrip] = useState(null);
  const input = useRef(null);

  useEffect(() => () => url && URL.revokeObjectURL(url), [url]);

  function choose(f) {
    setResult(null);
    setError("");
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".wav")) return setError("Please choose a .wav file.");
    if (f.size > MAX_MB * 1024 * 1024) return setError(`File is larger than ${MAX_MB} MB.`);
    setFile(f);
    setUrl(URL.createObjectURL(f));
  }

  async function analyze() {
    setBusy(true);
    setError("");
    const t0 = performance.now();
    try {
      setResult(await api.predictUpload(file));
      setRoundTrip(performance.now() - t0);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div className="page-head"><h1>Audio Analysis</h1><p>Upload a WAV recording of speech to predict the emotion.</p></div>
      <Banner>{error}</Banner>
      <div className="grid cols-2">
        <div className="card">
          <div
            className={`dropzone ${over ? "over" : ""}`}
            onClick={() => input.current.click()}
            onKeyDown={(e) => e.key === "Enter" && input.current.click()}
            onDragOver={(e) => { e.preventDefault(); setOver(true); }}
            onDragLeave={() => setOver(false)}
            onDrop={(e) => { e.preventDefault(); setOver(false); choose(e.dataTransfer.files[0]); }}
            tabIndex={0} role="button"
          >
            <strong>{file ? file.name : "Drop a WAV file here"}</strong>
            <div className="muted small">{file ? `${(file.size / 1024).toFixed(0)} KB` : "or click to browse (max 20 MB)"}</div>
            <input ref={input} type="file" accept=".wav,audio/wav,audio/x-wav" hidden onChange={(e) => choose(e.target.files[0])} />
          </div>
          {url && <audio controls src={url} />}
          <div className="row" style={{ marginTop: 14 }}>
            <button className="btn" disabled={!file || busy} onClick={analyze}>{busy ? "Analyzing…" : "Analyze"}</button>
            <button className="btn secondary" disabled={!file || busy}
              onClick={() => { setFile(null); setUrl(""); setResult(null); setError(""); input.current.value = ""; }}>Clear</button>
          </div>
        </div>
        {result ? (
          <div>
            <ResultCard result={result} />
            <dl className="meta" style={{ marginTop: 16 }}>
              <div><dt>Processing time</dt><dd>{result.processing_ms} ms</dd></div>
              <div><dt>Round trip</dt><dd>{roundTrip ? `${roundTrip.toFixed(0)} ms` : "-"}</dd></div>
              <div><dt>Audio length</dt><dd>{result.duration_sec}s</dd></div>
            </dl>
          </div>
        ) : (
          <div className="card empty">Results will appear here after you analyze a file.</div>
        )}
      </div>
    </div>
  );
}
