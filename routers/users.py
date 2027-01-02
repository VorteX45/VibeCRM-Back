from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user as auth_get_current_user, hash_password
from models import User
from schemas import UserCreate, UserUpdate, UserResponse, ResetPasswordRequest


# Единый роутер для всех пользователей
# Важное замечание: этот роутер подключается с префиксом /api/v1/users
users_router = APIRouter(tags=["Users"])


@users_router.get("/", response_model=list[UserResponse])
def list_users(
    search: str | None = None,
    current_user: User = Depends(auth_get_current_user),
    db: Session = Depends(get_db),
):
    """Список пользователей с учетом ролей и поиска по имени/логину"""

    if current_user.role == "admin":  # type: ignore[misc]
        users = db.query(User).all()
    elif current_user.role == "supervisor":  # type: ignore[misc]
        # Супервайзер видит всех, кроме админа
        users = db.query(User).filter(User.username != "admin").all()
    else:
        # Менеджер видит только себя
        users = [current_user]

    if search:
        # SQLite некорректно сравнивает кириллицу без учёта регистра,
        # поэтому фильтруем на стороне Python
        s = search.lower()
        users = [
            u for u in users
            if s in (u.name or "").lower() or s in (u.username or "").lower()
        ]

    return users


@users_router.post("/", response_model=UserResponse)
def create_user(create_data: UserCreate, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Создать пользователя (только админ)"""

    if current_user.role != "admin":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Создание пользователей доступно только администраторам",
        )

    # Проверка уникальности логина
    existing = db.query(User).filter_by(username=create_data.username).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Имя пользователя уже занято",
        )

    new_user = User(
        username=create_data.username,
        name=create_data.name,
        role=create_data.role,
        password_hash=hash_password(create_data.password),
        is_active=create_data.is_active,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@users_router.get("/admins-count")
def get_admins_count(current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Получить количество админов (только для админа)"""

    if current_user.role != "admin":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа",
        )

    count = db.query(User).filter_by(role="admin").count()
    return {"admins_count": count}


@users_router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Получить информацию о пользователе"""

    if current_user.role == "admin":  # type: ignore[misc]
        user = db.query(User).filter_by(id=user_id).first()
        return user
    elif current_user.role == "supervisor":  # type: ignore[misc]
        # Супервайзер не может смотреть других менеджеров напрямую - возвращаем 403
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к информации о других пользователях",
        )
    else:
        # Менеджер видит только себя
        if user_id != current_user.id:  # type: ignore[misc]
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Нет доступа к информации о других пользователях",
            )
        return current_user


@users_router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, update_data: UserUpdate, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Обновить пользователя (только админ или свой профиль)"""

    # Супервайзеры не могут редактировать пользователей вообще
    if current_user.role == "supervisor":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Супервайзеры не имеют права редактировать пользователей",
        )

    # Проверка прав - только админ или свой профиль
    if user_id != current_user.id and current_user.role != "admin":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к этому пользователю",
        )

    target_user = db.query(User).filter_by(id=user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    # Обновление данных
    update_dict = update_data.model_dump(exclude_unset=True)

    # Администраторы могут менять роль, остальные - нет
    if current_user.role == "admin":  # type: ignore[misc]
        # Проверка: если меняем роль текущего пользователя и он последний админ
        if user_id == current_user.id and "role" in update_dict:
            remaining_admins = db.query(User).filter(
                User.role == "admin",
                User.id != current_user.id
            ).count()
            if remaining_admins == 0 and update_dict["role"] != "admin":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Нельзя изменить роль на " + update_dict["role"] + ". В системе должен быть хотя бы один пользователь с ролью admin.",
                )
    elif "role" in update_dict:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Изменение роли доступно только администраторам",
        )

    if "username" in update_dict and update_dict["username"] != target_user.username:
        existing = db.query(User).filter_by(username=update_dict["username"]).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Имя пользователя уже занято",
            )

    if "password" in update_dict and update_dict.get("password"):
        update_dict["password_hash"] = hash_password(update_dict.pop("password"))

    for key, value in update_dict.items():
        setattr(target_user, key, value)

    target_user.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(target_user)
    return target_user


@users_router.post("/{user_id}/reset-password", response_model=UserResponse)
def reset_password(user_id: int, reset_data: ResetPasswordRequest, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Сброс пароля пользователя (только админ)"""

    if current_user.role != "admin":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Сброс пароля доступен только администраторам",
        )

    target_user = db.query(User).filter_by(id=user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    target_user.password_hash = hash_password(reset_data.password)
    target_user.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(target_user)
    return target_user


@users_router.delete("/{user_id}", response_model=UserResponse)
def delete_user(user_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Удалить пользователя (только админ или свой профиль)"""

    # Проверка прав - только админ может удалять других пользователей
    if user_id != current_user.id and current_user.role != "admin":  # type: ignore[misc]
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к этому пользователю",
        )

    target_user = db.query(User).filter_by(id=user_id).first()
    if not target_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Пользователь не найден",
        )

    # Нельзя удалять последнего админа (только для админов)
    if current_user.role == "admin":  # type: ignore[misc]
        remaining_admins = db.query(User).filter(
            User.role == "admin",
            User.id != user_id
        ).count()
        if remaining_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Нельзя удалить последнего админа. В системе должен быть хотя бы один пользователь с ролью admin.",
            )

    # Админ может удалять любых пользователей (включая себя)
    db.delete(target_user)
    db.commit()
    return target_user


# Экспортируем роутер для использования в main.py
router = users_router
