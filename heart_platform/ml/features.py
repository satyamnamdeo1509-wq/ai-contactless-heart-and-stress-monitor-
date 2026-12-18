"""Dataset-compatible features. RR statistics in milliseconds, pNN50 in percent."""
FEATURES_LIVE5 = ("MEAN_RR", "SDRR", "RMSSD", "HR", "pNN50")
TARGET = "condition"
EXCLUDED = ("condition", "datasetId")
CLASS_NAMES = ("interruption", "no stress", "time pressure")


def to_model_features(mean_rr_ms, sdrr_ms, rmssd_ms, hr_bpm, pnn50_pct):
    return [[mean_rr_ms, sdrr_ms, rmssd_ms, hr_bpm, pnn50_pct]]
