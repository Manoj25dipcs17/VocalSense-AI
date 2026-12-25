"""Regenerate data/ravdess_speech_manifest.csv from the official RAVDESS naming scheme.

Filename: MM-VV-EE-II-SS-RR-AA.wav
  MM modality (03 = audio-only), VV vocal channel (01 = speech), EE emotion,
  II intensity (01 normal, 02 strong), SS statement, RR repetition, AA actor (odd = male).
Speech set: 24 actors x 60 clips = 1,440 recordings (neutral has no strong intensity).
"""
import csv
from pathlib import Path

CODES = {1: "neutral", 2: "calm", 3: "happy", 4: "sad", 5: "angry", 6: "fearful", 7: "disgust", 8: "surprised"}
STATEMENTS = {1: "Kids are talking by the door", 2: "Dogs are sitting by the door"}
INTENSITY = {1: "normal", 2: "strong"}

out = Path(__file__).resolve().parent.parent / "data" / "ravdess_speech_manifest.csv"
rows = []
for actor in range(1, 25):
    for emo in range(1, 9):
        for inten in (1, 2):
            if emo == 1 and inten == 2:
                continue
            for stmt in (1, 2):
                for rep in (1, 2):
                    name = f"03-01-{emo:02d}-{inten:02d}-{stmt:02d}-{rep:02d}-{actor:02d}.wav"
                    rows.append({
                        "file_name": name,
                        "relative_path": f"Actor_{actor:02d}/{name}",
                        "actor": actor,
                        "gender": "male" if actor % 2 else "female",
                        "modality": "03",
                        "vocal_channel": "01",
                        "emotion_code": f"{emo:02d}",
                        "emotion": CODES[emo],
                        "intensity": INTENSITY[inten],
                        "statement": STATEMENTS[stmt],
                        "repetition": rep,
                    })
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
print(f"Wrote {len(rows)} rows to {out}")
