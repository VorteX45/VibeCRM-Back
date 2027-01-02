from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Annotated, Optional
from datetime import datetime

from database import get_db
from auth import get_current_user as auth_get_current_user
from models import User, Order, Client
from schemas import WeeklySalesItem, MonthlySalesItem, DailySalesItem, KpiSummary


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


def get_period_range(period: str):
    """Получает (start, end) периода по формату YYYY-MM (end — первый день следующего месяца)"""
    year, month = map(int, period.split("-"))
    start = datetime(year, month, 1)
    if month < 12:
        end = datetime(year, month + 1, 1)
    else:
        end = datetime(year + 1, 1, 1)
    return start, end


@router.get("/kpi", response_model=KpiSummary)
def get_kpi_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user),
    period: Optional[str] = None
):
    """
    Получает сводные KPI за выбранный период (по умолчанию — текущий месяц)
    со сравнением с предыдущим периодом.

    Для менеджера — только его заказы и клиенты, для админа и руководителя — все.
    Конверсия воронки считается как % заказов со статусом completed среди всех созданных в периоде.
    """
    if period is None:
        now = datetime.utcnow()
        period = f"{now.year}-{now.month:02d}"

    parts = period.split("-")
    try:
        year, month = map(int, parts)
    except (ValueError, TypeError):
        raise HTTPException(status_code=422, detail="Неверный формат периода: ожидается YYYY-MM")

    start, end = get_period_range(period)

    # Прошлый период
    prev_month = month - 1
    if prev_month == 0:
        prev_period = f"{year - 1}-12"
    else:
        prev_period = f"{year}-{prev_month:02d}"
    prev_start, prev_end = get_period_range(prev_period)

    # Определяем фильтр по owner_id в зависимости от роли пользователя
    if current_user.role in ("admin", "supervisor"):
        completed_orders = db.query(Order).filter(
            Order.status == "completed"
        ).all()
        all_orders = db.query(Order).all()
        clients = db.query(Client).all()
    else:  # manager — только свои заказы и клиенты
        completed_orders = db.query(Order).filter(
            Order.status == "completed",
            Order.owner_id == current_user.id
        ).all()
        all_orders = db.query(Order).filter(
            Order.owner_id == current_user.id
        ).all()
        clients = db.query(Client).filter(
            Client.owner_id == current_user.id
        ).all()

    # Закрытые сделки за текущий и предыдущий периоды
    cur_completed = [o for o in completed_orders if start <= o.created_at < end]
    prev_completed = [o for o in completed_orders if prev_start <= o.created_at < prev_end]

    total_revenue = round(sum(o.amount for o in cur_completed), 2)
    prev_revenue = round(sum(o.amount for o in prev_completed), 2)

    closed_orders_count = len(cur_completed)
    avg_check = round(total_revenue / closed_orders_count, 2) if closed_orders_count else 0.0

    # Конверсия воронки: закрытые / все созданные в периоде
    cur_all_count = sum(1 for o in all_orders if start <= o.created_at < end)
    funnel_conversion_pct = round(100 * len(cur_completed) / cur_all_count, 2) if cur_all_count else 0.0

    # Новые клиенты за период (по дате создания)
    new_clients_count = sum(1 for c in clients if start <= c.created_at < end)

    revenue_growth_pct = None
    if prev_revenue > 0:
        revenue_growth_pct = round((total_revenue - prev_revenue) / prev_revenue * 100, 2)

    return KpiSummary(
        period=period,
        total_revenue=total_revenue,
        prev_revenue=prev_revenue,
        revenue_growth_pct=revenue_growth_pct,
        closed_orders_count=closed_orders_count,
        avg_check=avg_check,
        funnel_conversion_pct=funnel_conversion_pct,
        new_clients_count=new_clients_count
    )
