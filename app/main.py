"""FastAPI application entry point."""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import Base, engine, SessionLocal
from . import models
from .seed import seed
from .routers.api import router
from .services.ml_service import models as load_models

app=FastAPI(title="EduCareer AI",version="1.0.0",description="Education and career intelligence platform")
configured_origins = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
).split(",")
cors_origins = {
    origin.strip().rstrip("/")
    for origin in configured_origins
    if origin.strip()
}
cors_origins.add("https://splendorous-genie-8629a8.netlify.app")
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)
@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    db=SessionLocal()
    try: seed(db)
    finally: db.close()
    load_models()
@app.get("/")
def root(): return {"name":"EduCareer AI","docs":"/docs","status":"ready"}
