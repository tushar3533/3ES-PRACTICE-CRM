from pydantic import BaseModel, Field, ConfigDict
from typing import Optional

class ClientCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    tradingName: Optional[str] = None
    entityType: str = "Limited company"
    companyNumber: Optional[str] = None
    yearEnd: Optional[str] = None
    manager: Optional[str] = None
    office: Optional[str] = None
    sector: Optional[str] = None
    risk: str = "Low"
    status: str = "Active"
    email: Optional[str] = None
    phone: Optional[str] = None

class ClientUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    tradingName: Optional[str] = None
    entityType: Optional[str] = None
    companyNumber: Optional[str] = None
    yearEnd: Optional[str] = None
    manager: Optional[str] = None
    office: Optional[str] = None
    sector: Optional[str] = None
    risk: Optional[str] = None
    status: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None

class ClientOut(BaseModel):
    id: str
    name: str
    tradingName: str
    entityType: str
    companyNumber: Optional[str]
    yearEnd: str
    manager: str
    office: str
    sector: str
    risk: str
    status: str
    email: str
    phone: str
