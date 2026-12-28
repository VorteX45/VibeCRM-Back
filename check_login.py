#!/usr/bin/env python3
"""Проверить как фронтенд отправляет данные логина."""

import requests


def check_current_password():
    """Проверить текущий пароль admin в БД."""
    
    import sys
    import os
    
    # Добавляем путь к backend
    sys.path.insert(0, '/workspace/SalesCRM/backend')
    
    from auth import hash_password
    
    password_hash = hash_password("admin")
    print(f"Хеш пароля 'admin': {password_hash[:80]}...")


def test_login():
    """Протестировать разные варианты логина."""
    
    base_url = "http://localhost:10000/api/v1/auth/login"
    
    # Вариант 1: Пароль admin (как в БД)
    print("\n🔍 Тест 1: Логин 'admin', пароль 'admin'")
    response = requests.post(base_url, json={"username": "admin", "password": "admin"})
    if response.status_code == 200:
        print("✅ УСПЕХ!")
        print(f"   Токен: {response.json().get('access_token', '')[:50]}...")
    else:
        print(f"❌ Ошибка: {response.text}")
    
    # Вариант 2: Пароль admin123 (как мы задавали в скрипте)
    print("\n🔍 Тест 2: Логин 'admin', пароль 'admin123'")
    response = requests.post(base_url, json={"username": "admin", "password": "admin123"})
    if response.status_code == 200:
        print("✅ УСПЕХ!")
        print(f"   Токен: {response.json().get('access_token', '')[:50]}...")
    else:
        print(f"❌ Ошибка: {response.text}")


if __name__ == "__main__":
    check_current_password()
    test_login()
