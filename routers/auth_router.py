from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from typing import Any

from database import get_db
from models import User
from schemas import LoginRequest, TokenResponse, UserOut, UserResponse
from auth import verify_password, create_access_token, get_current_user

router = APIRouter(tags=["Auth"])


@router.post("/login", response_model=TokenResponse)
async def login(login_data: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == login_data.username).first()
    if not user or not verify_password(login_data.password, str(user.password_hash)):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверный логин или пароль",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Пользователь деактивирован",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(data={"sub": str(user.username)})
    return TokenResponse(
        access_token=access_token,
        role=str(user.role),
        username=str(user.username),
        name=user.name  # Включаем имя в ответе
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):  # type: ignore
    """Получить информацию о текущем пользователе (с именем)"""
    return current_user
