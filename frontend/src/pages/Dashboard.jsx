import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import { Badge, Banner } from "../components/Common";
import { cap, formatDate, pct } from "../emotions";

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([api.stats(), api.history({ limit: 5 })])
      .then(([s, h]) => { setStats(s); setRecent(h.items); })
      .catch((e) => setError(e.message));
  }, []);

  return (
    <div>
      <div className="page-head">
        <h1>Dashboard</h1>
        <p>Detect emotions from speech in real time or from a WAV file.</p>
      </div>
      <Banner>{error}</Banner>
      <div className="grid cols-2">
        <div className="card">
          <div className="muted small">Total predictions</div>
          <div className="stat-num">{stats ? stats.total_predictions : "-"}</div>
        </div>
        <div className="card">
          <div className="muted small">Latest emotion</div>
          <div className="stat-num">{stats?.latest ? cap(stats.latest.emotion) : "-"}</div>
          {stats?.latest && <div className="muted small">{pct(stats.latest.confidence)} · {formatDate(stats.latest.created_at)}</div>}
        </div>
      </div>
      <div className="grid cols-2" style={{ marginTop: 16 }}>
        <Link className="btn" to="/live">Start live detection</Link>
        <Link className="btn secondary" to="/analysis">Analyze a WAV file</Link>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <div className="row between"><h2>Recent predictions</h2><Link to="/history">View all</Link></div>
        {recent.length === 0 ? (
          <div className="empty">No predictions yet. Analyze a file or start live detection.</div>
        ) : (
          <div className="table-wrap">
            <table>
              <thead><tr><th>Time</th><th>Source</th><th>Emotion</th><th>Confidence</th></tr></thead>
              <tbody>
                {recent.map((r) => (
                  <tr key={r.id}>
                    <td>{formatDate(r.created_at)}</td><td>{r.filename}</td>
                    <td><Badge emotion={r.emotion} /></td><td className="num">{pct(r.confidence)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
