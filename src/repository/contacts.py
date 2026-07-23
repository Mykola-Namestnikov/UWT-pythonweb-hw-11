from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from src.database import models
from src.database.db import get_db
from src.schemas.contacts import ContactCreate, ContactResponse, ContactUpdate
from src.services.auth import get_current_user
from src.repository import contacts as repository_contacts

router = APIRouter(prefix="/contacts", tags=["contacts"])

@router.post("/", response_model=ContactResponse, status_code=status.HTTP_201_CREATED)
async def create_contact(body: ContactCreate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await repository_contacts.create_contact(body, current_user.id, db)

@router.get("/", response_model=List[ContactResponse])
async def read_contacts(skip: int = 0, limit: int = 100, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    return await repository_contacts.get_contacts(skip, limit, current_user.id, db)

@router.get("/{contact_id}", response_model=ContactResponse)
async def read_contact(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    contact = await repository_contacts.get_contact_by_id(contact_id, current_user.id, db)
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return contact

@router.put("/{contact_id}", response_model=ContactResponse)
async def update_contact(contact_id: int, body: ContactUpdate, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    contact = await repository_contacts.update_contact(contact_id, body, current_user.id, db)
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return contact

@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_contact(contact_id: int, current_user: models.User = Depends(get_current_user), db: Session = Depends(get_db)):
    contact = await repository_contacts.remove_contact(contact_id, current_user.id, db)
    if not contact:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contact not found")
    return None