import datetime
from decimal import Decimal
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from ..database import get_db
from .. import schemas, auth, models, crud

router = APIRouter(prefix="/api/reports", tags=["Reports & Analytics"])


@router.get("/summary", response_model=schemas.ReportSummary)
def get_library_summary_report(
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian),
):
    # Total books
    total_books = db.query(func.sum(models.Book.copies)).scalar() or 0

    # Active borrow records
    borrowed_books = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.status == "borrowed")
        .count()
    )

    # Overdue borrow records
    today = datetime.date.today()
    overdue_books = (
        db.query(models.BorrowRecord)
        .filter(
            models.BorrowRecord.status == "borrowed",
            models.BorrowRecord.due_date < today,
        )
        .count()
    )

    # Total users
    total_users = db.query(models.User).count()

    # Let's fetch all records to calculate accumulated fine details
    # We could calculate directly in database, but dynamic fines for active loans need the helper
    all_borrow_records = db.query(models.BorrowRecord).all()

    total_fines = Decimal("0.00")
    unpaid_fines = Decimal("0.00")

    for r in all_borrow_records:
        fine = crud.calculate_accrued_fine(r)
        total_fines += fine
        if not r.fine_paid and fine > 0:
            unpaid_fines += fine

    return {
        "total_books": total_books,
        "borrowed_books": borrowed_books,
        "overdue_books": overdue_books,
        "total_users": total_users,
        "total_fines": total_fines,
        "unpaid_fines": unpaid_fines,
    }
