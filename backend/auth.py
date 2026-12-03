"""
Authentication dependencies — consolidated from main.py and routers.
"""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import User


def get_current_user(
    x_user_id: int = Header(..., alias="X-User-Id"),
    db: Session = Depends(get_db),
) -> User:
    """
    Dependency that resolves the authenticated user from the X-User-Id header.
    Raises HTTP 401 if the user is not found.
    """
    user = db.query(User).filter(User.id == x_user_id).first()
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return user
