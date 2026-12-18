"""Descriptive-only longitudinal analytics. No diagnosis or treatment recommendations."""
from statistics import median

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from heart_platform.db.models import Alert, Measurement


def digital_twin(db: Session, patient_id: int, org_id: int) -> dict:
    measures = db.scalars(select(Measurement).where(
        Measurement.patient_id == patient_id, Measurement.org_id == org_id,
        Measurement.hr_bpm.is_not(None), Measurement.quality >= 0.7,
    ).order_by(Measurement.created_at.desc(), Measurement.id.desc()).limit(30)).all()
    if len(measures) < 5:
        return {
            "status": "insufficient_reliable_history", "samples": len(measures),
            "required_samples": 5, "notice": "Non-clinical descriptive baseline only",
        }
    hrs = [float(m.hr_bpm) for m in measures]
    rmssds = [float(m.rmssd_ms) for m in measures if m.rmssd_ms is not None]
    return {
        "status": "descriptive_baseline", "samples": len(measures),
        "median_hr_bpm": round(median(hrs), 2),
        "observed_hr_range_bpm": [round(min(hrs), 2), round(max(hrs), 2)],
        "median_rmssd_ms": round(median(rmssds), 2) if len(rmssds) >= 5 else None,
        "notice": "Experimental digital twin: summary of self-recorded measurements; not diagnosis",
    }


def update_alert(db: Session, new_measurement: Measurement) -> None:
    """Non-clinical rule: three consecutive high readings; not an emergency triage system."""
    recent = db.scalars(select(Measurement).where(
        Measurement.patient_id == new_measurement.patient_id,
        Measurement.org_id == new_measurement.org_id,
    ).order_by(Measurement.created_at.desc(), Measurement.id.desc()).limit(3)).all()
    if len(recent) == 3 and all(
        m.quality is not None and m.quality >= 0.7 and m.hr_bpm and m.hr_bpm > 120
        for m in recent
    ):
        last_alert = db.scalar(select(Alert.id).where(
            Alert.patient_id == new_measurement.patient_id,
            Alert.category == "three_high_hr_readings",
        ).order_by(Alert.id.desc()).limit(1))
        if last_alert is None or new_measurement.id % 3 == 0:
            db.add(Alert(
                org_id=new_measurement.org_id, patient_id=new_measurement.patient_id,
                measurement_id=new_measurement.id, category="three_high_hr_readings",
                message="Three logged readings exceed 120 bpm. Verify against a reference device; seek medical advice if concerned.",
            ))
