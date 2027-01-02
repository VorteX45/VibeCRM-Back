from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import engine, Base, get_db, SessionLocal
from seed import seed_users


@asynccontextmanager
async def lifespan(app: FastAPI):
    # При старте приложения инициализируем БД
    from seed import init_db
    init_db()  # Заполняем тестовыми данными (пользователи и клиенты)
    
    yield
    
    # При остановке - можно добавить очистку БД для тестов (опционально)


# Создаём приложение FastAPI ПЕРЕД добавлением middleware
# Отключаем автоматический редирект для POST-запросов (проблема с 307 redirect)
app = FastAPI(lifespan=lifespan)
app.router.redirect_slashes = False

# CORS middleware - разрешаем localhost, 127.0.0.1, порт 80 и null (для file://)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",      # Фронтенд на порту 80
        "http://localhost:80",    # Явный порт 80
        "http://127.0.0.1",
        "http://127.0.0.1:80",
        "http://localhost:8080",
        "null",                  # Для file:// схем
        "http://127.0.0.1:5500",  # VS Code Live Server
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["Authorization", "Content-Type"],
)


# Import routers
from routers.auth_router import router as auth_router
from routers import users
from routers.clients import router as clients_router
from routers.orders import router  # Orders роутер без алиаса (используется как есть)
from routers.tasks import router as tasks_router
from routers.stats_router import router as stats_router

# Include router paths - explicitly set prefixes to avoid conflicts
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Auth"])  # Changed from /auth to /api/v1/auth
app.include_router(users.router, prefix="/api/v1/users", tags=["Users"])
app.include_router(clients_router, prefix="/api/v1/clients", tags=["Clients"])
# Orders router - include with prefix for consistency
app.include_router(router, prefix="/api/v1/orders", tags=["Orders"])
app.include_router(tasks_router, prefix="/api/v1/tasks", tags=["Tasks"])
app.include_router(stats_router, prefix="/api/v1/stats", tags=["Statistics"])


@app.get("/health")
def health_check():
    return {"status": "ok"}
