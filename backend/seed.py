from sqlalchemy.orm import Session

from models import User


def run_seed(db: Session) -> None:
    """Insert demo users if they don't already exist (idempotent)."""
    demo_users = [
        {
            "name": "Demo Employer",
            "email": "employer@demo.com",
            "password": "employer123",
            "role": "employer",
        },
        {
            "name": "Demo HR",
            "email": "hr@demo.com",
            "password": "hr123",
            "role": "hr",
        },
    ]

    for user_data in demo_users:
        exists = db.query(User).filter(User.email == user_data["email"]).first()
        if not exists:
            db.add(User(**user_data))

    db.commit()
