from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: EmailStr
    created_at: datetime

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    user: UserOut


class BrandRequestIn(BaseModel):
    business_type: str = Field(min_length=1, max_length=120)
    audience: str = Field(min_length=1, max_length=120)
    tone: Optional[str] = Field(default=None, max_length=80)


class BrandNameResponse(BaseModel):
    names: List[str]
    brand_request_id: int
    result_id: int


class ContentRequestIn(BaseModel):
    brand_name: str = Field(min_length=1, max_length=120)
    content_type: str = Field(min_length=1, max_length=80)
    tone: Optional[str] = Field(default=None, max_length=80)
    audience: Optional[str] = Field(default=None, max_length=120)


class ContentResponse(BaseModel):
    content: Dict[str, Any]
    result_id: int


class LogoRequestIn(BaseModel):
    brand_name: str = Field(min_length=1, max_length=120)
    industry: str = Field(min_length=1, max_length=120)
    style: Optional[str] = Field(default=None, max_length=120)
    colors: Optional[str] = Field(default=None, max_length=120)


class LogoResponse(BaseModel):
    image_base64: str
    prompt: str
    result_id: int


class SentimentRequestIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class SentimentResponse(BaseModel):
    label: str
    score: float
    result_id: int


class DashboardStats(BaseModel):
    scope: str
    total: int
    by_type: Dict[str, int]
    most_used_type: Optional[str]
    most_used_count: int


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str
    message_id: int


class ChatHistoryItem(BaseModel):
    id: int
    message: str
    reply: str
    created_at: datetime

    class Config:
        from_attributes = True


class ChatHistoryResponse(BaseModel):
    items: List[ChatHistoryItem]
