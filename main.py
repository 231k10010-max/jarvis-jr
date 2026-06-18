from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.db.database import init_db
from backend.routers import chat, tasks

app = FastAPI(title="JARVIS API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_db()

app.include_router(chat.router)
app.include_router(tasks.router)

@app.get("/")
def root():
    return {"status": "online", "system": "JARVIS v1.0", "message": "All systems nominal."}

@app.get("/health")
def health():
    return {"status": "ok"}
