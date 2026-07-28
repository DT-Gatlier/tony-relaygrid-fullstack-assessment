from app.database import SessionLocal
from app.models import Organization, User, UserRole
from app.security import hash_password  # adjust import if your hashing fn lives elsewhere


def seed():
    db = SessionLocal()
    try:
        existing = db.query(Organization).filter_by(slug="acme-logistics").first()
        if existing:
            print("Seed organization already exists, skipping.")
            return

        org = Organization(name="Acme Logistics", slug="acme-logistics")
        db.add(org)
        db.flush()  # gives org.id without committing yet

        admin = User(
            organization_id=org.id,
            email="admin@acme.example",
            hashed_password=hash_password("change-me-please"),
            role=UserRole.PLATFORM_ADMIN,
        )
        db.add(admin)
        db.commit()

        print(f"Seeded organization '{org.slug}' ({org.id})")
        print(f"Seeded platform admin '{admin.email}'")
    finally:
        db.close()


if __name__ == "__main__":
    seed()