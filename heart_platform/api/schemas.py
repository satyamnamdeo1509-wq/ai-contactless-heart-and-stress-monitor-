from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class RegisterIn(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=128)
    organization_slug: str = Field(min_length=2, max_length=80, default="demo")

    @field_validator("email")
    @classmethod
    def normalize_email(cls, val: str) -> str:
        email = val.strip().lower()
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError("Invalid email address")
        return email


class LoginIn(BaseModel):
    email: str
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    org_id: int
    model_config = {"from_attributes": True}


class MeasurementIn(BaseModel):
    source: Literal["user_entered", "camera_experimental"] = "user_entered"
    hr_bpm: float | None = Field(None, ge=35, le=220, allow_inf_nan=False)
    mean_rr_ms: float | None = Field(None, ge=250, le=2000, allow_inf_nan=False)
    sdrr_ms: float | None = Field(None, ge=0, le=1000, allow_inf_nan=False)
    rmssd_ms: float | None = Field(None, ge=0, le=500, allow_inf_nan=False)
    pnn50_pct: float | None = Field(None, ge=0, le=100, allow_inf_nan=False)
    quality: float | None = Field(None, ge=0, le=1, allow_inf_nan=False)


class MeasurementOut(BaseModel):
    id: int
    patient_id: int
    created_at: datetime
    source: str
    hr_bpm: float | None
    mean_rr_ms: float | None
    sdrr_ms: float | None
    rmssd_ms: float | None
    pnn50_pct: float | None
    quality: float | None
    stress_label: str | None
    stress_probability: float | None
    prediction_status: str
    model_config = {"from_attributes": True}


class AssignIn(BaseModel):
    doctor_id: int
    patient_id: int


class ExperimentIn(BaseModel):
    title: str = Field(min_length=4, max_length=120)
    protocol: str = Field(min_length=10, max_length=2000)
