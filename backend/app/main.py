from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from .database import engine, Base, SessionLocal
from .routers import auth, books, borrow, reports
from . import models

# Create database tables if they don't exist (SQLite or empty Postgres schema)
Base.metadata.create_all(bind=engine)

# Seeding Logic: Setup default users and books if they do not exist
db = SessionLocal()
try:
    # 1. Seed Users
    # Check if librarian exists
    librarian = (
        db.query(models.User)
        .filter(models.User.email == "librarian@library.com")
        .first()
    )
    if not librarian:
        # pwd = lib123
        lib_user = models.User(
            id="a5c71c4c-4e89-4e78-8313-8d697858c2c8",
            email="librarian@library.com",
            username="librarian",
            hashed_password="$2b$12$XupI/47De59nvI/dEu6FDOXdf.JqElEPdMotYZAj1pc3PyYkTNAS6",
            full_name="System Librarian",
            phone="1234567890",
            role="librarian",
            verified=True,
        )
        db.add(lib_user)

    # Check if member exists
    member = (
        db.query(models.User).filter(models.User.email == "member@library.com").first()
    )
    if not member:
        # pwd = mem123
        mem_user = models.User(
            id="b8d14d2e-5a78-4c8d-b0a8-b64931a7c8b0",
            email="member@library.com",
            username="member",
            hashed_password="$2b$12$zlRuLNRz7JQYvrFMbKs2Lusih0j2fuzCnLLGJtiyCldu//1iTDWAK",
            full_name="Aditi Sharma",
            phone="9876543210",
            role="customer",
            verified=True,
        )
        db.add(mem_user)

    # Check if second member exists
    member2 = (
        db.query(models.User).filter(models.User.email == "rahul@library.com").first()
    )
    if not member2:
        # pwd = mem123
        mem_user2 = models.User(
            id="b8d14d2e-5a78-4c8d-b0a8-b64931a7c8b1",
            email="rahul@library.com",
            username="rahul",
            hashed_password="$2b$12$zlRuLNRz7JQYvrFMbKs2Lusih0j2fuzCnLLGJtiyCldu//1iTDWAK",
            full_name="Rahul Verma",
            phone="9876543211",
            role="customer",
            verified=True,
        )
        db.add(mem_user2)

    # 2. Seed Books
    if db.query(models.Book).count() == 0:
        books_seed = [
            models.Book(
                id="b3a987d6-7c98-4c02-9f38-6b8374d92a01",
                title="The Alchemist",
                author="Paulo Coelho",
                subject="Fiction",
                copies=4,
                available_copies=4,
            ),
            models.Book(
                id="b3a987d6-7c98-4c02-9f38-6b8374d92a02",
                title="Clean Code",
                author="Robert C. Martin",
                subject="Technology",
                copies=2,
                available_copies=2,
            ),
            models.Book(
                id="b3a987d6-7c98-4c02-9f38-6b8374d92a03",
                title="Sapiens",
                author="Yuval Noah Harari",
                subject="History",
                copies=1,
                available_copies=0,
            ),
            models.Book(
                id="b3a987d6-7c98-4c02-9f38-6b8374d92a04",
                title="Introduction to Algorithms",
                author="Cormen et al.",
                subject="Computer Science",
                copies=3,
                available_copies=3,
            ),
        ]
        db.add_all(books_seed)

        # Add a default borrow record to match the screenshot state
        import datetime

        borrow_seed = models.BorrowRecord(
            id="c7e8a9f0-1b2c-3d4e-5f6a-7b8c9d0e1f2a",
            book_id="b3a987d6-7c98-4c02-9f38-6b8374d92a03",  # Sapiens
            user_id="b8d14d2e-5a78-4c8d-b0a8-b64931a7c8b0",  # Aditi Sharma
            borrow_date=datetime.date.today() - datetime.timedelta(days=19),
            due_date=datetime.date.today() - datetime.timedelta(days=5),
            status="borrowed",
            fine_amount=0.00,
            fine_paid=False,
        )
        db.add(borrow_seed)

        # Add returned record for Rahul Verma
        returned_seed = models.BorrowRecord(
            id="c7e8a9f0-1b2c-3d4e-5f6a-7b8c9d0e1f2b",
            book_id="b3a987d6-7c98-4c02-9f38-6b8374d92a01",  # The Alchemist
            user_id="b8d14d2e-5a78-4c8d-b0a8-b64931a7c8b1",  # Rahul Verma
            borrow_date=datetime.date.today() - datetime.timedelta(days=30),
            due_date=datetime.date.today() - datetime.timedelta(days=16),
            return_date=datetime.date.today() - datetime.timedelta(days=23),
            status="returned",
            fine_amount=0.00,
            fine_paid=True,
        )
        db.add(returned_seed)

    db.commit()
except Exception as e:
    db.rollback()
    print(f"Error seeding database: {e}")
finally:
    db.close()

# Initialize FastAPI App
app = FastAPI(
    title="Library Management System API",
    description="Backend API supporting authentication, catalogs, and checkouts.",
    version="1.0.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Routers
app.include_router(auth.router)
app.include_router(books.router)
app.include_router(borrow.router)
app.include_router(reports.router)

# Mount frontend static directory
frontend_dir = Path(__file__).resolve().parent.parent.parent / "frontend"
if frontend_dir.exists():
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
else:
    print(
        f"Warning: frontend directory '{frontend_dir}' was not found. Static files won't be served."
    )
