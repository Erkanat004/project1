from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class UserBase(BaseModel):
    telegram_id: str
    role: Optional[str] = "client"

class UserCreate(UserBase):
    pass

class User(UserBase):
    id: int
    created_at: datetime
    class Config:
        orm_mode = True

class ReportBase(BaseModel):
    latitude: float
    longitude: float
    description: Optional[str] = None
    report_type: str
    photo_url: str

class ReportCreate(ReportBase):
    pass

class Report(ReportBase):
    id: int
    user_id: int
    status: str
    created_at: datetime
    confirmed_at: Optional[datetime]
    class Config:
        orm_mode = True
