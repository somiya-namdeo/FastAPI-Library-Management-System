from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import List

from ..database import get_db
from .. import schemas, crud, auth, models

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=schemas.UserResponse, status_code=status.HTTP_201_CREATED)
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    # Check if email exists
    db_user_email = crud.get_user_by_email(db, email=user.email)
    if db_user_email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    # Check if username exists
    db_user_uname = crud.get_user_by_username(db, username=user.username)
    if db_user_uname:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already taken"
        )
    
    # First user registered is automatically a librarian for convenience!
    # Otherwise, check role or default to customer
    existing_users = crud.get_users(db, limit=1)
    if len(existing_users) == 0:
        user.role = "librarian"
        
    return crud.create_user(db=db, user=user)

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # Authenticate by username or email
    user = crud.get_user_by_username(db, username=form_data.username)
    if not user:
        user = crud.get_user_by_email(db, email=form_data.username)
        
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    if not user.verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is not verified by a librarian."
        )

    access_token = auth.create_access_token(
        data={"sub": user.username, "id": user.id, "role": user.role}
    )
    return {"access_token": access_token, "token_type": "bearer", "user": user}

@router.get("/me", response_model=schemas.UserResponse)
def get_me(current_user: models.User = Depends(auth.get_current_user)):
    return current_user

@router.get("/users", response_model=List[schemas.UserResponse])
def get_users_list(
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian)
):
    return crud.get_users(db)

@router.post("/users/{user_id}/verify", response_model=schemas.UserResponse)
def verify_user(
    user_id: str,
    verified: bool,
    db: Session = Depends(get_db),
    current_librarian: models.User = Depends(auth.get_current_active_librarian)
):
    user = crud.update_user_verification(db, user_id, verified)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
