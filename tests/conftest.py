import os
import tempfile
from pathlib import Path

# Configure isolated DB before importing application or session factory.
_tmp = tempfile.TemporaryDirectory()
os.environ["ENVIRONMENT"] = "local"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp.name) / 'test.db'}"
os.environ["JWT_SECRET"] = "test-only-signing-key-not-a-production-secret"
os.environ["AUTO_CREATE_TABLES"] = "true"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from heart_platform.core.security import hash_password
from heart_platform.db.models import Base, Organization, User
from heart_platform.db.session import SessionLocal, engine
from heart_platform.main import app


@pytest.fixture(scope="session")
def client():
    Base.metadata.create_all(engine)
    with TestClient(app) as c:
        yield c


@pytest.fixture
def accounts(client):
    # Every test uses a fresh tenant; org + email identifiers are unique.
    import uuid
    slug = "o" + uuid.uuid4().hex[:12]
    with SessionLocal() as db:
        org = Organization(slug=slug, name="Test Tenant")
        outsider = Organization(slug=slug + "x", name="Other Tenant")
        db.add_all([org, outsider]); db.flush()
        entries = {}
        for key, role, org_id in [
            ("patient", "patient", org.id), ("patient2", "patient", org.id),
            ("doctor", "doctor", org.id), ("admin", "org_admin", org.id),
            ("researcher", "researcher", org.id), ("outsider", "doctor", outsider.id),
        ]:
            u = User(org_id=org_id, role=role, full_name=key,
                     email=f"{uuid.uuid4().hex[:10]}@example.net",
                     password_hash=hash_password("TestingPassword12345!"))
            db.add(u); db.flush()
            entries[key] = {"id": u.id, "email": u.email, "org_id": org_id}
        db.commit()
    return entries


def auth(client, account):
    response = client.post("/api/v1/auth/login", json={"email": account["email"],
                                                 "password": "TestingPassword12345!"})
    assert response.status_code == 200, response.text
    return {"Authorization": "Bearer " + response.json()["access_token"]}
