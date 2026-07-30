from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from ..database import get_db
from .. import schemas, crud, auth, models

router = APIRouter(prefix="/api/books", tags=["Books"])


@router.get("", response_model=List[schemas.BookResponse])
def read_books(
    query: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    return crud.get_books(db, query=query, skip=skip, limit=limit)


@router.get("/{book_id}", response_model=schemas.BookResponse)
def read_book(book_id: str, db: Session = Depends(get_db)):
    book = crud.get_book(db, book_id=book_id)
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post(
    "", response_model=schemas.BookResponse, status_code=status.HTTP_201_CREATED
)
def create_new_book(
    book: schemas.BookCreate,
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian),
):
    return crud.create_book(db=db, book=book)


@router.put("/{book_id}", response_model=schemas.BookResponse)
def update_existing_book(
    book_id: str,
    book_update: schemas.BookUpdate,
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian),
):
    try:
        updated = crud.update_book(db=db, book_id=book_id, book_update=book_update)
        if not updated:
            raise HTTPException(status_code=404, detail="Book not found")
        return updated
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_existing_book(
    book_id: str,
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian),
):
    success = crud.delete_book(db=db, book_id=book_id)
    if not success:
        raise HTTPException(status_code=404, detail="Book not found")
    return
