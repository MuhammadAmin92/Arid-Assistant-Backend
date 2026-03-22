from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

# User Models
class UserSignup(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: Optional[str] = "user"  # Added role

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Chat Models
class ChatMessage(BaseModel):
    message: str
    user_id: Optional[int] = None
    conversation_id: Optional[int] = None

class ChatResponse(BaseModel):
    response: str
    timestamp: datetime
    conversation_id: int

class ConversationCreate(BaseModel):
    user_id: int
    title: Optional[str] = "New Chat"

class ConversationResponse(BaseModel):
    id: int
    user_id: int
    title: str
    created_at: datetime
    updated_at: datetime
    last_message: Optional[str] = None

class MessageResponse(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime

# Response Models
class SuccessResponse(BaseModel):
    success: bool
    message: Optional[str] = None

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None