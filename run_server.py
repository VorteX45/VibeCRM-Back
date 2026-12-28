#!/usr/bin/env python3
"""Запуск FastAPI сервера CRM системы с поддержкой hot-reload."""

import os
import sys
from pathlib import Path


def setup_database_path():
    """Настроить путь к базе данных - использовать backend/crm.db"""
    
    # Получаем абсолютный путь к текущему скрипту
    script_dir = Path(__file__).parent.resolve()
    
    # Устанавливаем рабочую директорию в папку backend
    os.chdir(script_dir)
    
    # Гарантируем что база данных существует и находится в backend/
    db_path = script_dir / "crm.db"
    
    if not db_path.exists():
        print(f"⚠️  База данных не найдена: {db_path}")
        print("   Создаём новую базу данных...")
        
        from database import Base, engine
        
        # Очищаем и создаём таблицы заново
        with engine.connect() as conn:
            conn.execute(engine.Dialect().drop_all(Base.metadata))
            Base.metadata.create_all(bind=engine)
        
        print("✅ База данных создана!")
    
    return db_path


if __name__ == "__main__":
    # Сначала настраиваем путь к БД
    setup_database_path()
    
    # Теперь запускаем сервер
    import uvicorn
    
    print(f"🚀 Запуск сервера CRM...")
    print(f"   База данных: {Path('crm.db').absolute()}")
    print(f"   Порт: 10000")
    print()
    
    # Бэкенд работает на порту 10000, фронтенд на порту 80
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=10000,
        reload=True,           # Включаем hot-reload для разработки
        log_level="info"
    )
