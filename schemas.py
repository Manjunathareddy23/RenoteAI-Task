from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    email: str
    username: str


class UserCreate(UserBase):
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(UserBase):
    id: int
    created_at: datetime
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    email: Optional[str] = None


class DocumentResponse(BaseModel):
    id: int
    filename: str
    file_type: str
    created_at: datetime
    processed: bool

    class Config:
        from_attributes = True


class ChatRequest(BaseModel):
    document_id: int
    question: str


class ChatResponse(BaseModel):
    question: str
    answer: str
    sources: list[str]  # List of relevant document chunks


class ChatWithMultipleDocumentsRequest(BaseModel):
    question: str


class ChatWithMultipleDocumentsResponse(BaseModel):
    question: str
    answer: str
    sources: list[dict]  # List of dicts with document_id and chunk text
