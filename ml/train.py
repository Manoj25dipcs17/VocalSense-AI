"""Train and compare Logistic Regression, SVM and Random Forest on RAVDESS speech.

Usage (from the project root):
    python -m ml.train
    python -m ml.train --n-jobs 4 --no-cache

All numbers written to ml/artifacts/metrics.json and reports/ come from the
held-out, actor-independent test set. Nothing is hard-coded.
"""
import argparse
import csv
import json
import time
import warnings
from datetime import datetime, timezone

import joblib
import numpy as np
from sklearn.base import clone
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, adjusted_rand_score, classification_report,
                             confusion_matrix, normalized_mutual_info_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from .config import (ARTIFACTS_DIR, BEST_MODEL_PATH, EMOTIONS, FEATURE_CACHE_PATH,
                     MANIFEST_PATH, METRICS_PATH, MODEL_KEYS, MODEL_LABELS, RAW_DIR,
                     REPORTS_DIR, SAMPLE_RATE)
from .features import feature_description

warnings.filterwarnings("ignore", message=".*probability.*", category=FutureWarning)


def candidate_models(seed: int, n_jobs: int):
    """(pipeline, hyper-parameter grid) for each classifier."""
    def pipe(clf):
        return Pipeline([("scaler", StandardScaler()), ("clf", clf)])
    return {
        "logistic_regression": (
            pipe(LogisticRegression(max_iter=5000, random_state=seed)),
            {"clf__C": [0.01, 0.1, 1.0, 10.0]},
        ),
        "svm": (
            pipe(SVC(kernel="rbf", probability=True, random_state=seed)),
            {"clf__C": [1, 10, 100], "clf__gamma": ["scale", 0.001]},
        ),
        "random_forest": (
            pipe(RandomForestClassifier(n_estimators=400, random_state=seed, n_jobs=n_jobs)),
            {"clf__max_depth": [None, 20], "clf__min_samples_leaf": [1, 2]},
        ),
    }


