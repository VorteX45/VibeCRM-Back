from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Annotated
from datetime import datetime

from database import get_db
from auth import get_current_user as auth_get_current_user
from models import User, Order
from schemas import WeeklySalesItem, MonthlySalesItem, DailySalesItem


def get_week_key(created_at: str) -> str:
    """Получает ключ недели из даты в формате YYYY-Www"""
    from datetime import datetime
    dt = datetime.fromisoformat(created_at)
    iso_calculator = dt.isocalendar()
    return f"{dt.year}-W{iso_calculator.week:02d}"


def get_week_range(week_key: str):
    """Получает даты начала и конца недели по ключу YYYY-Www"""
    from datetime import datetime, timedelta
    
    year_str = week_key.split("-")[0]
    week_num = int(week_key.split("-W")[1])
    
    # Создаем дату первого дня года
    start_of_year = datetime(int(year_str), 1, 1)
    
    # Находим первый день недели (понедельник — ISO стандарт)
    days_since_start = start_of_year.isoweekday() - 1
    first_monday = start_of_year - timedelta(days=days_since_start)
    
    # Сдвигаем к нужной неделе
    weeks_offset = week_num - 1
    target_monday = first_monday + timedelta(weeks=weeks_offset)
    
    week_end_date = target_monday + timedelta(days=6)
    
    return {
        "week_start": target_monday,
        "week_end": week_end_date
    }


router = APIRouter()


@router.get("/weekly-sales", response_model=List[WeeklySalesItem])
def get_weekly_sales(
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user)
):
    """
    Получает еженедельную статистику продаж по статусам заказов.
    
    Для менеджера — только его заказы, для админа и руководителя — все заказы со статусом completed.
    Агрегация происходит через группировку в Python на основе ключа недели (YYYY-Www).
    """
    
    # Определяем фильтр по owner_id в зависимости от роли пользователя
    if current_user.role in ("admin", "supervisor"):
        subquery = db.query(Order.id).filter(
            Order.status == "completed"
        )
        order_ids = subquery.all()
        orders = db.query(Order).filter(
            Order.id.in_([o[0] for o in order_ids])
        ).all()
    else:  # manager — только свои заказы
        orders = db.query(Order).filter(
            Order.status == "completed",
            Order.owner_id == current_user.id
        ).all()
    
    if not orders:
        return []
    
    # Группируем заказы по неделям и агрегируем статистику
    weekly_stats: dict[str, dict] = {}
    
    for order in orders:
        week_key = get_week_key(order.created_at.isoformat())
        
        if week_key not in weekly_stats:
            weekly_stats[week_key] = {
                "total_amount": 0.0,
                "orders_count": 0
            }
        
        weekly_stats[week_key]["total_amount"] += order.amount
        weekly_stats[week_key]["orders_count"] += 1
    
    # Преобразуем в список объектов WeeklySalesItem и добавляем даты недели
    result = []
    for week, stats in sorted(weekly_stats.items()):
        week_range = get_week_range(week)
        
        item = WeeklySalesItem(
            week=week,
            total_amount=round(stats["total_amount"], 2),
            orders_count=stats["orders_count"]
        )
        result.append(item)
    
    return result


def get_day_key(created_at: str) -> str:
    """Получает ключ дня из даты в формате YYYY-MM-DD"""
    dt = datetime.fromisoformat(created_at)
    return f"{dt.year}-{dt.month:02d}-{dt.day:02d}"


@router.get("/daily-sales", response_model=List[DailySalesItem])
def get_daily_sales(
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user)
):
    """
    Получает ежедневную статистику продаж по статусам заказов.
    
    Для менеджера — только его заказы, для админа и руководителя — все заказы со статусом completed.
    Агрегация происходит через группировку в Python на основе ключа дня (YYYY-MM-DD).
    """
    
    # Определяем фильтр по owner_id в зависимости от роли пользователя
    if current_user.role in ("admin", "supervisor"):
        subquery = db.query(Order.id).filter(
            Order.status == "completed"
        )
        order_ids = subquery.all()
        orders = db.query(Order).filter(
            Order.id.in_([o[0] for o in order_ids])
        ).all()
    else:  # manager — только свои заказы
        orders = db.query(Order).filter(
            Order.status == "completed",
            Order.owner_id == current_user.id
        ).all()
    
    if not orders:
        return []
    
    # Группируем заказы по дням и агрегируем статистику
    daily_stats: dict[str, dict] = {}
    
    for order in orders:
        day_key = get_day_key(order.created_at.isoformat())
        
        if day_key not in daily_stats:
            daily_stats[day_key] = {
                "total_amount": 0.0,
                "orders_count": 0
            }
        
        daily_stats[day_key]["total_amount"] += order.amount
        daily_stats[day_key]["orders_count"] += 1
    
    # Преобразуем в список объектов DailySalesItem
    result = []
    for day, stats in sorted(daily_stats.items()):
        item = DailySalesItem(
            day=day,
            total_amount=round(stats["total_amount"], 2),
            orders_count=stats["orders_count"]
        )
        result.append(item)
    
    return result


def get_month_key(created_at: str) -> str:
    """Получает ключ месяца из даты в формате YYYY-MM"""
    dt = datetime.fromisoformat(created_at)
    return f"{dt.year}-{dt.month:02d}"


@router.get("/monthly-sales", response_model=List[MonthlySalesItem])
def get_monthly_sales(
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user)
):
    """
    Получает месячную статистику продаж по статусам заказов.
    
    Для менеджера — только его заказы, для админа и руководителя — все заказы со статусом completed.
    Агрегация происходит через группировку в Python на основе ключа месяца (YYYY-MM).
    """
    
    # Определяем фильтр по owner_id в зависимости от роли пользователя
    if current_user.role in ("admin", "supervisor"):
        subquery = db.query(Order.id).filter(
            Order.status == "completed"
        )
        order_ids = subquery.all()
        orders = db.query(Order).filter(
            Order.id.in_([o[0] for o in order_ids])
        ).all()
    else:  # manager — только свои заказы
        orders = db.query(Order).filter(
            Order.status == "completed",
            Order.owner_id == current_user.id
        ).all()
    
    if not orders:
        return []
    
    # Группируем заказы по месяцам и агрегируем статистику
    monthly_stats: dict[str, dict] = {}
    
    for order in orders:
        month_key = get_month_key(order.created_at.isoformat())
        
        if month_key not in monthly_stats:
            monthly_stats[month_key] = {
                "total_amount": 0.0,
                "orders_count": 0
            }
        
        monthly_stats[month_key]["total_amount"] += order.amount
        monthly_stats[month_key]["orders_count"] += 1
    
    # Преобразуем в список объектов MonthlySalesItem
    result = []
    for month, stats in sorted(monthly_stats.items()):
        item = MonthlySalesItem(
            month=month,
            total_amount=round(stats["total_amount"], 2),
            orders_count=stats["orders_count"]
        )
        result.append(item)
    
    return result
