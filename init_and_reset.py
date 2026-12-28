#!/usr/bin/env python3
"""Инициализировать БД и сбросить пароль admin."""

import sys
import os

# Добавляем путь к backend (на уровень выше scripts)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal
from models import User
from auth import hash_password


def init_db():
    """Инициализация БД при старте приложения"""
    # Создаём таблицы
    print("Создаём таблицы...")
    Base.metadata.create_all(bind=engine)
    
    # Заполняем данными (через SessionLocal напрямую)
    session = SessionLocal()
    try:
        # Очищаем существующих пользователей
        existing_users = session.query(User).all()
        for user in existing_users:
            session.delete(user)
        session.commit()
        print(f"Очищено {len(existing_users)} старых пользователей")
        
        # Создаём admin пользователя
        password_hash = hash_password("admin123")
        admin_user = User(
            username="admin",
            password_hash=password_hash,
            role="admin",
            name="Администратор"
        )
        session.add(admin_user)
        
        # Создаём тестовых пользователей
        alexey_password = hash_password("alexey123")
        alexey = User(
            username="alexey",
            password_hash=alexeypassword,
            role="supervisor",
            name="Алексей Иванов"
        )
        session.add(alexey)
        
        sergey_password = hash_password("sergey123")
        sergey = User(
            username="sergey",
            password_hash=sergeypassword,
            role="manager",
            name="Сергей Петров"
        )
        session.add(sergey)
        
        session.commit()
        print("✅ Пользователи успешно созданы!")
        return True
        
    except Exception as e:
        session.rollback()
        print(f"❌ Ошибка при создании пользователей: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        session.close()


if __name__ == "__main__":
    success = init_db()
    sys.exit(0 if success else 1)
