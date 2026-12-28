#!/usr/bin/env python3
"""Найти файлы с формой логина во фронтенде."""

import os


def find_login_files():
    """Искать HTML/JS файлы с login/auth."""
    
    frontend_dir = Path(__file__).parent.parent / "frontend"
    
    print(f"🔍 Поиск файлов входа в {frontend_dir}...\n")
    
    for root, dirs, files in os.walk(frontend_dir):
        # Ищем HTML и JS файлы
        for file in files:
            if file.endswith(('.html', '.vue', '.jsx')):
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, frontend_dir.parent)
                
                print(f"📄 {rel_path}")


if __name__ == "__main__":
    find_login_files()
