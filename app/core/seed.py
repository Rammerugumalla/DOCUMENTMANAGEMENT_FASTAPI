from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.user import User
from app.utils.security import hash_password


def seed_admin():
    db: Session = SessionLocal()

    admin_email = "admin@gmail.com"

    # Check if admin already exists
    existing_admin = db.query(User).filter(User.email == admin_email).first()

    if not existing_admin:
        admin_user = User(
            email=admin_email,
            hashed_password=hash_password("admin123"),
            role="admin"
        )

        db.add(admin_user)
        db.commit()
        print("✅ Admin user created successfully!")
    else:
        print("ℹ️ Admin already exists.")

    db.close()
