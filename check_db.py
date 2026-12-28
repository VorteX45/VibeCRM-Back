#!/usr/bin/env python3
"""Проверить какие базы данных существуют и где они находятся."""

import os


def check_databases():
    """Найти все crm.db файлы в проекте."""
    
    print("🔍 Поиск файлов crm.db...\n")
    
    # Ищем во всех директориях
    for root, dirs, files in os.walk('.'):
        if 'crm.db' in files:
            full_path = os.path.join(root, 'crm.db')
            rel_path = os.path.relpath(full_path)
            size = os.path.getsize(full_path)
            
            print(f"📁 crm.db найден:")
            print(f"   Путь: {rel_path}")
            print(f"   Размер: {size} байт")
            print()


if __name__ == "__main__":
    check_databases()
