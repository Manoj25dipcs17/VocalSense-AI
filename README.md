# VocalSense AI – Speech Emotion Recognition

Detects emotion from speech (neutral, calm, happy, sad, angry, fearful, disgust, surprised)
from the **microphone (live)** or an **uploaded WAV file**, shows a score for every emotion
and gives a simple suggestion for what to do next.

```
VocalSense-AI/
├── frontend/   React app (5 pages)
├── backend/    FastAPI API, database code, tests
├── ml/         audio processing and model setup script
├── data/       ravdess_speech_manifest.csv  +  raw/ (put the audio here)
├── reports/    generated files
└── scripts/    make_manifest.py (rebuilds the manifest)
```

## Requirements (install once)
- Python 3.10, 3.11 or 3.12 (tick **Add Python to PATH** when installing)
- Node.js 18+ (LTS)
- MySQL 8 (optional – without it the app uses a local SQLite file automatically)
- Chrome or Edge (for the microphone)
- Internet connection for installing packages and downloading the dataset

## Setup and run (Windows)

PowerShell users: run this once so scripts are allowed:
```
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 1. Create the Python environment
```
cd "D:\path\to\VocalSense-AI"
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```
(In Command Prompt use `venv\Scripts\activate` instead of the `.ps1` line. Run one command at a time.)

### 2. Download the dataset
Download **Audio_Speech_Actors_01-24.zip** from https://zenodo.org/record/1188976
and extract it into `data\raw\` so that `data\raw\Actor_01\...wav` exists. (Details: `data\raw\README.md`.)

### 3. (Optional) MySQL
Skip to use SQLite. For MySQL: run `CREATE DATABASE vocalsense;`, then
```
copy backend\.env.example backend\.env
notepad backend\.env
```
and set `DATABASE_URL=mysql+pymysql://root:YOUR_PASSWORD@localhost:3306/vocalsense`.
If MySQL can't be reached, the app falls back to SQLite and shows a notice.

### 4. Prepare the model (once, takes several minutes)
With `(venv)` active, in the project folder:
```
python -m ml.train
```
It is finished when it prints "Saved: ...best_model.joblib".

### 5. Start the backend (Terminal 1)
```
cd backend
uvicorn app.main:app --port 8000
```
Check http://localhost:8000/api/health – it should show `"model_loaded": true`.

### 6. Start the frontend (Terminal 2)
```
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** and allow the microphone when asked.

### 7. Tests (optional)
```
cd backend
pytest
```

## Pages
- **Dashboard** – total predictions, latest emotion, shortcuts, recent predictions
- **Live Detection** – microphone, live waveform, timer, emotion, scores and suggestions
- **Audio Analysis** – upload/drag-and-drop a WAV, playback, results and suggestions
- **Prediction History** – search, emotion filter, details, clear history
- **About Project** – objective, dataset, technology stack, limitations

Suggestions shown after each prediction can be edited in `frontend/src/suggestions.js`.

## API
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | backend, model and database status |
| POST | `/api/predict/upload` | WAV file → emotion + 8 scores (saved to history) |
| POST | `/api/predict/live` | one live microphone window (WAV + `session_id`) |
| GET | `/api/history`, `/api/history/{id}` | list (search, emotion filter) / details |
| DELETE | `/api/history` | clear history |
| GET | `/api/stats` | dashboard numbers |

## Troubleshooting
- **"Model file not found"** → do step 4, then restart the backend.
- **Microphone blocked** → click the lock icon in the address bar → allow microphone; use `http://localhost`.
- **"Cannot reach the backend"** → start the backend (step 5).
- **`No .wav files ... found`** → dataset folder is wrong (step 2).
- **pip/npm "getaddrinfo failed"** → no internet; check your connection or use a hotspot.
- Only WAV files are accepted.

## Limitations
- Built on acted speech from 24 actors saying 2 sentences; accuracy on real everyday speech will be lower
  (background noise, accents, other languages, spontaneous emotion).
- Emotion labels are a simplification; do not use the output to make decisions about people.
- Suggestions are general wellbeing tips, not medical advice.

## Not tested by the author
Generated without internet access, so these were not run: the model setup on the real dataset,
the backend server, `pytest`, `npm install`/`npm run dev`, MySQL, and the browser/microphone flow
(JSX files were only syntax-checked).
