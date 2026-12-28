"""Аутентификационные сервисы для работы с токенами."""
import base64
import json
from datetime import datetime, timedelta
from typing import Any, Dict


def verify_token(token: str) -> Dict[str, Any]:
    """Валидация JWT-токена.

    В продакшене здесь должна быть реализована проверка реального JWT-токена.
    Для тестирования возвращаем данные из токена напрямую (без проверки подписи).
    
    Args:
        token: JWT токен
        
    Returns:
        Словарь с данными пользователя из токена
    """
    # В реальном приложении здесь должна быть проверка подписи JWT-токена
    # Для тестирования просто возвращаем данные из токена
    
    try:
        
        def decode_base64url(data: str) -> bytes:
            """Декодирует base64url строку в байты."""
            padding = 4 - len(data) % 4
            if padding != 4:
                data += '=' * padding
            return base64.urlsafe_b64decode(data.encode())
        
        # JWT состоит из двух частей, разделенных точкой (header.payload.signature)
        parts = token.split('.')
        if len(parts) < 2:
            raise ValueError("Некорректный формат токена")
        
        payload = decode_base64url(parts[1]).decode('utf-8')
        data = json.loads(payload)
        
        return {
            "username": data.get("sub", ""),
            "role": data.get("role", "user"),
            "id": int(data.get("jti", 0)) if isinstance(data.get("jti"), (int, str)) else 0
        }
    except Exception as e:
        raise ValueError(f"Не удалось декодировать токен: {str(e)}")


def create_access_token(
    username: str, 
    role: str = "user",
    expires_delta: int | None = None
) -> str:
    """Создание JWT-токена доступа.

    Args:
        username: Имя пользователя
        role: Роль пользователя (user/admin)
        expires_delta: Время жизни токена в секундах (по умолчанию 3600/1 час)
        
    Returns:
        JWT токен
    """
    
    def encode_base64url(data: bytes) -> str:
        """Кодирует байты в base64url строку."""
        return base64.urlsafe_b64encode(data).rstrip(b'=').decode('utf-8')
    
    now = datetime.utcnow()
    if expires_delta is None:
        expires_delta = 3600  # 1 час по умолчанию
    
    expire = now + timedelta(seconds=expires_delta)
    
    payload = {
        "sub": username,
        "role": role,
        "jti": int(now.timestamp()),
        "exp": int(expire.timestamp())
    }
    
    header = encode_base64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip('=')
    payload_encoded = encode_base64url(json.dumps(payload).encode('utf-8'))
    
    # Для тестирования не добавляем подпись (в продакшене нужно использовать секретный ключ)
    return f"{header}.{payload_encoded}."


def create_refresh_token(
    username: str, 
    expires_delta: int = 604800  # 7 дней по умолчанию
) -> str:
    """Создание JWT-токена обновления.

    Args:
        username: Имя пользователя
        expires_delta: Время жизни токена в секундах
        
    Returns:
        JWT токен
    """
    return create_access_token(username, role="user", expires_delta=expires_delta)


def verify_refresh_token(token: str) -> Dict[str, Any]:
    """Валидация refresh-токена.

    Args:
        token: Refresh токен
        
    Returns:
        Словарь с данными пользователя из токена
    """
    return verify_token(token)
