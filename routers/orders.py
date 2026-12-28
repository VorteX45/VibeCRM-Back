from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from auth import get_current_user as auth_get_current_user
from schemas import OrderCreate, OrderUpdate, OrderResponse, OrderStatus
from models import Order, Client, User


router = APIRouter()


def _get_order(order_id: int, db: Session, current_user: User) -> Order | None:
    """Получение заказа с проверкой доступа."""
    
    if current_user.role in ["admin", "supervisor"]:
        order = db.query(Order).filter(Order.id == order_id).first()
    else:  # manager
        order = db.query(Order).filter(
            Order.id == order_id,
            Order.owner_id == current_user.id
        ).first()
    
    return order


@router.post("/create")
def create_order(order: OrderCreate, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Создание нового заказа"""
    
    # Проверка существования клиента
    client = db.query(Client).filter(Client.id == order.client_id).first()
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Клиент с id {order.client_id} не найден",
        )
    
    # Проверка прав владельца клиента (только владелец или админ)
    user_ids = [current_user.id] if current_user.role not in ["admin", "supervisor"] else None
    is_owner = False
    if user_ids:
        is_owner = client.owner_id in user_ids
    
    # Admin и supervisor имеют доступ ко всем клиентам
    if not is_owner and current_user.role not in ["admin", "supervisor"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Нет доступа к этому клиенту",
        )
    
    # Создание заказа
    new_order = Order(
        title=order.title,
        amount=order.amount,
        status=str(order.status.value) if isinstance(order.status, OrderStatus) else order.status,
        client_id=order.client_id,
        owner_id=current_user.id,
    )
    
    db.add(new_order)
    db.commit()
    db.refresh(new_order)
    
    return new_order


@router.get("/list", response_model=list[OrderResponse])
def get_list_orders(
    skip: int = 0,
    limit: int = 100,
    status_filter: OrderStatus | None = None,
    client_id: int | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user)
):
    """Получение списка заказов"""
    
    # Если роль admin или supervisor — возвращать все заказы. Если manager — фильтровать по owner_id == current_user.id
    if current_user.role in ["admin", "supervisor"]:
        query = db.query(Order)
    else:  # manager
        query = db.query(Order).filter(Order.owner_id == current_user.id)
    
    # Фильтр по статусу (только для completed — продажи)
    if status_filter:
        query = query.filter(Order.status == str(status_filter.value))
    
    # Фильтр по клиенту
    if client_id:
        client = db.query(Client).filter(Client.id == client_id).first()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Клиент с id {client_id} не найден",
            )
        query = query.filter(Order.client_id == client_id)
    
    orders = query.offset(skip).limit(limit).all()
    
    # Добавляем client_name к каждому заказу
    orders_with_client = []
    for order in orders:
        order_response = OrderResponse(
            id=order.id,
            title=order.title,
            amount=order.amount,
            status=order.status,
            client_id=order.client_id,
            owner_id=order.owner_id,
            created_at=order.created_at,
            client_name=order.client.name if order.client else None
        )
        orders_with_client.append(order_response)
    
    return orders_with_client


@router.get("/get/{order_id}", response_model=OrderResponse)
def get_single_order(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Получение заказа по id"""
    
    order = _get_order(order_id, db, current_user)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заказ не найден",
        )
    
    return OrderResponse.model_validate(order)


@router.patch("/update-status/{order_id}", response_model=OrderResponse)
def update_order_status(order_id: int, order_update: OrderUpdate, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Быстрая смена статуса заказа"""
    
    order = _get_order(order_id, db, current_user)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заказ не найден",
        )
    
    # Обновляем только статус (если он указан в запросе)
    if hasattr(order_update, 'status') and order_update.status is not None:
        new_status = str(order_update.status.value)
        order.__dict__['status'] = new_status
    
    db.commit()
    db.refresh(order)
    
    return OrderResponse.model_validate(order)


@router.patch("/update/{order_id}", response_model=OrderResponse)
def update_single_order(order_id: int, order_update: OrderUpdate, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Обновление заказа"""
    
    order = _get_order(order_id, db, current_user)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заказ не найден",
        )
    
    # Если клиент указан — проверяем его существование
    if hasattr(order_update, 'client_id') and order_update.client_id is not None:
        client = db.query(Client).filter(Client.id == order_update.client_id).first()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Клиент с id {order_update.client_id} не найден",
            )
        # Проверка прав владельца клиента
        user_ids = [current_user.id] if current_user.role not in ["admin", "supervisor"] else None
        is_owner = False
        if user_ids:
            is_owner = client.owner_id in user_ids
        
        # Admin и supervisor имеют доступ ко всем клиентам
        if not is_owner and current_user.role not in ["admin", "supervisor"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Нет доступа к этому клиенту",
            )
    
    # Обновляем поля
    for field, value in order_update.model_dump(exclude_unset=True).items():
        setattr(order, field, value)
    
    db.commit()
    db.refresh(order)
    
    return OrderResponse.model_validate(order)


@router.delete("/delete/{order_id}")
def delete_single_order(order_id: int, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Удаление заказа"""
    
    order = _get_order(order_id, db, current_user)
    
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Заказ не найден",
        )
    
    db.delete(order)
    db.commit()
