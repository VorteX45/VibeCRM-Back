import hashlib
import json
from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from database import get_db
from models import User

SECRET_KEY = "your-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440  # 24 часа

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")


def hash_password(password: str) -> str:
    """Хеширование пароля с солью в формате salt$hash"""
    salt = "sales-crm-salt-2026"
    password_bytes = password.encode("utf-8")
    salted = (salt + password).encode("utf-8")
    hash_result = hashlib.pbkdf2_hmac(
        "sha256", salted, b"saltkey", 100000
    )
    return f"{salt}${hash_result.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Проверка пароля по хешу"""
    try:
        salt, hash_part = stored_hash.split("$", 1)
        if salt != "sales-crm-salt-2026":
            return False
        computed_hash = hashlib.pbkdf2_hmac(
            "sha256", (salt + password).encode("utf-8"), b"saltkey", 100000
        ).hex()
        return hash_part == computed_hash
    except Exception:
        return False


def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Создание JWT токена (простая реализация без PyJWT)"""
    import base64
    
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    # Конвертируем datetime в строковый формат ISO 8601 для JSON сериализации
    to_encode["exp"] = expire.isoformat()
    
    # Создаем простой токен в формате base64(JSON) + signature
    header = {"alg": "HS256", "typ": "JWT"}
    serialized_header = base64.urlsafe_b64encode(
        json.dumps(header, separators=(",", ":")).encode()
    ).decode().rstrip("=")
    payload_str = json.dumps(to_encode, separators=(",", ":"))
    serialized_payload = base64.urlsafe_b64encode(
        payload_str.encode()
    ).decode().rstrip("=")
    
    # Простая подпись
    message = f"{serialized_header}.{serialized_payload}"
    signature = hashlib.sha256(
        (message + "." + SECRET_KEY).encode()
    ).digest()
    serialized_signature = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    
    return f"{message}.{serialized_signature}"


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Декодирование JWT токена (простая реализация без PyJWT)"""
    import base64
    
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        
        # Декодируем payload
        serialized_payload = parts[1]
        padding = '=' * (4 - len(serialized_payload) % 4)
        decoded_bytes = base64.urlsafe_b64decode(
            serialized_payload + padding
        )
        return json.loads(decoded_bytes.decode())
    except Exception:
        return None


def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> User:
    """Получение текущего пользователя из токена"""
    from models import User
    
    payload = decode_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный или истекший токен",
            headers={"WWW-Authenticate": "Bearer"},
        )
    username = str(payload.get("sub") or "")
    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь не найден",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован",
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Проверяем, истёк ли токен
    exp = payload.get("exp")
    if exp:
        try:
            from datetime import datetime
            expire_time = datetime.fromisoformat(exp)
            if datetime.utcnow() > expire_time:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Токен истёк",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        except (ValueError, TypeError):
            pass
    return user


def require_admin(current_user: Any = Depends(get_current_user)) -> None:
    """Проверка прав администратора"""
    # Get the actual Python value from SQLAlchemy model instance
    role_value = getattr(current_user, 'role', None)
    
    # Convert to string if needed (handles both Column and str types)
    try:
        role_str = str(role_value) if role_value is not None else ""
    except Exception:
        role_str = ""
    
    if role_str != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Доступ запрещён. Требуется роль admin.",
        )
