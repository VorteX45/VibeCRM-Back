from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from auth import get_current_user as auth_get_current_user
from schemas import TaskCreate, TaskUpdate, TaskResponse
from models import Task, Client, Order, User


router = APIRouter()


def _get_task(task_id: int, db: Session, current_user: User) -> Task | None:
    """Получение задачи с проверкой доступа."""

    if current_user.role in ["admin", "supervisor"]:
        task = db.query(Task).filter(Task.id == task_id).first()
    else:  # manager
        task = db.query(Task).filter(
            Task.id == task_id,
            Task.user_id == current_user.id
        ).first()

    return task


@router.get("/", response_model=list[TaskResponse])
def get_list_tasks(
    status_filter: str | None = None,
    type_filter: str | None = None,
    priority_filter: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(auth_get_current_user)
):
    """Получение списка задач. Admin и supervisor видят задачи всех пользователей."""

    if current_user.role in ["admin", "supervisor"]:
        query = db.query(Task)
    else:  # manager
        query = db.query(Task).filter(Task.user_id == current_user.id)

    if status_filter:
        query = query.filter(Task.status == status_filter)

    if type_filter:
        query = query.filter(Task.type == type_filter)

    if priority_filter:
        query = query.filter(Task.priority == priority_filter)

    if date_from:
        query = query.filter(Task.due_date >= date_from)

    if date_to:
        query = query.filter(Task.due_date <= date_to)

    tasks = query.order_by(Task.due_date.asc()).all()

    tasks_with_info = []
    for task in tasks:
        tasks_with_info.append(TaskResponse(
            id=task.id,
            title=task.title,
            description=task.description,
            due_date=task.due_date,
            priority=task.priority,
            status=task.status,
            type=task.type,
            user_id=task.user_id,
            client_id=task.client_id,
            order_id=task.order_id,
            created_at=task.created_at,
            client_name=task.client.name if task.client else None,
            order_title=task.order.title if task.order else None,
        ))

    return tasks_with_info


@router.post("/", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Создание новой задачи"""

    # Проверка существования клиента (если указан)
    if task.client_id:
        client = db.query(Client).filter(Client.id == task.client_id).first()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Клиент с id {task.client_id} не найден",
            )

    # Проверка существования заказа (если указан)
    if task.order_id:
        order = db.query(Order).filter(Order.id == task.order_id).first()
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Заказ с id {task.order_id} не найден",
            )

    new_task = Task(
        title=task.title,
        description=task.description,
        due_date=task.due_date,
        priority=task.priority,
        status=task.status,
        type=task.type,
        user_id=current_user.id,
        client_id=task.client_id,
        order_id=task.order_id,
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return TaskResponse(
        id=new_task.id,
        title=new_task.title,
        description=new_task.description,
        due_date=new_task.due_date,
        priority=new_task.priority,
        status=new_task.status,
        type=new_task.type,
        user_id=new_task.user_id,
        client_id=new_task.client_id,
        order_id=new_task.order_id,
        created_at=new_task.created_at,
        client_name=new_task.client.name if new_task.client else None,
        order_title=new_task.order.title if new_task.order else None,
    )


@router.get("/{task_id}", response_model=TaskResponse)
def get_single_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Получение задачи по id"""

    task = _get_task(task_id, db, current_user)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена",
        )

    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        due_date=task.due_date,
        priority=task.priority,
        status=task.status,
        type=task.type,
        user_id=task.user_id,
        client_id=task.client_id,
        order_id=task.order_id,
        created_at=task.created_at,
        client_name=task.client.name if task.client else None,
        order_title=task.order.title if task.order else None,
    )


@router.patch("/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Частичное обновление задачи (включая смену статуса на completed)"""

    task = _get_task(task_id, db, current_user)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена",
        )

    # Если клиент указан — проверяем его существование
    if task_update.client_id is not None:
        client = db.query(Client).filter(Client.id == task_update.client_id).first()
        if not client:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Клиент с id {task_update.client_id} не найден",
            )

    # Если заказ указан — проверяем его существование
    if task_update.order_id is not None:
        order = db.query(Order).filter(Order.id == task_update.order_id).first()
        if not order:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Заказ с id {task_update.order_id} не найден",
            )

    # Обновляем только переданные поля
    for field, value in task_update.model_dump(exclude_unset=True).items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return TaskResponse(
        id=task.id,
        title=task.title,
        description=task.description,
        due_date=task.due_date,
        priority=task.priority,
        status=task.status,
        type=task.type,
        user_id=task.user_id,
        client_id=task.client_id,
        order_id=task.order_id,
        created_at=task.created_at,
        client_name=task.client.name if task.client else None,
        order_title=task.order.title if task.order else None,
    )


@router.delete("/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(auth_get_current_user)):
    """Удаление задачи"""

    task = _get_task(task_id, db, current_user)

    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Задача не найдена",
        )

    db.delete(task)
    db.commit()
