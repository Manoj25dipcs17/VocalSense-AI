"""Build the training matrix from the RAVDESS manifest and the downloaded audio."""
from pathlib import Path

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from .config import EMOTIONS, FEATURE_VERSION, RAW_DIR, SAMPLE_RATE
from .features import extract_features, load_audio


def read_manifest(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Manifest not found: {path}")
    df = pd.read_csv(path, dtype={"emotion_code": str, "vocal_channel": str})
    missing = {"file_name", "actor", "emotion"} - set(df.columns)
    if missing:
        raise ValueError(f"Manifest is missing columns: {sorted(missing)}")
    if "vocal_channel" in df.columns:  # speech only (channel 01)
        df = df[df["vocal_channel"].str.zfill(2).isin(["01"])]
    return df[df["emotion"].isin(EMOTIONS)].reset_index(drop=True)


def locate_files(df: pd.DataFrame, raw_dir: Path = RAW_DIR):
    """Match manifest rows to .wav files anywhere below raw_dir."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Dataset folder not found: {raw_dir}")
    index = {p.name: p for p in raw_dir.rglob("*.wav")}
    paths = df["file_name"].map(index.get)
    found = paths.notna()
    return df[found].reset_index(drop=True), [str(p) for p in paths[found]], int((~found).sum())


def _one(path: str) -> np.ndarray:
    return extract_features(load_audio(path, SAMPLE_RATE), SAMPLE_RATE)


def build_dataset(manifest_path: Path, raw_dir: Path = RAW_DIR, n_jobs: int = -1,
                  cache_path: Path = None, use_cache: bool = True):
    df = read_manifest(manifest_path)
    df, paths, n_missing = locate_files(df, raw_dir)
    if len(df) == 0:
        raise RuntimeError(
            f"No .wav files from the manifest were found under {raw_dir}.\n"
            "Download Audio_Speech_Actors_01-24.zip from https://zenodo.org/record/1188976 "
            "and extract it into data/raw/ (see README)."
        )
    if n_missing:
        print(f"WARNING: {n_missing} manifest recordings were not found on disk and are skipped.")

    key = f"v{FEATURE_VERSION}:{len(df)}:{df['file_name'].iloc[0]}:{df['file_name'].iloc[-1]}"
    if use_cache and cache_path is not None and cache_path.exists():
        cached = np.load(cache_path, allow_pickle=True)
        if str(cached["key"]) == key:
            print(f"Using cached features: {cache_path}")
            return df, cached["X"]

    print(f"Extracting features from {len(df)} recordings ...")
    X = np.vstack(Parallel(n_jobs=n_jobs, verbose=5)(delayed(_one)(p) for p in paths))
    if cache_path is not None:
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache_path, X=X, key=key)
    return df, X