def split_actors(actors, test_actors=None, seed=42):
    """Actor-independent split: gender-balanced when possible (odd id = male)."""
    actors = sorted({int(a) for a in actors})
    if test_actors:
        test = sorted(int(a) for a in test_actors)
        unknown = set(test) - set(actors)
        if unknown:
            raise ValueError(f"Test actors not in dataset: {sorted(unknown)}")
    else:
        if len(actors) < 4:
            raise RuntimeError("Need recordings from at least 4 actors for an actor-independent split.")
        rng = np.random.RandomState(seed)
        male = [a for a in actors if a % 2 == 1]
        female = [a for a in actors if a % 2 == 0]
        n_test = max(2, round(len(actors) * 0.25))
        k_m = min(len(male), n_test // 2)
        k_f = min(len(female), n_test - k_m)
        test = sorted(list(rng.choice(male, k_m, replace=False)) + list(rng.choice(female, k_f, replace=False)))
        test = [int(a) for a in test]
    train = [a for a in actors if a not in test]
    return train, test


def compare_models(X_tr, y_tr, g_tr, X_te, y_te, seed=42, n_jobs=-1, cv_folds=4):
    """Tune each model with actor-grouped CV on the training actors, then score on the test actors."""
    results, fitted = {}, {}
    folds = max(2, min(cv_folds, len(set(g_tr))))
    for key, (pipe, grid) in candidate_models(seed, n_jobs).items():
        print(f"\n=== {MODEL_LABELS[key]} ===")
        t0 = time.perf_counter()
        search = GridSearchCV(pipe, grid, scoring="f1_macro", cv=GroupKFold(n_splits=folds),
                              n_jobs=1 if key == "random_forest" else n_jobs, refit=False)
        search.fit(X_tr, y_tr, groups=g_tr)
        tuning_s = time.perf_counter() - t0

        best = clone(pipe).set_params(**search.best_params_)
        t0 = time.perf_counter()
        best.fit(X_tr, y_tr)
        train_s = time.perf_counter() - t0

        t0 = time.perf_counter()
        pred = best.predict(X_te)
        infer_ms = (time.perf_counter() - t0) / len(X_te) * 1000

        p, r, f1, _ = precision_recall_fscore_support(y_te, pred, labels=EMOTIONS, average="macro", zero_division=0)
        cm = confusion_matrix(y_te, pred, labels=EMOTIONS)
        report = classification_report(y_te, pred, labels=EMOTIONS, output_dict=True, zero_division=0)
        results[key] = {
            "key": key,
            "name": MODEL_LABELS[key],
            "accuracy": float(accuracy_score(y_te, pred)),
            "precision_macro": float(p),
            "recall_macro": float(r),
            "f1_macro": float(f1),
            "train_seconds": round(train_s, 3),
            "tuning_seconds": round(tuning_s, 3),
            "inference_ms_per_sample": round(infer_ms, 3),
            "cv_f1_macro": float(search.best_score_),
            "best_params": {k.replace("clf__", ""): v for k, v in search.best_params_.items()},
            "per_class": {e: {k: float(report[e][k]) for k in ("precision", "recall", "f1-score", "support")} for e in EMOTIONS},
            "confusion_matrix": cm.tolist(),
        }
        fitted[key] = best
        print(f"accuracy={results[key]['accuracy']:.3f}  macro-F1={f1:.3f}  "
              f"train={train_s:.1f}s  best={results[key]['best_params']}")
    return results, fitted


def choose_best(results):
    return max(results.values(), key=lambda r: (r["f1_macro"], r["accuracy"]))["key"]


def run_kmeans(X, y, seed=42):
    """Optional exploratory clustering (unsupervised; not used for prediction)."""
    Xs = StandardScaler().fit_transform(X)
    km = KMeans(n_clusters=len(EMOTIONS), n_init=10, random_state=seed).fit(Xs)
    labels = np.asarray(y)
    purity = sum(np.bincount(np.unique(labels[km.labels_ == c], return_inverse=True)[1]).max()
                 for c in range(km.n_clusters) if (km.labels_ == c).any()) / len(labels)
    return {
        "k": len(EMOTIONS),
        "adjusted_rand_index": float(adjusted_rand_score(labels, km.labels_)),
        "normalized_mutual_info": float(normalized_mutual_info_score(labels, km.labels_)),
        "purity": float(purity),
        "note": "Exploratory only: clusters are computed without labels and are not used for prediction.",
    }


def write_reports(metrics):
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    with (REPORTS_DIR / "model_comparison.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["model", "accuracy", "precision_macro", "recall_macro", "f1_macro",
                    "train_seconds", "cv_f1_macro", "best_params"])
        for m in metrics["models"]:
            w.writerow([m["name"], f"{m['accuracy']:.4f}", f"{m['precision_macro']:.4f}",
                        f"{m['recall_macro']:.4f}", f"{m['f1_macro']:.4f}", m["train_seconds"],
                        f"{m['cv_f1_macro']:.4f}", json.dumps(m["best_params"])])
    for m in metrics["models"]:
        with (REPORTS_DIR / f"confusion_matrix_{m['key']}.csv").open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["true\\pred"] + EMOTIONS)
            for e, row in zip(EMOTIONS, m["confusion_matrix"]):
                w.writerow([e] + row)

    lines = ["# Training report", "",
             f"Generated: {metrics['trained_at']}", "",
             f"- Recordings used: {metrics['dataset']['n_samples']} "
             f"(train {metrics['dataset']['n_train']}, test {metrics['dataset']['n_test']})",
             f"- Train actors: {metrics['dataset']['train_actors']}",
             f"- Test actors (never seen in training): {metrics['dataset']['test_actors']}",
             f"- Best model (highest macro-F1 on the test actors): **{metrics['best_model_name']}**", "",
             "| Model | Accuracy | Precision (macro) | Recall (macro) | F1 (macro) | Train time (s) |",
             "|---|---|---|---|---|---|"]
    for m in metrics["models"]:
        lines.append(f"| {m['name']} | {m['accuracy']:.3f} | {m['precision_macro']:.3f} | "
                     f"{m['recall_macro']:.3f} | {m['f1_macro']:.3f} | {m['train_seconds']} |")
    (REPORTS_DIR / "training_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Train VocalSense AI models")
    ap.add_argument("--manifest", default=str(MANIFEST_PATH))
    ap.add_argument("--data-dir", default=str(RAW_DIR))
    ap.add_argument("--n-jobs", type=int, default=-1, help="CPU cores (-1 = all)")
    ap.add_argument("--no-cache", action="store_true", help="Re-extract features")
    ap.add_argument("--test-actors", default="", help="Comma list, e.g. 3,8,15,20 (default: gender-balanced random)")
    ap.add_argument("--cv-folds", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--skip-kmeans", action="store_true")
    args = ap.parse_args()

    from pathlib import Path
    from .dataset import build_dataset

    df, X = build_dataset(Path(args.manifest), Path(args.data_dir), args.n_jobs,
                          FEATURE_CACHE_PATH, use_cache=not args.no_cache)
    y = df["emotion"].to_numpy()
    actors = df["actor"].astype(int).to_numpy()

    test_list = [int(a) for a in args.test_actors.split(",") if a.strip()]
    train_actors, test_actors = split_actors(actors, test_list or None, args.seed)
    tr, te = np.isin(actors, train_actors), np.isin(actors, test_actors)
    print(f"Samples: {len(y)} | train {tr.sum()} (actors {train_actors}) | test {te.sum()} (actors {test_actors})")

    results, fitted = compare_models(X[tr], y[tr], actors[tr], X[te], y[te],
                                     seed=args.seed, n_jobs=args.n_jobs, cv_folds=args.cv_folds)
    best_key = choose_best(results)

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    trained_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for key, model in fitted.items():
        joblib.dump({"pipeline": model, "model_key": key, "model_name": MODEL_LABELS[key],
                     "trained_at": trained_at, "sample_rate": SAMPLE_RATE},
                    ARTIFACTS_DIR / f"{key}.joblib")
    joblib.dump({"pipeline": fitted[best_key], "model_key": best_key, "model_name": MODEL_LABELS[best_key],
                 "trained_at": trained_at, "sample_rate": SAMPLE_RATE}, BEST_MODEL_PATH)

    metrics = {
        "trained_at": trained_at,
        "emotions": EMOTIONS,
        "best_model": best_key,
        "best_model_name": MODEL_LABELS[best_key],
        "selection_rule": "Highest macro-F1 on the held-out test actors (ties broken by accuracy).",
        "dataset": {
            "name": "RAVDESS (speech only)",
            "n_samples": int(len(y)), "n_train": int(tr.sum()), "n_test": int(te.sum()),
            "train_actors": train_actors, "test_actors": test_actors,
            "class_counts": {e: int((y == e).sum()) for e in EMOTIONS},
        },
        "features": feature_description(),
        "models": [results[k] for k in MODEL_KEYS],
        "clustering": None if args.skip_kmeans else run_kmeans(X, y, args.seed),
    }
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_reports(metrics)
    print(f"\nBest model: {MODEL_LABELS[best_key]}")
    print(f"Saved: {BEST_MODEL_PATH}\n       {METRICS_PATH}\n       {REPORTS_DIR}")


if __name__ == "__main__":
    main()
