import datetime
import uuid
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    Date,
    DateTime,
    Numeric,
    ForeignKey,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import relationship
from .database import Base


def generate_uuid():
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(PG_UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    email = Column(String(100), unique=True, index=True, nullable=False)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    role = Column(String(20), nullable=False, default="customer")
    verified = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    borrow_records = relationship(
        "BorrowRecord", back_populates="user", cascade="all, delete-orphan"
    )
    reservations = relationship(
        "Reservation", back_populates="user", cascade="all, delete-orphan"
    )
    notifications = relationship(
        "Notification", back_populates="user", cascade="all, delete-orphan"
    )


class Book(Base):
    __tablename__ = "books"

    id = Column(PG_UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    title = Column(String(255), index=True, nullable=False)
    author = Column(String(255), index=True, nullable=False)
    subject = Column(String(100), index=True, nullable=False)
    copies = Column(Integer, nullable=False, default=1)
    available_copies = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    borrow_records = relationship(
        "BorrowRecord", back_populates="book", cascade="all, delete-orphan"
    )
    reservations = relationship(
        "Reservation", back_populates="book", cascade="all, delete-orphan"
    )


class BorrowRecord(Base):
    __tablename__ = "borrow_records"

    id = Column(PG_UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    book_id = Column(
        PG_UUID(as_uuid=False),
        ForeignKey("books.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = Column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    borrow_date = Column(Date, default=datetime.date.today, nullable=False)
    due_date = Column(Date, nullable=False)
    return_date = Column(Date, nullable=True)
    status = Column(String(20), nullable=False, default="borrowed")
    fine_amount = Column(Numeric(10, 2), nullable=False, default=0.00)
    fine_paid = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    book = relationship("Book", back_populates="borrow_records")
    user = relationship("User", back_populates="borrow_records")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(PG_UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    book_id = Column(
        PG_UUID(as_uuid=False),
        ForeignKey("books.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id = Column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    reserve_date = Column(Date, default=datetime.date.today, nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    book = relationship("Book", back_populates="reservations")
    user = relationship("User", back_populates="reservations")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(PG_UUID(as_uuid=False), primary_key=True, default=generate_uuid)
    user_id = Column(
        PG_UUID(as_uuid=False),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    content = Column(String(500), nullable=False)
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="notifications")
