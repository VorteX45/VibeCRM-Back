#!/usr/bin/env python3
"""Простой скрипт для сброса пароля admin через raw SQL."""

import sys
import os
import hashlib


def hash_password(password: str) -> str:
    """Хеширование пароля с солью в формате salt$hash - копия из auth.py"""
    salt = "sales-crm-salt-2026"
    password_bytes = password.encode("utf-8")
    salted = (salt + password).encode("utf-8")
    hash_result = hashlib.pbkdf2_hmac(
        "sha256", salted, b"saltkey", 100000
    )
    return f"{salt}${hash_result.hex()}"


def reset_admin():
    """Сбросить пароль администратора в SQLite БД."""
    
    # Импортируем после добавления пути
    from database import engine
    
    conn = engine.connect()
    cursor = conn.connection.cursor()
    
    try:
        # Проверяем, есть ли таблица users
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            print("❌ Таблица 'users' не найдена!")
            return False
        
        # Проверяем наличие admin пользователя
        cursor.execute("SELECT id, username, password_hash, role FROM users WHERE username='admin'")
        result = cursor.fetchone()
        
        if not result:
            print("❌ Пользователь 'admin' не найден в базе данных!")
            
            # Создаём admin если его нет
            password_hash = hash_password("admin123")
            
            cursor.execute("""
                INSERT INTO users (username, password_hash, role, name) 
                VALUES (?, ?, 'admin', ?)
            """, ("admin", password_hash, "Администратор"))
            
            conn.commit()
            print("✅ Пользователь 'admin' создан!")
        else:
            # Обновляем пароль существующего admin
            password_hash = hash_password("admin123")
            
            cursor.execute("""
                UPDATE users 
                SET password_hash = ?, role = 'admin', name = ? 
                WHERE username = 'admin'
            """, (password_hash, "Администратор"))
            
            conn.commit()
            print("✅ Пароль администратора обновлён!")
        
        # Проверяем результат - выводим ВСЕ данные о пользователях
        cursor.execute("SELECT id, username, password_hash, role FROM users")
        all_users = cursor.fetchall()
        
        print(f"\n📋 Все пользователи в БД ({len(all_users)}):")
        for user in all_users:
            print(f"   ID: {user[0]}, Логин: {user[1]}, Роль: {user[3]}")
            
        # Проверяем admin конкретно
        cursor.execute("SELECT id, username, password_hash FROM users WHERE username='admin'")
        admin = cursor.fetchone()
        
        if admin:
            print(f"\n📋 Информация об admin:")
            print(f"   ID: {admin[0]}")
            print(f"   Логин: {admin[1]}")
            print(f"   Пароль (хеш): {admin[2][:80]}...")
            
        return True
        
    except Exception as e:
        conn.rollback()
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        conn.close()


if __name__ == "__main__":
    success = reset_admin()
    sys.exit(0 if success else 1)
