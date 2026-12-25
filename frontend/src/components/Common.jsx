import { useEffect, useRef } from "react";
import { EMOTIONS, EMOTION_COLORS, cap, pct } from "../emotions";
import { SUGGESTIONS } from "../suggestions";

export function Badge({ emotion }) {
  return (
    <span className="badge">
      <span className="swatch" style={{ background: EMOTION_COLORS[emotion] }} />
      {cap(emotion)}
    </span>
  );
}

export function Banner({ type = "error", children }) {
  if (!children) return null;
  return <div className={`banner ${type}`} role={type === "error" ? "alert" : "status"}>{children}</div>;
}

export function EmotionScores({ scores }) {
  const top = EMOTIONS.reduce((a, b) => ((scores[b] ?? 0) > (scores[a] ?? 0) ? b : a), EMOTIONS[0]);
  return (
    <div className="scores">
      {EMOTIONS.map((e) => (
        <div key={e} className={`score ${e === top ? "top" : ""}`}>
          <span>{cap(e)}</span>
          <div className="bar"><span style={{ width: `${(scores[e] ?? 0) * 100}%`, background: EMOTION_COLORS[e] }} /></div>
          <span className="val">{pct(scores[e] ?? 0)}</span>
        </div>
      ))}
    </div>
  );
}

export function ResultCard({ result }) {
  return (
    <div className="card">
      <div className="muted small">Predicted emotion</div>
      <div className="hero-emotion" style={{ color: EMOTION_COLORS[result.emotion] }}>{cap(result.emotion)}</div>
      <p className="muted">Confidence {pct(result.confidence)}</p>
      <EmotionScores scores={result.scores} />
      <Suggestions emotion={result.emotion} />
    </div>
  );
}

export function Suggestions({ emotion }) {
  const s = SUGGESTIONS[emotion];
  if (!s) return null;
  return (
    <div className="tips" style={{ borderColor: EMOTION_COLORS[emotion] }}>
      <h3>What you can do</h3>
      <p className="muted small">{s.message}</p>
      <ul className="plain">{s.tips.map((t) => <li key={t}>{t}</li>)}</ul>
    </div>
  );
}

export function Waveform({ analyser }) {
  const ref = useRef(null);
  useEffect(() => {
    const canvas = ref.current;
    const ctx = canvas.getContext("2d");
    let raf;
    const data = analyser ? new Uint8Array(analyser.fftSize) : null;
    const draw = () => {
      const w = (canvas.width = canvas.clientWidth * devicePixelRatio);
      const h = (canvas.height = canvas.clientHeight * devicePixelRatio);
      ctx.clearRect(0, 0, w, h);
      ctx.lineWidth = 2 * devicePixelRatio;
      const g = ctx.createLinearGradient(0, 0, w, 0);
      g.addColorStop(0, "#8b5cf6");
      g.addColorStop(1, "#4f8cff");
      ctx.strokeStyle = g;
      ctx.beginPath();
      if (analyser) {
        analyser.getByteTimeDomainData(data);
        data.forEach((v, i) => {
          const x = (i / (data.length - 1)) * w;
          const y = (v / 255) * h;
          i ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
        });
      } else {
        ctx.moveTo(0, h / 2);
        ctx.lineTo(w, h / 2);
      }
      ctx.stroke();
      raf = requestAnimationFrame(draw);
    };
    draw();
    return () => cancelAnimationFrame(raf);
  }, [analyser]);
  return <canvas ref={ref} className="wave" aria-label="Live audio waveform" />;
}
