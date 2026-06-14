"""
Character API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.models import Character

router = APIRouter(prefix="/characters", tags=["characters"])


@router.get("/")
def list_characters(db: Session = Depends(get_db)):
    return db.query(Character).order_by(Character.name).all()


@router.get("/{character_id}")
def get_character(character_id: str, db: Session = Depends(get_db)):
    char = db.query(Character).filter(Character.id == character_id).first()
    if not char:
        raise HTTPException(status_code=404, detail="Character not found")
    return char


@router.post("/")
def create_character(name: str, faction: str = "", db: Session = Depends(get_db)):
    existing = db.query(Character).filter(Character.name == name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Character already exists")
    char = Character(name=name, faction=faction)
    db.add(char)
    db.flush()
    db.refresh(char)
    return char


@router.get("/search/{keyword}")
def search_characters(keyword: str, db: Session = Depends(get_db)):
    return db.query(Character).filter(
        Character.name.ilike(f"%{keyword}%")
    ).order_by(Character.name).all()
