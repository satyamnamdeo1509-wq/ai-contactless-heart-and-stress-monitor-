# PulseLab — AI Contactless Heart & Stress Monitor

**Research prototype with product-oriented architecture. Not a medical device.**

A runnable FastAPI + SQLAlchemy research platform with a real trained five-feature HRV classifier, protected measurement history, doctor assignments, organization-level aggregates, research experiment registration, descriptive personal digital twin, responsive web dashboard, optional experimental local webcam pulse acquisition, and Flutter client source.

## Included vs not included

| Area | Status |
|---|---|
| Data audit & genuine dataset-trained condition classifier | **Implemented; uncalibrated research only** |
| Auth (Argon2, JWT), tenant-scoped data, doctor assignment | **Prototype implemented; needs security audit/rate limiting** |
| Web dashboard, measurement history, analytics | **Implemented** |
| Digital twin | **Simple descriptive baseline, NOT physiological simulation** |
| Research portal / enterprise | **Working basic aggregate & protocol APIs; not full platforms** |
| Experimental local webcam HR | **Working research pipeline, NOT validated** |
| Webcam-derived HRV, respiratory rate or stress | **Not implemented** |
| Mobile | **Flutter sign-in/history source, not a complete app** |
| Push notifications | **Not implemented; API alerts are informational only** |
| Continuous learning / MLOps | **Not implemented; metadata/versioned training artifacts only** |
| Production readiness (HIPAA/DPDP/medical-device compliance) | **Not claimed** |

## Quick start — macOS Apple Silicon / Python 3.11

```bash
git clone https://github.com/satyamnamdeo1509-wq/ai-contactless-heart-and-stress-monitor-.git
cd ai-contactless-heart-and-stress-monitor-
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev]'
cp .env.example .env
python -m scripts.bootstrap --org demo --name 'Demo Research Lab'
uvicorn heart_platform.main:app --reload
```

Visit http://127.0.0.1:8000 (web dashboard), http://127.0.0.1:8000/docs (interactive API docs).
Create a patient account in the dashboard with organization `demo`, sign in, and log observations.

**This repository includes a pre-trained classifier** (requires scikit-learn 1.8.0; pinned for joblib compatibility) so no retraining is required to start. For replication, place your original `train.csv` and `test.csv` in the `dataset/` directory (not bundled due to size/privacy) and run:

```bash
python -m heart_platform.ml.train --train dataset/train.csv --test dataset/test.csv
```

Review `artifacts/model_metrics.json` for validation metrics, data hashes, exact feature order, and research limitations.

## October Lite and Full archives

Both October 19, 2026 archives contain the same application source, documentation, tests, and trained model. The Full archive additionally contains two raw HRV training and test CSVs. Those datasets are not redistributed here. If you already have an authorized copy, use the replication steps above. The dataset provenance and subject-level split were not independently verified.

## Optional local webcam pulse (experimental)

```bash
python -m scripts.run_camera
# Optional account ingestion (will prompt securely for your password):
python -m scripts.run_camera --email your-email@example.com
```

Use steady face position, consistent light and a Mac camera. Allow camera access in macOS settings. Collect >=20 seconds before a spectral estimate. Only a coarse forehead ROI and approximate HR are supported. **No physiological readings are guaranteed.**

## API endpoints

- `/api/v1/health`, `/api/v1/ml/info`: health, published research model metrics
- `/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/me`: patient auth
- `/api/v1/measurements`: patient-only create/list measurements
- `/api/v1/me/export.csv`: authenticated patient CSV export (10,000-row cap)
- `/api/v1/patients/{id}/measurements`: owner or assigned doctor only
- `/api/v1/me/digital-twin`, `/api/v1/me/alerts`: descriptive personal analytics
- `/api/v1/doctor/patients`: doctor assignments
- `/api/v1/enterprise/overview`, `/api/v1/enterprise/assign-doctor`: organization-admin aggregates/assignment
- `/api/v1/research/summary`, `/api/v1/research/experiments`: researcher/org-admin portal

To create privileged roles for local testing, use CLI **not** public sign-up:

```bash
python -m scripts.bootstrap --org demo --role doctor --email doctor@example.com
python -m scripts.bootstrap --org demo --role org_admin --email admin@example.com
python -m scripts.bootstrap --org demo --role researcher --email researcher@example.com
```

## Database migrations

For new production-style databases, use `alembic upgrade head` and set `AUTO_CREATE_TABLES=false`. The initial baseline builds the v0.1 metadata-defined schema; future upgrades require explicit migrations. Only use `create_all` for local demos.

## Tests

```bash
python -m pytest -q
python -m compileall -q heart_platform scripts
```

## Important clinical/engineering limitations

Do **not** infer clinical quality from the high held-out CSV score. Subject-level IDs and data provenance are unavailable; correlated participant windows may inflate the result. Five HRV features trained on an ECG-like dataset cannot be assumed identical to features extracted by a webcam. This system **abstains** unless all five validated unit-compatible inputs and a quality flag are present, and a webcam-only record never triggers a stress prediction.

The supplied local JWT development secret is not secure outside localhost. For deployment generate a strong `JWT_SECRET`, set environment appropriately, use TLS, audited permissions, an API gateway rate limiter, database migrations, backups, retention/deletion policies, secret management, independent threat modeling, security scanning, and monitoring. See `docs/RESEARCH_NOTES.md`.

## Architecture

```text
local webcam (optional) ──> rPPG pulse estimator ──> FastAPI ingestion
                                                      │
web dashboard / Flutter source ──> JWT FastAPI ──> SQLAlchemy ──> SQLite or PostgreSQL
                                     │
                                     ├─ HRV research ML (joblib, schema/metrics)
                                     ├─ tenant-scoped measurements + alerts
                                     ├─ doctor-patient assignments
                                     ├─ research aggregates / study registry
                                     └─ enterprise aggregates + descriptive twin
```

This is a substantial, honest **runnable v0.1 research platform**, not a completed validated 19-module healthcare product. Continue the advanced modules behind measurement-validation, privacy and security milestones.
