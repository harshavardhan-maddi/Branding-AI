import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import declarative_base, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set")

url = make_url(DATABASE_URL)
if (url.password is None or url.password == "") and os.getenv("POSTGRES_PASSWORD"):
    url = url.set(password=os.getenv("POSTGRES_PASSWORD"))

engine = create_engine(url.render_as_string(hide_password=False), pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
