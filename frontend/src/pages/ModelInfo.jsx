import { useEffect, useState } from "react";
import { api } from "../api";
import { Banner } from "../components/Common";
import { EMOTIONS, cap, formatDate, pct } from "../emotions";

const ALGOS = [
  ["Logistic Regression", "A linear classifier that estimates the probability of each emotion from the audio features. Fast and a good baseline."],
  ["Support Vector Machine (RBF)", "Finds the boundary that best separates emotions in a high-dimensional space using a non-linear (RBF) kernel."],
  ["Random Forest", "Many decision trees vote on the emotion. Handles non-linear patterns and is robust to noisy features."],
  ["K-Means (exploratory)", "Groups recordings without using labels, to see whether emotions form natural clusters. Not used for predictions."],
];

export default function ModelInfo() {
  const [info, setInfo] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api.modelInfo().then(setInfo).catch((e) => setError(e.message)); }, []);

  const m = info?.metrics;
  const best = m?.models.find((x) => x.key === m.best_model);

  return (
    <div>
      <div className="page-head"><h1>Model Information</h1><p>Algorithms, features and the results measured on actors the models never saw during training.</p></div>
      <Banner>{error}</Banner>
      <Banner type="warn">{info && !m ? info.message : ""}</Banner>

      <div className="card">
        <h2>Algorithms</h2>
        <ul className="plain">{ALGOS.map(([n, d]) => <li key={n}><strong>{n}</strong>: {d}</li>)}</ul>
      </div>

      {m && (
        <>
          <div className="card">
            <h2>Comparison on the test set</h2>
            <p className="muted small">
              Trained {formatDate(m.trained_at)} · {m.dataset.n_train} training / {m.dataset.n_test} test recordings · test actors {m.dataset.test_actors.join(", ")}
            </p>
            <p>Best model: <strong>{m.best_model_name}</strong> <span className="muted small">({m.selection_rule})</span></p>
            <div className="table-wrap">
              <table>
                <thead><tr><th>Model</th><th>Accuracy</th><th>Precision</th><th>Recall</th><th>Macro-F1</th><th>Training time</th></tr></thead>
                <tbody>
                  {m.models.map((x) => (
                    <tr key={x.key} className={x.key === m.best_model ? "best" : ""}>
                      <td>{x.name}{x.key === m.best_model ? " ★" : ""}</td>
                      <td className="num">{pct(x.accuracy)}</td><td className="num">{pct(x.precision_macro)}</td>
                      <td className="num">{pct(x.recall_macro)}</td><td className="num">{pct(x.f1_macro)}</td>
                      <td className="num">{x.train_seconds}s</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <p className="muted small" style={{ marginTop: 8 }}>Precision, recall and F1 are macro-averaged over the eight emotions.</p>
          </div>

          {best && (
            <div className="card">
              <h2>Confusion matrix · {best.name}</h2>
              <p className="muted small">Rows are the true emotion, columns the predicted emotion (test set).</p>
              <div className="table-wrap">
                <table className="cm">
                  <thead><tr><th />{EMOTIONS.map((e) => <th key={e}>{cap(e)}</th>)}</tr></thead>
                  <tbody>
                    {best.confusion_matrix.map((row, i) => {
                      const sum = row.reduce((a, b) => a + b, 0) || 1;
                      return (
                        <tr key={i}>
                          <th>{cap(EMOTIONS[i])}</th>
                          {row.map((v, j) => (
                            <td key={j} style={{ background: `rgba(139,92,246,${(v / sum) * 0.85})` }}>{v}</td>
                          ))}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="card">
            <h2>Feature extraction</h2>
            <p className="muted small">
              Audio is resampled to {m.features.sample_rate} Hz, silence is trimmed and the volume normalized. Each recording becomes {m.features.total_features} numbers (mean and standard deviation over time):
            </p>
            <ul className="plain">{m.features.groups.map((g) => <li key={g.name}><strong>{g.name}</strong> ({g.count}): {g.detail}</li>)}</ul>
          </div>

          {m.clustering && (
            <div className="card">
              <h2>K-Means exploration</h2>
              <p className="muted small">{m.clustering.note}</p>
              <dl className="meta">
                <div><dt>Clusters</dt><dd>{m.clustering.k}</dd></div>
                <div><dt>Purity</dt><dd>{pct(m.clustering.purity)}</dd></div>
                <div><dt>Adjusted Rand</dt><dd>{m.clustering.adjusted_rand_index.toFixed(3)}</dd></div>
                <div><dt>NMI</dt><dd>{m.clustering.normalized_mutual_info.toFixed(3)}</dd></div>
              </dl>
            </div>
          )}
        </>
      )}
    </div>
  );
}
