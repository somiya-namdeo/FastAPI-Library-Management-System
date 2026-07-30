from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from .. import schemas, crud, auth, models

router = APIRouter(prefix="", tags=["Borrowing & Reservations"])


# ==========================================
# BORROW RECORDS ENDPOINTS
# ==========================================
@router.post(
    "/api/borrow",
    response_model=schemas.BorrowRecordResponse,
    status_code=status.HTTP_201_CREATED,
)
def checkout_book(
    record: schemas.BorrowRecordCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Set user_id depending on permissions
    target_user_id = current_user.id

    if record.user_id and record.user_id != current_user.id:
        # Only librarian can issue a book on behalf of another user
        if current_user.role != "librarian":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only librarians can checkout books on behalf of other members.",
            )
        target_user_id = record.user_id

    try:
        return crud.create_borrow_record(
            db=db, book_id=record.book_id, user_id=target_user_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.post(
    "/api/borrow/{record_id}/return", response_model=schemas.BorrowRecordResponse
)
def return_borrowed_book(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Retrieve record to verify ownership
    db_record = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.id == record_id)
        .first()
    )
    if not db_record:
        raise HTTPException(status_code=404, detail="Borrow record not found")

    # Standard users can return their own book, librarians can return any book
    if db_record.user_id != current_user.id and current_user.role != "librarian":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to return this book.",
        )

    returned_record = crud.return_book(db=db, record_id=record_id)
    return returned_record


@router.post(
    "/api/borrow/{record_id}/pay-fine", response_model=schemas.BorrowRecordResponse
)
def clear_book_fine(
    record_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    db_record = (
        db.query(models.BorrowRecord)
        .filter(models.BorrowRecord.id == record_id)
        .first()
    )
    if not db_record:
        raise HTTPException(status_code=404, detail="Borrow record not found")

    # Member can pay their own fine, Librarian can clear any fine
    if db_record.user_id != current_user.id and current_user.role != "librarian":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to pay this fine.",
        )

    try:
        return crud.pay_fine(db=db, record_id=record_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/api/borrow/records", response_model=List[schemas.BorrowRecordResponse])
def read_borrow_records(
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Customer can only view their own borrow records
    if current_user.role == "customer":
        return crud.get_borrow_records(db, user_id=current_user.id, status=status)

    # Librarian can view all records
    return crud.get_borrow_records(db, status=status)


@router.delete(
    "/api/borrow/records/{record_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_borrow_record_entry(
    record_id: str,
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian),
):
    success = crud.delete_borrow_record(db, record_id)
    if not success:
        raise HTTPException(status_code=404, detail="Borrow record not found")
    return


# ==========================================
# RESERVATION ENDPOINTS
# ==========================================
@router.post(
    "/api/reserve",
    response_model=schemas.ReservationResponse,
    status_code=status.HTTP_201_CREATED,
)
def reserve_a_book(
    reservation: schemas.ReservationCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    try:
        return crud.create_reservation(
            db=db, book_id=reservation.book_id, user_id=current_user.id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/api/reserve", response_model=List[schemas.ReservationResponse])
def read_reservations(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    if current_user.role == "customer":
        return crud.get_reservations(db, user_id=current_user.id)
    return crud.get_reservations(db)


@router.post("/api/reserve/{reservation_id}/cancel", status_code=status.HTTP_200_OK)
def cancel_book_reservation(
    reservation_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    # Customer can only cancel their own, librarian can cancel any
    user_id_filter = current_user.id if current_user.role == "customer" else None
    success = crud.cancel_reservation(db, reservation_id, user_id=user_id_filter)
    if not success:
        raise HTTPException(
            status_code=404, detail="Reservation not found or cannot be cancelled"
        )
    return {"message": "Reservation cancelled successfully"}


# ==========================================
# NOTIFICATIONS ENDPOINTS
# ==========================================
@router.get("/api/notifications", response_model=List[schemas.NotificationResponse])
def get_user_notifications(
    only_unread: bool = True,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    return crud.get_notifications(db, user_id=current_user.id, only_unread=only_unread)


@router.post("/api/notifications/{notification_id}/read")
def mark_user_notification_read(
    notification_id: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(auth.get_current_user),
):
    success = crud.mark_notification_as_read(
        db, notification_id, user_id=current_user.id
    )
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"message": "Notification marked as read"}
