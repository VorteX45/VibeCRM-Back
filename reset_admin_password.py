#!/usr/bin/env python3
"""Скрипт для сброса пароля администратора."""

import sys
import os

# Добавляем путь к backend
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal
from models import User
from auth import hash_password


def reset_admin_password(new_password: str):
    """Сбросить пароль администратора."""
    
    # Создаем таблицы (если не созданы)
    Base.metadata.create_all(bind=engine)
    
    session = SessionLocal()
    try:
        # Находим пользователя admin
        admin_user = session.query(User).filter_by(username="admin").first()
        
        if not admin_user:
            print("❌ Пользователь 'admin' не найден в базе данных!")
            return False
        
        # Хешируем новый пароль
        password_hash = hash_password(new_password)
        
        # Обновляем пароль и роль
        admin_user.password_hash = password_hash
        admin_user.role = "admin"
        
        session.commit()
        print(f"✅ Пароль администратора успешно сброшен!")
        print(f"   Логин: admin")
        print(f"   Новый пароль: {new_password}")
        return True
        
    except Exception as e:
        session.rollback()
        print(f"❌ Ошибка сброса пароля: {e}")
        return False
    finally:
        session.close()


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Сбросить пароль администратора")
    parser.add_argument("--password", "-p", required=True, help="Новый пароль для admin")
    
    args = parser.parse_args()
    
    success = reset_admin_password(args.password)
    sys.exit(0 if success else 1)
