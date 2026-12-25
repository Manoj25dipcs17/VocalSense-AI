import { useCallback, useEffect, useState } from "react";
import { api } from "../api";
import { Badge, Banner, ResultCard } from "../components/Common";
import { EMOTIONS, cap, formatDate, pct } from "../emotions";

export default function History() {
  const [search, setSearch] = useState("");
  const [emotion, setEmotion] = useState("");
  const [data, setData] = useState({ total: 0, items: [] });
  const [error, setError] = useState("");
  const [detail, setDetail] = useState(null);

  const load = useCallback(() => {
    api.history({ search, emotion }).then((d) => { setData(d); setError(""); }).catch((e) => setError(e.message));
  }, [search, emotion]);

  useEffect(() => {
    const t = setTimeout(load, 250); // debounce typing
    return () => clearTimeout(t);
  }, [load]);

  async function open(id) {
    try { setDetail(await api.historyItem(id)); } catch (e) { setError(e.message); }
  }

  async function clearAll() {
    if (!window.confirm("Delete all prediction history? This cannot be undone.")) return;
    try { await api.clearHistory(); setDetail(null); load(); } catch (e) { setError(e.message); }
  }

  return (
    <div>
      <div className="page-head"><h1>Prediction History</h1><p>All uploaded-file and live predictions saved in the database.</p></div>
      <Banner>{error}</Banner>
      <div className="card">
        <div className="row between">
          <div className="row">
            <input type="search" placeholder="Search by file or emotion" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search history" />
            <select value={emotion} onChange={(e) => setEmotion(e.target.value)} aria-label="Filter by emotion">
              <option value="">All emotions</option>
              {EMOTIONS.map((e) => <option key={e} value={e}>{cap(e)}</option>)}
            </select>
          </div>
          <button className="btn danger" onClick={clearAll} disabled={data.total === 0 && !search && !emotion}>Clear history</button>
        </div>
        {data.items.length === 0 ? (
          <div className="empty">{search || emotion ? "No predictions match your filters." : "No predictions saved yet."}</div>
        ) : (
          <div className="table-wrap" style={{ marginTop: 12 }}>
            <table>
              <thead><tr><th>Time</th><th>Source</th><th>File</th><th>Emotion</th><th>Confidence</th><th /></tr></thead>
              <tbody>
                {data.items.map((r) => (
                  <tr key={r.id}>
                    <td>{formatDate(r.created_at)}</td><td>{cap(r.source)}</td><td>{r.filename}</td>
                    <td><Badge emotion={r.emotion} /></td><td className="num">{pct(r.confidence)}</td>
                    <td><button className="link-btn" onClick={() => open(r.id)}>View details</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <p className="muted small" style={{ marginTop: 10 }}>{data.total} result{data.total === 1 ? "" : "s"}</p>
      </div>

      {detail && (
        <div className="overlay" onClick={() => setDetail(null)}>
          <div className="modal" role="dialog" aria-modal="true" onClick={(e) => e.stopPropagation()}>
            <div className="row between" style={{ marginBottom: 12 }}>
              <h2>Prediction #{detail.id}</h2>
              <button className="btn secondary" onClick={() => setDetail(null)}>Close</button>
            </div>
            <ResultCard result={detail} />
            <dl className="meta" style={{ marginTop: 14 }}>
              <div><dt>Time</dt><dd>{formatDate(detail.created_at)}</dd></div>
              <div><dt>Source</dt><dd>{cap(detail.source)}</dd></div>
              <div><dt>Processing</dt><dd>{detail.processing_ms} ms</dd></div>
              <div><dt>Audio length</dt><dd>{detail.duration_sec}s</dd></div>
              {detail.source === "live" && <div><dt>Windows</dt><dd>{detail.windows}</dd></div>}
            </dl>
          </div>
        </div>
      )}
    </div>
  );
}
