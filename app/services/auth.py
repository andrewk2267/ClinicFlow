from typing import Optional

from itsdangerous import BadSignature, URLSafeSerializer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import verify_password
from app.models.entities import User


settings = get_settings()
serializer = URLSafeSerializer(settings.secret_key, salt="clinicflow-session")


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def create_session_token(user: User) -> str:
    return serializer.dumps({"user_id": user.id})


def get_user_id_from_token(token: str) -> Optional[int]:
    try:
        payload = serializer.loads(token)
    except BadSignature:
        return None
    return payload.get("user_id")
