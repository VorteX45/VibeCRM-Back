from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ============== User Schemas ==============

class UserRole(str, Enum):
    admin = "admin"
    supervisor = "supervisor"
    manager = "manager"


class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    name: Optional[str] = Field(None, max_length=100)  # Имя пользователя
    role: UserRole = UserRole.manager
    is_active: bool = Field(default=True)


class UserCreate(UserBase):
    password: str = Field(..., min_length=6)
    name: Optional[str] = None  # Имя пользователя (опционально при создании)


class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    name: Optional[str] = Field(None, max_length=100)  # Имя пользователя
    role: Optional[UserRole] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None


class ResetPasswordRequest(BaseModel):
    password: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    id: int
    username: str
    name: Optional[str] = None  # Имя пользователя
    role: UserRole
    is_active: bool
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# ============== Client Schemas ==============

class ClientBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=6, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=150)
    active: bool = Field(default=True)


class ClientCreate(ClientBase):
    # Все поля из ClientBase обязательны при создании клиента
    name: str = Field(..., min_length=1, max_length=100)
    phone: str = Field(..., min_length=6, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=150)


class ClientUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    phone: Optional[str] = Field(None, min_length=6, max_length=20)
    email: Optional[str] = Field(None, max_length=100)
    company: Optional[str] = Field(None, max_length=150)
    active: Optional[bool] = None


class ClientOut(ClientBase):
    id: int
    name: str
    owner_id: int
    address: Optional[str] = Field(None, max_length=200)
    city: Optional[str] = Field(None, max_length=100)
    country: Optional[str] = Field(None, max_length=100)
    active: bool = True

    class Config:
        from_attributes = True


# ============== Order Schemas ==============

class OrderStatus(str, Enum):
    new = "new"
    in_progress = "in_progress"
    completed = "completed"
    cancelled = "cancelled"


class OrderBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(default=0.0, ge=0)
    status: OrderStatus = OrderStatus.new


class OrderCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    amount: float = Field(default=0.0, ge=0)
    status: OrderStatus = OrderStatus.new
    client_id: int = Field(..., gt=0)


class OrderUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    amount: Optional[float] = Field(None, ge=0)
    status: Optional[OrderStatus] = None
    client_id: Optional[int] = Field(None, gt=0)


from sqlalchemy.orm import Mapped, relationship

class OrderResponse(OrderBase):
    id: int
    client_id: int
    client_name: Optional[str] = None
    owner_id: int
    created_at: datetime

    class Config:
        from_attributes = True


# ============== Task Schemas ==============


class TaskBase(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = None
    due_date: datetime
    priority: str = Field("medium", pattern="^(low|medium|high)$")
    status: str = Field("pending", pattern="^(pending|completed)$")
    type: str = Field("task", pattern="^(call|meeting|task|email)$")
    client_id: Optional[int] = Field(None, gt=0)
    order_id: Optional[int] = Field(None, gt=0)


class TaskCreate(TaskBase):
    pass


class TaskUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = None
    due_date: Optional[datetime] = None
    priority: Optional[str] = Field(None, pattern="^(low|medium|high)$")
    status: Optional[str] = Field(None, pattern="^(pending|completed)$")
    type: Optional[str] = Field(None, pattern="^(call|meeting|task|email)$")
    client_id: Optional[int] = Field(None, gt=0)
    order_id: Optional[int] = Field(None, gt=0)


class TaskResponse(TaskBase):
    id: int
    user_id: int
    created_at: datetime
    client_name: Optional[str] = None
    order_title: Optional[str] = None

    class Config:
        from_attributes = True


# ============== Auth Schemas ==============

class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    name: Optional[str] = None  # Имя пользователя (если установлено)


class UserOut(BaseModel):
    id: int
    username: str
    name: Optional[str] = None  # Имя пользователя
    role: str

    class Config:
        from_attributes = True


class RoleUpdateRequest(BaseModel):
    role: str = Field(..., pattern="^(admin|supervisor|manager)$")


# ============== Statistics Schemas ==============

class SaleRecord(BaseModel):
    order_id: int
    title: str
    amount: float
    status: str
    client_name: str
    created_at: datetime


class WeeklyStatsResponse(BaseModel):
    week_start_date: datetime
    week_end_date: datetime
    total_sales: float
    orders_count: int
    sales_by_status: dict[str, float]


class WeeklySalesItem(BaseModel):
    """Еженедельная статистика продаж по статусам заказов"""
    week: str  # Формат YYYY-Www (например, "2024-W1")
    total_amount: float
    orders_count: int


class MonthlySalesItem(BaseModel):
    """Месячная статистика продаж по статусам заказов"""
    month: str  # Формат YYYY-MM (например, "2024-01")
    total_amount: float
    orders_count: int


class DailySalesItem(BaseModel):
    """Ежедневная статистика продаж по статусам заказов"""
    day: str  # Формат YYYY-MM-DD (например, "2024-01-15")
    total_amount: float
    orders_count: int


class KpiSummary(BaseModel):
    """Сводные KPI за выбранный период с сравнением к предыдущему"""
    period: str  # Формат YYYY-MM (например, "2024-01")
    total_revenue: float  # Общая выручка за период (₽)
    prev_revenue: float  # Выручка за предыдущий период (₽)
    revenue_growth_pct: Optional[float]  # % прироста к прошлому периоду (None, если нет прошлого периода)
    closed_orders_count: int  # Количество закрытых сделок за период
    avg_check: float  # Средний чек (Выручка / Количество сделок)
    funnel_conversion_pct: float  # Конверсия воронки: % заказов, дошедших от new до completed
    new_clients_count: int  # Количество новых клиентов за период
