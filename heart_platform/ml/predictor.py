"""Safe inference: refuse incomplete data or absent model; never invent predictions."""
import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd

from heart_platform.core.settings import get_settings
from heart_platform.ml.features import FEATURES_LIVE5, to_model_features


@lru_cache(maxsize=1)
def load_model():
    path = Path(get_settings().model_path)
    if not path.exists():
        return None
    # SECURITY: joblib/pickle must only be loaded from trusted project-owned files.
    obj = joblib.load(path)
    if obj.get("features") != list(FEATURES_LIVE5):
        raise ValueError("Loaded model has incompatible feature schema")
    return obj["model"]


def predict_condition(*, mean_rr_ms, sdrr_ms, rmssd_ms, hr_bpm, pnn50_pct, quality):
    if quality is None or quality < 0.70:
        return None, None, "abstained_low_quality"
    if any(v is None for v in (mean_rr_ms, sdrr_ms, rmssd_ms, hr_bpm, pnn50_pct)):
        return None, None, "abstained_missing_features"
    # Feature values are already validated in Pydantic API boundary.
    model = load_model()
    if model is None:
        return None, None, "abstained_model_unavailable"
    x = to_model_features(mean_rr_ms, sdrr_ms, rmssd_ms, hr_bpm, pnn50_pct)
    # Preserve trained feature names/order and check training distribution.
    stats_path = Path(get_settings().model_metadata_path)
    if stats_path.exists():
        stats = json.loads(stats_path.read_text()).get("training_feature_quantiles", {})
        for col, value in zip(FEATURES_LIVE5, x[0]):
            limits = stats.get(col)
            if limits and not (limits["p01"] <= value <= limits["p99"]):
                return None, None, "abstained_out_of_distribution"
    features_frame = pd.DataFrame(x, columns=list(FEATURES_LIVE5))
    probabilities = model.predict_proba(features_frame)[0]
    index = int(probabilities.argmax())
    return str(model.classes_[index]), float(probabilities[index]), "research_only_prediction"


def model_info() -> dict:
    path = Path(get_settings().model_metadata_path)
    if not path.exists():
        return {"available": False, "notice": "No model trained"}
    meta = json.loads(path.read_text())
    return {
        "available": True, "version": meta["version"], "features": meta["features"],
        "classes": meta["classes"], "test_metrics": {
            "accuracy": meta["holdout_test"]["accuracy"],
            "balanced_accuracy": meta["holdout_test"]["balanced_accuracy"],
        },
        "limitations": meta["research_limitations"],
    }
