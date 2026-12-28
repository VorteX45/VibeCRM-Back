from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from database import get_db
from auth import get_current_user as auth_get_current_user, User
from schemas import ClientCreate, ClientUpdate, ClientOut
from models import Client


router = APIRouter()


@router.get("/", response_model=List[ClientOut])
def list_clients(current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Список клиентов с учетом ролей"""
    
    if current_user.role in ["admin", "supervisor"]:
        clients = db.query(Client).all()
    else:  # manager — только свои клиенты
        clients = db.query(Client).filter(Client.owner_id == current_user.id).all()
    
    return [ClientOut.model_validate(client) for client in clients]


@router.get("/list", response_model=List[ClientOut])
def list_clients_alias(current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Алиас для списка клиентов (совместимость)"""
    return list_clients(current_user, db)


@router.post("/", response_model=ClientOut, status_code=status.HTTP_201_CREATED)
def create_client(client_data: ClientCreate, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Создать нового клиента"""
    
    # Проверка на дубликаты по телефону и email
    if client_data.phone:
        existing_phone = db.query(Client).filter(
            Client.phone == client_data.phone
        ).first()
        
        if existing_phone:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Клиент с таким номером телефона уже существует",
            )
    
    if client_data.email:
        existing_email = db.query(Client).filter(
            Client.email == client_data.email
        ).first()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Клиент с таким email уже существует",
            )
    
    new_client = Client(**client_data.model_dump(), owner_id=current_user.id)
    db.add(new_client)
    db.commit()
    db.refresh(new_client)
    
    return ClientOut.model_validate(new_client)


@router.get("/{client_id}", response_model=ClientOut)
def get_client(client_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Получить клиента по ID"""
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )
    
    return ClientOut.model_validate(client)


@router.put("/update/{client_id}", response_model=ClientOut)
def update_client(client_data: ClientUpdate, client_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Обновить клиента (PUT)"""
    return _update_client_inner(client_data, client_id, current_user, db)

@router.patch("/{client_id}", response_model=ClientOut)
def patch_client(client_data: ClientUpdate, client_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Обновить клиента (PATCH)"""
    return _update_client_inner(client_data, client_id, current_user, db)

def _update_client_inner(client_data: ClientUpdate, client_id: int, current_user: User, db: Session):
    """Внутренняя функция обновления клиента с проверкой уникальности"""
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )
    
    # Проверка на дубликаты по телефону и email (исключая самого клиента)
    update_data = client_data.model_dump(exclude_unset=True)
    
    if "phone" in update_data and update_data["phone"] is not None:
        existing_phone = db.query(Client).filter(
            Client.phone == update_data["phone"],
            Client.id != client_id
        ).first()
        
        if existing_phone:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Клиент с таким номером телефона уже существует",
            )
    
    if "email" in update_data and update_data["email"] is not None:
        existing_email = db.query(Client).filter(
            Client.email == update_data["email"],
            Client.id != client_id
        ).first()
        
        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Клиент с таким email уже существует",
            )
    
    # Обновляем поля (только указанные в запросе)
    for field, value in update_data.items():
        if field == 'active':
            # Поле active всегда обновляется, даже если значение False
            setattr(client, field, value)
        elif value is not None:  # Не обновляем на None значения для других полей
            setattr(client, field, value)
    
    db.commit()
    db.refresh(client)
    
    return ClientOut.model_validate(client)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(client_id: int, current_user: User = Depends(auth_get_current_user), db: Session = Depends(get_db)):
    """Удалить клиента"""
    
    client = db.query(Client).filter(Client.id == client_id).first()
    
    if not client:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Клиент не найден",
        )
    
    db.delete(client)
    db.commit()
