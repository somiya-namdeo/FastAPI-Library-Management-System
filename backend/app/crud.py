import datetime
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import or_

from . import models, schemas, auth
from .config import settings


# ==========================================
# USER OPERATIONS
# ==========================================
def get_user(db: Session, user_id: str):
    return db.query(models.User).filter(models.User.id == user_id).first()


def get_user_by_email(db: Session, email: str):
    return db.query(models.User).filter(models.User.email == email).first()


def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    return db.query(models.User).offset(skip).limit(limit).all()


def create_user(db: Session, user: schemas.UserCreate):
    hashed_password = auth.get_password_hash(user.password)
    db_user = models.User(
        email=user.email,
        username=user.username,
        hashed_password=hashed_password,
        full_name=user.full_name,
        phone=user.phone,
        role=user.role,
        verified=True,  # Default to true for easy use; can be toggled by librarian
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def update_user_verification(db: Session, user_id: str, verified: bool):
    db_user = get_user(db, user_id)
    if db_user:
        db_user.verified = verified
        db.commit()
        db.refresh(db_user)
    return db_user


# ==========================================
# BOOK OPERATIONS
# ==========================================
def get_book(db: Session, book_id: str):
    return db.query(models.Book).filter(models.Book.id == book_id).first()


def get_books(db: Session, query: str = None, skip: int = 0, limit: int = 100):
    db_query = db.query(models.Book)
    if query:
        search_filter = or_(
            models.Book.title.ilike(f"%{query}%"),
            models.Book.author.ilike(f"%{query}%"),
            models.Book.subject.ilike(f"%{query}%"),
        )
        db_query = db_query.filter(search_filter)
    return db_query.offset(skip).limit(limit).all()


def create_book(db: Session, book: schemas.BookCreate):
    db_book = models.Book(
        title=book.title,
        author=book.author,
        subject=book.subject,
        copies=book.copies,
        available_copies=book.copies,  # Initial availability = total copies
    )
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


def update_book(db: Session, book_id: str, book_update: schemas.BookUpdate):
    db_book = get_book(db, book_id)
    if not db_book:
        return None

    # Calculate change in total copies to adjust available copies
    update_data = book_update.dict(exclude_unset=True)
    if "copies" in update_data:
        diff = update_data["copies"] - db_book.copies
        new_available = db_book.available_copies + diff
        if new_available < 0:
            raise ValueError(
                "Cannot reduce copies below number of currently borrowed items."
            )
        db_book.available_copies = new_available
        db_book.copies = update_data["copies"]
        del update_data["copies"]

    for key, value in update_data.items():
        setattr(db_book, key, value)

    db.commit()
    db.refresh(db_book)
    return db_book


def delete_book(db: Session, book_id: str):
    db_book = get_book(db, book_id)
    if db_book:
        db.delete(db_book)
        db.commit()
        return True
    return False


# ==========================================
# BORROW RECORD OPERATIONS & LATE FINE CALCULATION
# ==========================================
def calculate_accrued_fine(borrow_record: models.BorrowRecord) -> Decimal:
    """Dynamically calculates fine for overdue items that are borrowed or returned late"""
    if borrow_record.status == "returned":
        # Fine is fixed at return time or already paid
        return borrow_record.fine_amount

    # Still borrowed: check if current date is past due date
    today = datetime.date.today()
    if today > borrow_record.due_date:
        days_overdue = (today - borrow_record.due_date).days
        rate = Decimal(str(settings.FINE_RATE_PER_DAY))
        return Decimal(days_overdue) * rate
    return Decimal("0.00")


def create_borrow_record(db: Session, book_id: str, user_id: str):
    db_book = get_book(db, book_id)
    if not db_book:
        raise ValueError("Book not found")

    if db_book.available_copies <= 0:
        raise ValueError("No copies of this book are currently available for borrowing")

    # Verify user exists
    db_user = get_user(db, user_id)
    if not db_user:
        raise ValueError("User not found")

    # Create borrow record
    borrow_date = datetime.date.today()
    due_date = borrow_date + datetime.timedelta(days=settings.DEFAULT_BORROW_DAYS)

    db_record = models.BorrowRecord(
        book_id=book_id,
        user_id=user_id,
        borrow_date=borrow_date,
        due_date=due_date,
        status="borrowed",
        fine_amount=Decimal("0.00"),
        fine_paid=False,
    )

    # Decrement available copies
    db_book.available_copies -= 1

    db.add(db_record)

    # Auto-resolve any pending reservation for this user & book
    reservation = (
        db.query(models.Reservation)
        .filter(
            models.Reservation.book_id == book_id,
            models.Reservation.user_id == user_id,
            models.Reservation.status == "pending",
        )
        .first()
    )
    if reservation:
        reservation.status = "completed"

    db.commit()
    db.refresh(db_record)
    return db_record


def return_book(db: Session, record_id: str):
    db_record = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.id == record_id)
        .first()
    )
    if not db_record:
        return None
    if db_record.status == "returned":
        return db_record

    # Perform return
    return_date = datetime.date.today()
    db_record.return_date = return_date
    db_record.status = "returned"

    # Increment book availability
    db_book = get_book(db, db_record.book_id)
    if db_book:
        db_book.available_copies = min(db_book.copies, db_book.available_copies + 1)

    # Calculate and store the fine (frozen at return time)
    if return_date > db_record.due_date:
        days_overdue = (return_date - db_record.due_date).days
        rate = Decimal(str(settings.FINE_RATE_PER_DAY))
        db_record.fine_amount = Decimal(days_overdue) * rate

        # Check if they also have a reservation waiting, we notify them or notify system
        # Send a notification to the user about late return and fine
        create_notification(
            db,
            db_record.user_id,
            f"Book '{db_book.title}' returned late by {days_overdue} days. Fine of {db_record.fine_amount} calculated.",
        )
    else:
        db_record.fine_amount = Decimal("0.00")
        db_record.fine_paid = True
        create_notification(
            db, db_record.user_id, f"Book '{db_book.title}' returned successfully."
        )

    # Create notifications for users who reserved this book (if now available)
    if db_book and db_book.available_copies > 0:
        waiting_reservations = (
            db.query(models.Reservation)
            .filter(
                models.Reservation.book_id == db_book.id,
                models.Reservation.status == "pending",
            )
            .order_by(models.Reservation.reserve_date.asc())
            .all()
        )
        for res in waiting_reservations:
            create_notification(
                db,
                res.user_id,
                f"The book '{db_book.title}' you reserved is now available! Please borrow it soon.",
            )

    db.commit()
    db.refresh(db_record)
    return db_record


