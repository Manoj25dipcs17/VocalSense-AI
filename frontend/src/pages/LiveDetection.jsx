import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../api";
import { Banner, ResultCard, Waveform } from "../components/Common";
import { EMOTIONS } from "../emotions";
import { downsample, encodeWav } from "../wav";

const WINDOW_SEC = 3;   // each prediction uses the latest 3 s of audio
const HOP_MS = 1500;    // a new window every 1.5 s => windows overlap by 50%
const MIN_SEC = 2;      // wait for at least 2 s before the first prediction
const TARGET_RATE = 16000;

const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;

function micError(e) {
  if (e.name === "NotAllowedError" || e.name === "SecurityError")
    return "Microphone permission was denied. Allow microphone access in your browser's address bar, then press Start again.";
  if (e.name === "NotFoundError") return "No microphone was found. Connect one and try again.";
  if (e.name === "NotReadableError") return "The microphone is in use by another application.";
  return `Could not start the microphone: ${e.message}`;
}

export default function LiveDetection() {
  const [listening, setListening] = useState(false);
  const [analyser, setAnalyser] = useState(null);
  const [elapsed, setElapsed] = useState(0);
  const [result, setResult] = useState(null);
  const [silent, setSilent] = useState(false);
  const [windows, setWindows] = useState(0);
  const [error, setError] = useState("");
  const r = useRef({});

  const stop = useCallback(() => {
    const s = r.current;
    clearInterval(s.hop);
    clearInterval(s.clock);
    s.abort?.abort();
    s.proc && (s.proc.onaudioprocess = null);
    s.proc?.disconnect();
    s.source?.disconnect();
    s.stream?.getTracks().forEach((t) => t.stop()); // release the microphone
    s.ctx && s.ctx.state !== "closed" && s.ctx.close();
    r.current = {};
    setAnalyser(null);
    setListening(false);
  }, []);

  useEffect(() => stop, [stop]);

  async function start() {
    setError(""); setResult(null); setSilent(false); setWindows(0); setElapsed(0);
    if (!navigator.mediaDevices?.getUserMedia)
      return setError("This browser cannot access the microphone. Use Chrome or Edge on http://localhost.");
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: { channelCount: 1, echoCancellation: false, noiseSuppression: true, autoGainControl: true },
      });
    } catch (e) {
      return setError(micError(e));
    }
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    await ctx.resume();
    const source = ctx.createMediaStreamSource(stream);
    const an = ctx.createAnalyser();
    an.fftSize = 2048;
    source.connect(an);
    const proc = ctx.createScriptProcessor(4096, 1, 1);
    source.connect(proc);
    proc.connect(ctx.destination); // output stays silent (we never write to it)

    const sessionId = crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random();
    const s = { stream, ctx, source, proc, chunks: [], total: 0, busy: false, sessionId, history: [] };
    const maxSamples = WINDOW_SEC * ctx.sampleRate;
    proc.onaudioprocess = (e) => {
      const c = new Float32Array(e.inputBuffer.getChannelData(0));
      s.chunks.push(c);
      s.total += c.length;
      while (s.chunks.length > 1 && s.total - s.chunks[0].length >= maxSamples) s.total -= s.chunks.shift().length;
    };

    const t0 = Date.now();
    s.clock = setInterval(() => setElapsed((Date.now() - t0) / 1000), 250);
    s.hop = setInterval(async () => {
      if (s.busy || s.total < MIN_SEC * ctx.sampleRate) return;
      const all = new Float32Array(s.total);
      let o = 0;
      s.chunks.forEach((c) => { all.set(c, o); o += c.length; });
      const win = all.subarray(Math.max(0, all.length - maxSamples));
      const blob = encodeWav(downsample(win, ctx.sampleRate, TARGET_RATE), TARGET_RATE);
      s.busy = true;
      s.abort = new AbortController();
      try {
        const res = await api.predictLive(blob, sessionId, s.abort.signal);
        if (r.current.sessionId !== sessionId) return; // stopped meanwhile
        setError("");
        setWindows((n) => n + 1);
        if (res.silent) {
          s.history = [];
          setSilent(true);
        } else {
          // average the last 3 windows so the display is steadier
          s.history.push(res.scores);
          if (s.history.length > 3) s.history.shift();
          const avg = Object.fromEntries(
            EMOTIONS.map((e) => [e, s.history.reduce((a, h) => a + (h[e] || 0), 0) / s.history.length])
          );
          const top = EMOTIONS.reduce((a, b) => (avg[b] > avg[a] ? b : a));
          setSilent(false);
          setResult({ ...res, scores: avg, emotion: top, confidence: avg[top] });
        }
      } catch (e) {
        if (e.name === "AbortError") return;
        setError(e.message);
        if (e.status === 503) stop();
      } finally {
        s.busy = false;
      }
    }, HOP_MS);

    r.current = s;
    setAnalyser(an);
    setListening(true);
  }

  return (
    <div>
      <div className="page-head">
        <h1>Live Detection</h1>
        <p>Speak into your microphone. Every 1.5 seconds the latest 3 seconds of audio are analyzed.</p>
      </div>
      <Banner>{error}</Banner>
      <div className="card">
        <Waveform analyser={analyser} />
        <div className="row between" style={{ marginTop: 14 }}>
          <div className="row">
            {!listening
              ? <button className="btn" onClick={start}>Start Listening</button>
              : <button className="btn stop" onClick={stop}>Stop Listening</button>}
            <span className="timer">{listening && <span className="rec-dot" />}{fmt(elapsed)}</span>
          </div>
          <span className="muted small">{listening ? `${windows} windows analyzed` : "Microphone is off"}</span>
        </div>
      </div>
      <div style={{ marginTop: 16 }}>
        {silent && listening && <Banner type="info">No clear speech detected in the last window. Speak a full sentence, a little louder or closer to the microphone.</Banner>}
        {result
          ? <>
              <ResultCard result={result} />
              <p className="muted small" style={{ marginTop: 8 }}>
                {result.processing_ms} ms per window
              </p>
            </>
          : <div className="card empty">{listening ? "Listening… first result appears after about 2 seconds of speech." : "Press Start Listening to begin."}</div>}
      </div>
    </div>
  );
}
