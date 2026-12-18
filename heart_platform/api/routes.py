"""Tenant-safe API routes. Research and enterprise endpoints expose aggregate data only."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import Response
import csv
import io
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from heart_platform.api.schemas import (
    AssignIn, ExperimentIn, LoginIn, MeasurementIn, MeasurementOut,
    RegisterIn, TokenOut, UserOut,
)
from heart_platform.core.security import (
    can_access_patient, create_token, current_user, hash_password, require_roles,
    verify_password,
)
from heart_platform.db.models import (
    Alert, DoctorAssignment, Measurement, Organization, ResearchExperiment, User,
)
from heart_platform.db.session import get_db
from heart_platform.ml.predictor import model_info, predict_condition
from heart_platform.services.health import digital_twin, update_alert

router = APIRouter(prefix="/api/v1")


@router.get("/health")
def health():
    return {"status": "ok", "product": "Contactless Health Research Platform", "medical_device": False}


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(data: RegisterIn, db: Session = Depends(get_db)):
    org = db.scalar(select(Organization).where(Organization.slug == data.organization_slug))
    if not org:
        raise HTTPException(400, "Organization does not exist (bootstrap 'demo' first)")
    if db.scalar(select(User.id).where(User.email == data.email)):
        raise HTTPException(409, "Email already registered")
    user = User(email=data.email, full_name=data.full_name,
                password_hash=hash_password(data.password), role="patient", org_id=org.id)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Account already exists") from None
    db.refresh(user)
    return user


@router.post("/auth/login", response_model=TokenOut)
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email.strip().lower()))
    if not user or not user.is_active or not verify_password(data.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid credentials")
    return TokenOut(access_token=create_token(user))


@router.get("/auth/me", response_model=UserOut)
def me(actor: User = Depends(current_user)):
    return actor


@router.get("/ml/info")
def ml_information():
    return model_info()


@router.post("/measurements", response_model=MeasurementOut, status_code=201)
def record_measurement(data: MeasurementIn, db: Session = Depends(get_db),
                       actor: User = Depends(require_roles("patient"))):
    # Camera is not yet a validated, trusted data source; never infer HRV from camera HR.
    if data.source == "camera_experimental" and any(
        x is not None for x in (data.mean_rr_ms, data.sdrr_ms, data.rmssd_ms, data.pnn50_pct)
    ):
        raise HTTPException(422, "Current camera client supports HR only; HRV not validated")
    label, prob, result = predict_condition(
        mean_rr_ms=data.mean_rr_ms, sdrr_ms=data.sdrr_ms,
        rmssd_ms=data.rmssd_ms, hr_bpm=data.hr_bpm,
        pnn50_pct=data.pnn50_pct, quality=data.quality,
    )
    record = Measurement(org_id=actor.org_id, patient_id=actor.id,
                         **data.model_dump(), stress_label=label,
                         stress_probability=prob, prediction_status=result)
    db.add(record)
    db.flush()
    update_alert(db, record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/measurements", response_model=list[MeasurementOut])
def my_measurements(limit: int = Query(40, ge=1, le=200),
                    db: Session = Depends(get_db), actor: User = Depends(require_roles("patient"))):
    return db.scalars(select(Measurement).where(
        Measurement.patient_id == actor.id, Measurement.org_id == actor.org_id,
    ).order_by(Measurement.created_at.desc(), Measurement.id.desc()).limit(limit)).all()


@router.get("/me/export.csv")
def export_my_csv(db: Session = Depends(get_db),
                  actor: User = Depends(require_roles("patient"))):
    """Patient-owned measurement export; auth is required; 10,000-row safety cap."""
    records = db.scalars(select(Measurement).where(
        Measurement.patient_id == actor.id, Measurement.org_id == actor.org_id,
    ).order_by(Measurement.id.desc()).limit(10000)).all()
    columns = ["id", "created_at", "source", "hr_bpm", "quality", "mean_rr_ms",
               "sdrr_ms", "rmssd_ms", "pnn50_pct", "stress_label", "prediction_status"]
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(columns)
    for record in records:
        writer.writerow([getattr(record, key) for key in columns])
    return Response(content=output.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="my_measurements.csv"',
                             "Cache-Control": "no-store"})


@router.get("/patients/{patient_id}/measurements", response_model=list[MeasurementOut])
def patient_measurements(patient_id: int, limit: int = Query(40, ge=1, le=200),
                         db: Session = Depends(get_db), actor: User = Depends(current_user)):
    if not can_access_patient(db, actor, patient_id):
        raise HTTPException(404, "Patient not found or not authorized")
    return db.scalars(select(Measurement).where(
        Measurement.patient_id == patient_id, Measurement.org_id == actor.org_id,
    ).order_by(Measurement.created_at.desc(), Measurement.id.desc()).limit(limit)).all()


@router.get("/me/digital-twin")
def personal_twin(db: Session = Depends(get_db), actor: User = Depends(require_roles("patient"))):
    return digital_twin(db, actor.id, actor.org_id)


@router.get("/me/alerts")
def own_alerts(db: Session = Depends(get_db), actor: User = Depends(require_roles("patient"))):
    rows = db.scalars(select(Alert).where(Alert.org_id == actor.org_id,
        Alert.patient_id == actor.id).order_by(Alert.id.desc()).limit(30)).all()
    return [{"id": a.id, "category": a.category, "message": a.message,
             "created_at": a.created_at.isoformat()} for a in rows]


@router.get("/doctor/patients")
def doctor_patients(db: Session = Depends(get_db), actor: User = Depends(require_roles("doctor"))):
    patients = db.execute(select(User.id, User.full_name).join(
        DoctorAssignment, DoctorAssignment.patient_id == User.id,
    ).where(DoctorAssignment.org_id == actor.org_id,
            DoctorAssignment.doctor_id == actor.id, User.org_id == actor.org_id)).all()
    return [{"id": id_, "full_name": name} for id_, name in patients]


@router.post("/enterprise/assign-doctor", status_code=201)
def assign(data: AssignIn, db: Session = Depends(get_db),
           actor: User = Depends(require_roles("org_admin", "platform_admin"))):
    doctor = db.get(User, data.doctor_id)
    patient = db.get(User, data.patient_id)
    if not doctor or not patient or doctor.org_id != actor.org_id or patient.org_id != actor.org_id:
        raise HTTPException(404, "User not in current organization")
    if doctor.role != "doctor" or patient.role != "patient":
        raise HTTPException(422, "Assignment requires doctor and patient roles")
    existing = db.scalar(select(DoctorAssignment.id).where(
        DoctorAssignment.doctor_id == doctor.id, DoctorAssignment.patient_id == patient.id))
    if existing:
        return {"status": "already_assigned"}
    db.add(DoctorAssignment(org_id=actor.org_id, doctor_id=doctor.id, patient_id=patient.id))
    db.commit()
    return {"status": "assigned"}


@router.get("/enterprise/overview")
def enterprise_overview(db: Session = Depends(get_db),
                        actor: User = Depends(require_roles("org_admin", "platform_admin"))):
    org = actor.org_id
    users = db.execute(select(User.role, func.count(User.id)).where(
        User.org_id == org).group_by(User.role)).all()
    count, avg_hr, avg_quality = db.execute(select(
        func.count(Measurement.id), func.avg(Measurement.hr_bpm), func.avg(Measurement.quality),
    ).where(Measurement.org_id == org)).one()
    return {"organization_id": org, "role_counts": dict(users),
            "total_measurements": count, "mean_logged_hr_bpm": round(avg_hr, 2) if avg_hr else None,
            "mean_reported_quality": round(avg_quality, 3) if avg_quality else None,
            "notice": "Descriptive, self-reported measurements; not clinical population statistics"}


@router.get("/research/summary")
def research_summary(db: Session = Depends(get_db),
                     actor: User = Depends(require_roles("researcher", "org_admin", "platform_admin"))):
    counts = db.execute(select(Measurement.stress_label, func.count(Measurement.id)).where(
        Measurement.org_id == actor.org_id,
    ).group_by(Measurement.stress_label)).all()
    n = sum(count for _, count in counts)
    if n < 10:
        return {"status": "suppressed_small_sample", "minimum_records": 10}
    return {"status": "aggregate_only", "measurements": n,
            "condition_counts": {str(label or "no_inference"): count for label, count in counts},
            "notice": "No person-level records returned; aggregate counts are non-clinical"}


@router.post("/research/experiments", status_code=201)
def research_experiment(data: ExperimentIn, db: Session = Depends(get_db),
                        actor: User = Depends(require_roles("researcher", "org_admin", "platform_admin"))):
    exp = ResearchExperiment(org_id=actor.org_id, creator_id=actor.id,
                             title=data.title, protocol=data.protocol)
    db.add(exp)
    db.commit()
    return {"id": exp.id, "status": "protocol_registered"}


@router.get("/research/experiments")
def research_experiments(db: Session = Depends(get_db),
                         actor: User = Depends(require_roles("researcher", "org_admin", "platform_admin"))):
    experiments = db.scalars(select(ResearchExperiment).where(
        ResearchExperiment.org_id == actor.org_id).order_by(ResearchExperiment.id.desc()).limit(100)).all()
    return [{"id": e.id, "title": e.title, "protocol": e.protocol,
             "created_at": e.created_at.isoformat()} for e in experiments]
