"""Create initial organization and optionally a privileged account via interactive CLI.

Example: python -m scripts.bootstrap --org demo --name 'Demo Lab'
Example: python -m scripts.bootstrap --role org_admin --email admin@example.com
Never expose privileged account creation as a public API.
"""
import argparse
import getpass

from sqlalchemy import select

from heart_platform.core.security import hash_password
from heart_platform.db.models import Base, Organization, User
from heart_platform.db.session import SessionLocal, engine


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--org", default="demo")
    p.add_argument("--name", default="Research Demo Organization")
    p.add_argument("--role", choices=["doctor", "researcher", "org_admin", "platform_admin"])
    p.add_argument("--email")
    args = p.parse_args()
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        org = db.scalar(select(Organization).where(Organization.slug == args.org))
        if org is None:
            org = Organization(slug=args.org, name=args.name)
            db.add(org)
            db.flush()
        if args.role:
            email = args.email or input("Email: ").strip().lower()
            if db.scalar(select(User.id).where(User.email == email)):
                raise ValueError("Account already exists; role upgrades are not automatic")
            display_name = input("Display name: ").strip()
            password = getpass.getpass("Password (min 12 chars): ")
            if len(password) < 12:
                raise ValueError("Password must contain at least 12 characters")
            db.add(User(org_id=org.id, email=email, full_name=display_name,
                        role=args.role, password_hash=hash_password(password)))
        db.commit()
        print("Organization ready:", args.org, "Account:", args.email or "none")


if __name__ == "__main__":
    main()