def pay_fine(db: Session, record_id: str):
    db_record = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.id == record_id)
        .first()
    )
    if db_record:
        # Check if fine is dynamic or saved
        if db_record.status == "borrowed":
            # Can't pay fine for an unreturned book since it's still accumulating
            # But let's freeze and save the fine amount and set as returned, or just raise error
            raise ValueError(
                "Please return the book first before paying the accumulated fine."
            )

        db_record.fine_paid = True
        db_record.fine_amount = Decimal("0.00")  # Reset fine to zero upon payment
        db.commit()
        db.refresh(db_record)
    return db_record


def get_borrow_records(db: Session, user_id: str = None, status: str = None):
    query = db.query(models.BorrowRecord)
    if user_id:
        query = query.filter(models.BorrowRecord.user_id == user_id)
    if status:
        query = query.filter(models.BorrowRecord.status == status)

    records = query.order_by(models.BorrowRecord.created_at.desc()).all()

    # Recalculate dynamic fine amounts for active overdue loans
    for r in records:
        if r.status == "borrowed":
            r.fine_amount = calculate_accrued_fine(r)

    return records


def delete_borrow_record(db: Session, record_id: str):
    db_record = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.id == record_id)
        .first()
    )
    if db_record:
        # If deleted without return, restore book count
        if db_record.status == "borrowed":
            db_book = get_book(db, db_record.book_id)
            if db_book:
                db_book.available_copies = min(
                    db_book.copies, db_book.available_copies + 1
                )
        db.delete(db_record)
        db.commit()
        return True
    return False


# ==========================================
# RESERVATION OPERATIONS
# ==========================================
def create_reservation(db: Session, book_id: str, user_id: str):
    # Check if user already has an active borrow or reservation for this book
    existing_borrow = (
        db.query(models.BorrowRecord)
        .filter(
            models.BorrowRecord.book_id == book_id,
            models.BorrowRecord.user_id == user_id,
            models.BorrowRecord.status == "borrowed",
        )
        .first()
    )
    if existing_borrow:
        raise ValueError("You are currently borrowing this book.")

    existing_res = (
        db.query(models.Reservation)
        .filter(
            models.Reservation.book_id == book_id,
            models.Reservation.user_id == user_id,
            models.Reservation.status == "pending",
        )
        .first()
    )
    if existing_res:
        raise ValueError("You have already reserved this book.")

    db_res = models.Reservation(book_id=book_id, user_id=user_id, status="pending")
    db.add(db_res)
    db.commit()
    db.refresh(db_res)
    return db_res


def get_reservations(db: Session, user_id: str = None):
    query = db.query(models.Reservation)
    if user_id:
        query = query.filter(models.Reservation.user_id == user_id)
    return query.order_by(models.Reservation.created_at.desc()).all()


def cancel_reservation(db: Session, reservation_id: str, user_id: str = None):
    query = db.query(models.Reservation).filter(models.Reservation.id == reservation_id)
    if user_id:
        query = query.filter(models.Reservation.user_id == user_id)

    db_res = query.first()
    if db_res:
        db_res.status = "cancelled"
        db.commit()
        db.refresh(db_res)
        return True
    return False


# ==========================================
# NOTIFICATION OPERATIONS
# ==========================================
def create_notification(db: Session, user_id: str, content: str):
    db_notif = models.Notification(user_id=user_id, content=content, is_read=False)
    db.add(db_notif)
    db.commit()
    db.refresh(db_notif)
    return db_notif


def get_notifications(db: Session, user_id: str, only_unread: bool = True):
    query = db.query(models.Notification).filter(models.Notification.user_id == user_id)
    if only_unread:
        query = query.filter(models.Notification.is_read == False)
    return query.order_by(models.Notification.created_at.desc()).all()


def mark_notification_as_read(db: Session, notification_id: str, user_id: str):
    db_notif = (
        db.query(models.Notification)
        .filter(
            models.Notification.id == notification_id,
            models.Notification.user_id == user_id,
        )
        .first()
    )
    if db_notif:
        db_notif.is_read = True
        db.commit()
        return True
    return False
