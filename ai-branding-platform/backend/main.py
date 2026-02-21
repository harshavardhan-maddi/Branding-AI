import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from auth.auth_routes import router as auth_router
from database import engine
from models import Base
from routes.brand import router as brand_router
from routes.chat import router as chat_router
from routes.content import router as content_router
from routes.logo import router as logo_router
from routes.stats import router as stats_router
from routes.sentiment import router as sentiment_router

load_dotenv()


def get_allowed_origins() -> list[str]:
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if raw:
        origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    else:
        origins = ["*"]

    # Allow file:// (Origin: null) during local development when using static files.
    if "*" in origins and "null" not in origins:
        origins.append("null")

    return origins


def init_db() -> None:
    auto_create = os.getenv("AUTO_CREATE_TABLES", "true").lower() in {"1", "true", "yes"}
    if auto_create:
        Base.metadata.create_all(bind=engine)


app = FastAPI(title="AI Branding Assistant", version="1.0.0")

allowed_origins = get_allowed_origins()
allow_credentials = "*" not in allowed_origins

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=allow_credentials,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(brand_router)
app.include_router(chat_router)
app.include_router(content_router)
app.include_router(logo_router)
app.include_router(sentiment_router)
app.include_router(stats_router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/")
def root() -> dict:
    return {"status": "ok", "message": "AI Branding Assistant API"}


@app.get("/health")
def health() -> dict:
    return {"status": "healthy"}
