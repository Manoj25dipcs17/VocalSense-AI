import { useEffect, useState } from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import { api } from "./api";
import { Banner } from "./components/Common";
import Dashboard from "./pages/Dashboard";
import LiveDetection from "./pages/LiveDetection";
import AudioAnalysis from "./pages/AudioAnalysis";
import History from "./pages/History";
import About from "./pages/About";

const LINKS = [
  ["/", "Dashboard"], ["/live", "Live Detection"], ["/analysis", "Audio Analysis"],
  ["/history", "Prediction History"], ["/about", "About Project"],
];

export default function App() {
  const [health, setHealth] = useState(null);
  useEffect(() => {
    const check = () => api.health().then(setHealth).catch(() => setHealth(null));
    check();
    const t = setInterval(check, 8000);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">V</span>VocalSense AI</div>
        <nav className="nav">
          {LINKS.map(([to, label]) => (
            <NavLink key={to} to={to} end={to === "/"}>{label}</NavLink>
          ))}
        </nav>
        <div className="status">
          <span className={`dot ${health ? "ok" : "bad"}`} />
          {health ? `Backend online · ${health.database}` : "Backend offline"}
        </div>
      </aside>
      <main className="main">
        {!health && <Banner type="error">Cannot reach the backend at {api.base}. Start it (see README, step 6).</Banner>}
        {health && !health.model_loaded && (
          <Banner type="warn">Model file not found. Run <code>python -m ml.train</code> once from the project folder, then restart the backend.</Banner>
        )}
        {health?.database_fallback && (
          <Banner type="info">MySQL was not reachable, so history is stored in a local SQLite file instead.</Banner>
        )}
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/live" element={<LiveDetection />} />
          <Route path="/analysis" element={<AudioAnalysis />} />
          <Route path="/history" element={<History />} />
          <Route path="/about" element={<About />} />
        </Routes>
      </main>
    </div>
  );
}
