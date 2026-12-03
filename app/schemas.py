from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator

class NameInput(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    @field_validator('name')
    @classmethod
    def clean(cls, v):
        if not v.strip(): raise ValueError('名称不能为空')
        return v.strip()

class TitleInput(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    @field_validator('title')
    @classmethod
    def clean(cls, v):
        if not v.strip(): raise ValueError('标题不能为空')
        return v.strip()

class SendInput(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    @field_validator('content')
    @classmethod
    def clean(cls, v):
        if not v.strip(): raise ValueError('消息不能为空')
        return v.strip()

class UserOut(NameInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime

class ConversationOut(TitleInput):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    conversation_id: int
    role: str
    content: str
    created_at: datetime

class StatsOut(BaseModel):
    conversations: int
    messages: int
    cache: str

class ChatOut(BaseModel):
    messages: list[MessageOut]

class HealthOut(BaseModel):
    database: str
    redis: str
    llm_configured: bool
