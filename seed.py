from sqlalchemy.orm import Session
from database import engine, Base, SessionLocal
from models import User, Client
from auth import hash_password

# Пароли для тестовых пользователей (с правильным хешированием)
TEST_USERS = [
    {"username": "admin", "password": "admin", "role": "admin", "name": "Администратор"},
    {"username": "alexey", "password": "alexey", "role": "supervisor", "name": "Алексей Иванов"},
    {"username": "sergey", "password": "sergey", "role": "manager", "name": "Сергей Петров"},
]

# Тестовые клиенты с полными данными
TEST_CLIENTS = [
    {
        "name": "Иван Иванов",
        "phone": "+79001234567",
        "email": "ivan@example.com",
        "company": "ООП Иван",
        "address": "ул. Пушкина, д. 10",
        "city": "Москва",
        "country": "Россия",
        "owner_id": 1
    },
    {
        "name": "Петр Петров",
        "phone": "+79007654321",
        "email": "petr@example.com",
        "company": "ООО Петр",
        "address": "пр. Ленина, д. 25",
        "city": "Санкт-Петербург",
        "country": "Россия",
        "owner_id": 1
    },
]


def seed_users(db: Session):
    """Создание тестовых пользователей"""
    for user_data in TEST_USERS:
        # Проверяем, существует ли уже пользователь
        existing_user = db.query(User).filter(User.username == user_data["username"]).first()
        
        if not existing_user:
            password_hash = hash_password(user_data["password"])
            user = User(
                username=user_data["username"],
                password_hash=password_hash,
                role=user_data["role"],
                name=user_data["name"]
            )
            db.add(user)
        else:
            # Обновляем существующего пользователя
            password_hash = hash_password(user_data["password"])
            existing_user.password_hash = password_hash
            existing_user.role = user_data["role"]
            existing_user.name = user_data["name"]
    
    db.commit()


def seed_clients(db: Session):
    """Создание тестовых клиентов"""
    for client_data in TEST_CLIENTS:
        # Проверяем, существует ли уже клиент
        existing_client = db.query(Client).filter(
            Client.name == client_data["name"]
        ).first()
        
        if not existing_client:
            client = Client(**client_data)
            db.add(client)
    
    db.commit()


def init_db():
    """Инициализация БД при старте приложения"""
    # Создаём таблицы
    Base.metadata.create_all(bind=engine)
    
    # Заполняем данными (через SessionLocal напрямую)
    session = SessionLocal()
    try:
        seed_users(session)
        seed_clients(session)
    finally:
        session.close()


if __name__ == "__main__":
    print("Запуск инициализации БД...")
    init_db()
    print("Базы данных успешно заполнены!")
