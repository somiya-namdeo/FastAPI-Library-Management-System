from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional
import datetime
from decimal import Decimal

# USER SCHEMAS


class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str
    phone: Optional[str] = None
    role: str = "customer"


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    verified: Optional[bool] = None


class UserResponse(UserBase):
    id: str
    verified: bool
    created_at: datetime.datetime

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


class UserMinResponse(BaseModel):
    id: str
    username: str
    full_name: str
    email: str

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


# ==========================================
# AUTH SCHEMAS
# ==========================================
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse


class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[str] = None
    role: Optional[str] = None


# ==========================================
# BOOK SCHEMAS
# ==========================================
class BookBase(BaseModel):
    title: str
    author: str
    subject: str
    copies: int = Field(default=1, ge=0)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    title: Optional[str] = None
    author: Optional[str] = None
    subject: Optional[str] = None
    copies: Optional[int] = Field(default=None, ge=0)


class BookResponse(BookBase):
    id: str
    available_copies: int
    created_at: datetime.datetime

    @field_validator("id", mode="before")
    @classmethod
    def coerce_id_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


# ==========================================
# BORROW RECORD SCHEMAS
# ==========================================
class BorrowRecordCreate(BaseModel):
    book_id: str
    user_id: Optional[str] = (
        None  # Optional for librarians specifying a user, defaults to logged-in user for customers
    )


class BorrowRecordResponse(BaseModel):
    id: str
    book_id: str
    book: BookResponse
    user_id: str
    user: UserMinResponse
    borrow_date: datetime.date
    due_date: datetime.date
    return_date: Optional[datetime.date] = None
    status: str
    fine_amount: Decimal
    fine_paid: bool
    created_at: datetime.datetime

    @field_validator("id", "book_id", "user_id", mode="before")
    @classmethod
    def coerce_ids_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


# ==========================================
# RESERVATION SCHEMAS
# ==========================================
class ReservationCreate(BaseModel):
    book_id: str


class ReservationResponse(BaseModel):
    id: str
    book_id: str
    book: BookResponse
    user_id: str
    user: UserMinResponse
    reserve_date: datetime.date
    status: str
    created_at: datetime.datetime

    @field_validator("id", "book_id", "user_id", mode="before")
    @classmethod
    def coerce_ids_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


# ==========================================
# NOTIFICATION SCHEMAS
# ==========================================
class NotificationResponse(BaseModel):
    id: str
    user_id: str
    content: str
    is_read: bool
    created_at: datetime.datetime

    @field_validator("id", "user_id", mode="before")
    @classmethod
    def coerce_ids_to_str(cls, v):
        return str(v)

    class Config:
        from_attributes = True


# ==========================================
# REPORT SCHEMAS
# ==========================================
class ReportSummary(BaseModel):
    total_books: int
    borrowed_books: int
    overdue_books: int
    total_users: int
    total_fines: Decimal
    unpaid_fines: Decimal
