"""Reproducible stress classification baseline. Final test is never used to fit.

Usage: python -m heart_platform.ml.train --train dataset/train.csv --test dataset/test.csv
These labels represent task conditions in the source dataset, NOT clinical stress diagnoses.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split

from heart_platform.ml.features import EXCLUDED, FEATURES_LIVE5, TARGET


def file_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_data(train: pd.DataFrame, test: pd.DataFrame, features: list[str]) -> None:
    required = set(features) | {TARGET}
    if (required - set(train.columns)) or (required - set(test.columns)):
        raise ValueError("Missing required feature/target columns in train/test")
    if train[features].isnull().any().any() or test[features].isnull().any().any():
        raise ValueError("Missing feature values. Imputation must be train-only, not implicit")
    for data in [train, test]:
        if not np.isfinite(data[features].to_numpy(dtype=np.float64)).all():
            raise ValueError("Non-finite input feature detected")
    if set(test[TARGET]) - set(train[TARGET]):
        raise ValueError("Test labels not present in training")
    if set(features).intersection(EXCLUDED):
        raise ValueError("Target and identifiers are not allowed as features")


def train_pipeline(train_path: Path, test_path: Path, out_dir: Path, full_features=False,
                   trees=80, depth=10) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    train = pd.read_csv(train_path)
    test = pd.read_csv(test_path)
    features = [c for c in train.columns if c not in EXCLUDED] if full_features else list(FEATURES_LIVE5)
    validate_data(train, test, features)
    training_x, valid_x, training_y, valid_y = train_test_split(
        train[features], train[TARGET], test_size=0.15, stratify=train[TARGET], random_state=42,
    )
    model = HistGradientBoostingClassifier(
        max_iter=trees, max_leaf_nodes=31, max_depth=depth,
        class_weight="balanced", l2_regularization=0.1,
        early_stopping=True, random_state=42,
    )
    print(f"Training {len(training_x):,} rows, {len(features)} features, {trees} boosting iterations...", flush=True)
    model.fit(training_x, training_y)
    def evaluate(x, y):
        prediction = model.predict(x)
        return {
            "accuracy": float(accuracy_score(y, prediction)),
            "balanced_accuracy": float(balanced_accuracy_score(y, prediction)),
            "labels": list(model.classes_),
            "confusion_matrix": confusion_matrix(y, prediction, labels=model.classes_).tolist(),
            "classification_report": classification_report(
                y, prediction, labels=model.classes_, output_dict=True, zero_division=0,
            ),
            "rows": len(y),
        }
    valid = evaluate(valid_x, valid_y)
    test_metrics = evaluate(test[features], test[TARGET])
    metadata = {
        "name": "HRV condition classifier (research prototype)",
        "version": "0.1.0", "trained_utc": datetime.now(timezone.utc).isoformat(),
        "feature_set": "full_research" if full_features else "live5_research",
        "features": features, "target": TARGET, "classes": list(model.classes_),
        "algorithm": "HistGradientBoostingClassifier", "sklearn_version": sklearn.__version__,
        "train_rows_total": len(train), "train_rows_fitted": len(training_x),
        "train_sha256": file_hash(train_path), "test_sha256": file_hash(test_path),
        "class_counts": {str(k): int(v) for k, v in train[TARGET].value_counts().items()},
        "validation": valid, "holdout_test": test_metrics,
        "feature_importances": {},  # Use permutation importance separately on test-free validation subset
        "training_feature_quantiles": {
            name: {"p01": float(training_x[name].quantile(0.01)),
                   "p99": float(training_x[name].quantile(0.99))}
            for name in features
        },
        "research_limitations": [
            "Target denotes source experiment conditions; not a validated medical stress diagnosis.",
            "Subject identifiers unavailable; person-independent generalization cannot be assessed.",
            "Random splits may overestimate real-world accuracy due to correlated windows.",
            "Class probabilities have not been calibrated and are not clinical confidence scores.",
            "Webcam-derived HRV features are not validated as equivalent to dataset ECG-based HRV.",
        ],
    }
    joblib.dump({"model": model, "features": features, "version": metadata["version"]},
                out_dir / "stress_model.joblib", compress=3)
    (out_dir / "model_metrics.json").write_text(json.dumps(metadata, indent=2))
    print(f"Validation balanced accuracy: {valid['balanced_accuracy']:.4f}")
    print(f"Holdout balanced accuracy: {test_metrics['balanced_accuracy']:.4f}")
    print(f"Saved artifacts to {out_dir}")
    return metadata


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", default="dataset/train.csv", type=Path)
    parser.add_argument("--test", default="dataset/test.csv", type=Path)
    parser.add_argument("--out", default="artifacts", type=Path)
    parser.add_argument("--full-features", action="store_true", help="research only; not deployable from live camera")
    parser.add_argument("--trees", type=int, default=80)
    parser.add_argument("--depth", type=int, default=10)
    args = parser.parse_args()
    train_pipeline(args.train, args.test, args.out, args.full_features, args.trees, args.depth)
