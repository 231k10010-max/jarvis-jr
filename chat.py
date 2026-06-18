from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from backend.db.database import get_db
from backend.services.jarvis_service import JarvisService

router = APIRouter(prefix="/chat", tags=["chat"])
jarvis = JarvisService()

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    action: dict | None = None
    action_result: str | None = None

@router.post("/", response_model=ChatResponse)
def chat(req: ChatRequest, db: Session = Depends(get_db)):
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="メッセージが空です")
    result = jarvis.chat(db, req.message)
    return ChatResponse(**result)

@router.get("/history")
def get_history(db: Session = Depends(get_db)):
    messages = jarvis.get_history(db, limit=50)
    return {"messages": messages}

@router.delete("/history")
def clear_history(db: Session = Depends(get_db)):
    from backend.models.models import Message
    db.query(Message).delete()
    db.commit()
    return {"status": "cleared"}
