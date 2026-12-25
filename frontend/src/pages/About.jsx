export default function About() {
  return (
    <div>
      <div className="page-head"><h1>About Project</h1><p>VocalSense AI is a Speech Emotion Recognition system.</p></div>
      <div className="stack">
        <div className="card">
          <h2>Objective</h2>
          <p>Predict a speaker's emotion from audio, either live from the microphone or from an uploaded WAV file, and show a score for each of eight emotions.</p>
        </div>
        <div className="card">
          <h2>Dataset</h2>
          <p>RAVDESS (Ryerson Audio-Visual Database of Emotional Speech and Song), speech recordings only: 1,440 clips from 24 professional actors (12 male, 12 female) saying two sentences in a North American accent.</p>
          <p>Emotions: neutral, calm, happy, sad, angry, fearful, disgust, surprised. Source: zenodo.org/record/1188976.</p>
        </div>
        <div className="card">
          <h2>Technology stack</h2>
          <ul className="plain">
            <li>Frontend: React, HTML, CSS, JavaScript (Vite)</li>
            <li>Backend: Python, FastAPI</li>
            <li>Machine learning: scikit-learn, Librosa, NumPy, Pandas</li>
            <li>Database: MySQL with SQLAlchemy (SQLite fallback)</li>
          </ul>
        </div>
        <div className="card">
          <h2>Limitations</h2>
          <ul className="plain">
            <li>Trained on acted emotions from 24 actors; accuracy on everyday, spontaneous speech will be lower.</li>
            <li>Only two sentences are spoken in the dataset, so the model may not generalize to other content, accents, languages or noisy rooms.</li>
            <li>Microphone quality and background noise affect results. Live predictions use short 3-second windows.</li>
            <li>Emotion labels are a simplification: people express emotions differently. Do not use for decisions about people.</li>
          </ul>
        </div>
      </div>
    </div>
  );
}
