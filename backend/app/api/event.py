"""
Event API endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.models import Event

router = APIRouter(prefix="/events", tags=["events"])


@router.get("/")
def list_events(db: Session = Depends(get_db)):
    return db.query(Event).order_by(Event.start_chapter).all()


@router.get("/{event_id}")
def get_event(event_id: str, db: Session = Depends(get_db)):
    event = db.query(Event).filter(Event.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.post("/")
def create_event(name: str, start_chapter: str = "", db: Session = Depends(get_db)):
    event = Event(name=name, start_chapter=start_chapter)
    db.add(event)
    db.flush()
    db.refresh(event)
    return event


@router.get("/search/{keyword}")
def search_events(keyword: str, db: Session = Depends(get_db)):
    return db.query(Event).filter(
        Event.name.ilike(f"%{keyword}%")
    ).order_by(Event.start_chapter).all()
