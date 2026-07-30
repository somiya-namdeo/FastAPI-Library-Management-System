# Library Management System

> A full-stack Library Management System built with **FastAPI** (Python) backend and a **Vanilla JS/HTML/CSS** frontend. Supports dual database modes — local **SQLite** for instant dev setup or cloud **PostgreSQL (Supabase)** for production.

---

## Table of Contents

- [Features](#-features)
- [Tech Stack](#-tech-stack)
- [Architecture Diagram](#-architecture-diagram)
- [Database Diagram](#-database-diagram)
- [Sequence Diagrams](#-sequence-diagrams)
- [API Reference](#-api-reference)
- [Project Structure](#-project-structure)
- [Getting Started](#-getting-started)
- [Default Credentials](#-default-credentials)
- [Environment Variables](#-environment-variables)
- [Fine Calculation Logic](#-fine-calculation-logic)

---

## Application Screenshots

<details>
<summary><b>Click to expand screenshots</b></summary>

### Authentication
![Librarian Login](screenshots/lib-login.jpg)
![Member Login](screenshots/member-login.jpg)

### Dashboards & Reports
![Librarian Dashboard](screenshots/dashboard.jpg)
![System Reports](screenshots/reports.jpg)

### Catalog & Browsing
![Book Management (Admin)](screenshots/books-lib.jpg)
![Book Browsing (Member)](screenshots/books-member.jpeg)

### Borrowing & Transactions
![Issue & Returns (Admin)](screenshots/lib-borrow-records.jpg)
![Borrow History (Member)](screenshots/member-borrow-records.jpeg)

### Notifications
![Alerts & Fine Notifications](screenshots/alerts-notifications.jpg)

</details>

---

## Features

| Feature | Librarian | Member |
|---|---|---|
| Register / Login (JWT Auth) | ✅ | ✅ |
| Browse & Search Books | ✅ | ✅ |
| Add / Edit / Delete Books | ✅ | ❌ |
| Issue Book to Member | ✅ | ❌ (self only) |
| Return Book | ✅ (any) | ✅ (own) |
| Reserve Book | ✅ | ✅ |
| Cancel Reservation | ✅ (any) | ✅ (own) |
| Pay Fine | ✅ (any) | ✅ (own) |
| View All Borrow Records | ✅ | ❌ (own only) |
| In-App Notifications | ✅ | ✅ |
| Analytics Dashboard | ✅ | ❌ |
| Verify / Suspend Members | ✅ | ❌ |

---

## Tech Stack

### Backend
| Layer | Technology |
|---|---|
| Web Framework | FastAPI 0.100+ |
| ASGI Server | Uvicorn (with `standard` extras) |
| ORM | SQLAlchemy 2.0 |
| Database (Dev) | SQLite (built-in, zero config) |
| Database (Prod) | PostgreSQL via Supabase |
| Auth | JWT (python-jose) + bcrypt |
| Data Validation | Pydantic v2 + email-validator |
| Settings | pydantic-settings + python-dotenv |

### Frontend
| Layer | Technology |
|---|---|
| Structure | HTML5 (semantic markup) |
| Styling | Vanilla CSS (custom design system) |
| Logic | Vanilla JavaScript (ES6+) |
| HTTP Client | `fetch` API |

---

## Architecture Diagram

```mermaid
graph TB
    subgraph Browser["🌐 Browser — Frontend (Vanilla JS)"]
        UI["index.html + style.css + app.js"]
    end

    subgraph FastAPI["⚡ FastAPI Backend (Python)"]
        direction TB
        MW["CORS Middleware"]
        Router_Auth["/api/auth — Auth Router"]
        Router_Books["/api/books — Books Router"]
        Router_Borrow["/api/borrow — Borrow Router"]
        Router_Reserve["/api/reserve — Reservation Router"]
        Router_Notif["/api/notifications — Notifications Router"]
        Router_Reports["/api/reports — Reports Router"]
        AuthModule["auth.py — JWT + bcrypt"]
        CRUD["crud.py — Business Logic"]
        Models["models.py — SQLAlchemy ORM Models"]
        Schemas["schemas.py — Pydantic Schemas"]
    end

    subgraph DB["🗄️ Database Layer"]
        SQLite["SQLite (library.db)\n[Development]"]
        Postgres["PostgreSQL / Supabase\n[Production]"]
    end

    UI -- "HTTP (fetch API)" --> MW
    MW --> Router_Auth & Router_Books & Router_Borrow & Router_Reserve & Router_Notif & Router_Reports
    Router_Auth & Router_Books & Router_Borrow & Router_Reserve & Router_Notif & Router_Reports --> AuthModule
    Router_Auth & Router_Books & Router_Borrow & Router_Reserve & Router_Notif & Router_Reports --> CRUD
    CRUD --> Models --> Schemas
    Models --> SQLite
    Models --> Postgres
    FastAPI -- "Serves static files" --> UI
```

---

## Database Diagram

```mermaid
erDiagram
    USERS {
        UUID id PK
        TEXT email UK
        TEXT username UK
        TEXT hashed_password
        TEXT full_name
        TEXT phone
        TEXT role
        BOOLEAN verified
        TIMESTAMP created_at
    }

    BOOKS {
        UUID id PK
        TEXT title
        TEXT author
        TEXT subject
        INTEGER copies
        INTEGER available_copies
        TIMESTAMP created_at
    }

    BORROW_RECORDS {
        UUID id PK
        UUID book_id FK
        UUID user_id FK
        DATE borrow_date
        DATE due_date
        DATE return_date
        TEXT status
        NUMERIC fine_amount
        BOOLEAN fine_paid
        TIMESTAMP created_at
    }

    RESERVATIONS {
        UUID id PK
        UUID book_id FK
        UUID user_id FK
        DATE reserve_date
        TEXT status
        TIMESTAMP created_at
    }

    NOTIFICATIONS {
        UUID id PK
        UUID user_id FK
        TEXT content
        BOOLEAN is_read
        TIMESTAMP created_at
    }

    USERS ||--o{ BORROW_RECORDS : "borrows"
    BOOKS  ||--o{ BORROW_RECORDS : "is borrowed by"
    USERS ||--o{ RESERVATIONS   : "reserves"
    BOOKS  ||--o{ RESERVATIONS  : "is reserved by"
    USERS ||--o{ NOTIFICATIONS  : "receives"
```

### Status Enumerations

| Table | Column | Allowed Values |
|---|---|---|
| `users` | `role` | `librarian`, `customer` |
| `borrow_records` | `status` | `borrowed`, `returned` |
| `reservations` | `status` | `pending`, `completed`, `cancelled` |

---

## Sequence Diagrams

### 1. User Login Flow

```mermaid
sequenceDiagram
    actor User
    participant Frontend as "Frontend (JS)"
    participant API as "FastAPI /api/auth/login"
    participant DB as "Database"

    User->>Frontend: Enter username/password & Submit
    Frontend->>API: POST /api/auth/login (OAuth2 form)
    API->>DB: Query user by username or email
    DB-->>API: User record (or null)
    API->>API: bcrypt.checkpw(plain_password, hashed_password)
    alt Invalid credentials
        API-->>Frontend: 401 Unauthorized
        Frontend-->>User: Show error "Incorrect username or password"
    else Account not verified
        API-->>Frontend: 403 Forbidden
        Frontend-->>User: Show error "Account not verified"
    else Valid credentials
        API->>API: Create JWT (sub=username, id=user_id, role=role)
        API-->>Frontend: 200 {access_token, token_type, user}
        Frontend->>Frontend: Store JWT in localStorage
        Frontend-->>User: Redirect to Dashboard
    end
```

---

### 2. Book Checkout (Borrow) Flow

```mermaid
sequenceDiagram
    actor Librarian
    participant Frontend as "Frontend (JS)"
    participant API as "FastAPI /api/borrow"
    participant DB as "Database"

    Librarian->>Frontend: Click "Issue Book" for a member
    Frontend->>API: POST /api/borrow {book_id, user_id} + JWT Header
    API->>API: Decode JWT, verify librarian role
    API->>DB: Get book by book_id
    DB-->>API: Book record
    API->>API: Check available_copies > 0
    alt No copies available
        API-->>Frontend: 400 "No copies available for borrowing"
        Frontend-->>Librarian: Show error toast
    else Copies available
        API->>DB: Create BorrowRecord (status=borrowed, due_date=today+14)
        API->>DB: Decrement book.available_copies by 1
        API->>DB: Auto-complete pending reservation (if any)
        DB-->>API: Created BorrowRecord
        API-->>Frontend: 201 BorrowRecordResponse
        Frontend-->>Librarian: Show success "Book issued successfully"
    end
```

---

### 3. Book Return & Fine Calculation Flow

```mermaid
sequenceDiagram
    actor Member
    participant Frontend as "Frontend (JS)"
    participant API as "FastAPI /api/borrow/{id}/return"
    participant DB as "Database"

    Member->>Frontend: Click "Return Book"
    Frontend->>API: POST /api/borrow/{record_id}/return + JWT Header
    API->>API: Decode JWT, verify ownership (or librarian)
    API->>DB: Get BorrowRecord by record_id
    DB-->>API: BorrowRecord
    API->>API: Set return_date = today, status = "returned"
    API->>API: Calculate fine: if today > due_date → (days_overdue × FINE_RATE_PER_DAY)
    alt Book returned late
        API->>DB: Save fine_amount, fine_paid = false
        API->>DB: Create Notification "Returned late, fine = ₹X"
    else Book returned on time
        API->>DB: fine_amount = 0, fine_paid = true
        API->>DB: Create Notification "Returned successfully"
    end
    API->>DB: Increment book.available_copies by 1
    API->>DB: Notify users with pending reservations (if now available)
    DB-->>API: Updated BorrowRecord
    API-->>Frontend: 200 BorrowRecordResponse
    Frontend-->>Member: Show return confirmation & fine info
```

---

### 4. Book Reservation Flow

```mermaid
sequenceDiagram
    actor Member
    participant Frontend as "Frontend (JS)"
    participant API as "FastAPI /api/reserve"
    participant DB as "Database"

    Member->>Frontend: Click "Reserve" on an unavailable book
    Frontend->>API: POST /api/reserve {book_id} + JWT Header
    API->>API: Decode JWT, get current_user
    API->>DB: Check for existing active borrow by user for this book
    alt Already borrowing
        API-->>Frontend: 400 "You are currently borrowing this book"
        Frontend-->>Member: Show error
    else Check for existing reservation
        API->>DB: Query pending reservation by same user & book
        alt Already reserved
            API-->>Frontend: 400 "You have already reserved this book"
            Frontend-->>Member: Show error
        else
            API->>DB: Create Reservation (status=pending)
            DB-->>API: Reservation record
            API-->>Frontend: 201 ReservationResponse
            Frontend-->>Member: Show "Reservation placed successfully"
        end
    end
```

---

### 5. Notification Flow (After Book Return)

```mermaid
sequenceDiagram
    participant CRUD as "crud.return_book()"
    participant DB as "Database"

    CRUD->>DB: Fetch all pending reservations for returned book
    loop For each pending reservation
        DB-->>CRUD: Reservation with user_id
        CRUD->>DB: INSERT Notification for user_id<br/>"Book '{title}' is now available!"
    end
    CRUD->>DB: Also notify the returning user<br/>(late fine OR success message)
    Note over DB: Notifications stored with is_read=false<br/>Frontend polls /api/notifications
```

---

## API Reference

### Authentication — `/api/auth`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/auth/register` | None | Register a new user |
| `POST` | `/api/auth/login` | None | Login, receive JWT token |
| `GET` | `/api/auth/me` | Any | Get current user profile |
| `GET` | `/api/auth/users` | Librarian | List all users |
| `POST` | `/api/auth/users/{id}/verify` | Librarian | Toggle user verification |

### Books — `/api/books`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/books` | None | List/search all books |
| `GET` | `/api/books/{id}` | None | Get single book |
| `POST` | `/api/books` | Librarian | Add a new book |
| `PUT` | `/api/books/{id}` | Librarian | Update a book |
| `DELETE` | `/api/books/{id}` | Librarian | Delete a book |

### Borrowing — `/api/borrow`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/borrow` | Any | Checkout (borrow) a book |
| `POST` | `/api/borrow/{id}/return` | Any | Return a borrowed book |
| `POST` | `/api/borrow/{id}/pay-fine` | Any | Pay overdue fine |
| `GET` | `/api/borrow/records` | Any | List borrow records |
| `DELETE` | `/api/borrow/records/{id}` | Librarian | Delete a borrow record |

### Reservations — `/api/reserve`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/reserve` | Any | Reserve a book |
| `GET` | `/api/reserve` | Any | List reservations |
| `POST` | `/api/reserve/{id}/cancel` | Any | Cancel a reservation |

### Notifications — `/api/notifications`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/notifications` | Any | Get user notifications |
| `POST` | `/api/notifications/{id}/read` | Any | Mark notification as read |

### Reports — `/api/reports`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/reports/summary` | Librarian | Library analytics summary |

---

## Project Structure

```
library management system/
├── .env                          # Local environment variables (git-ignored)
├── .gitignore
├── requirements.txt              # Python dependencies
│
├── backend/
│   ├── .env.example              # Environment variable template
│   ├── library.db                # SQLite database (auto-created in dev mode)
│   └── app/
│       ├── __init__.py
│       ├── main.py               # FastAPI app entry point, seeding, middleware
│       ├── config.py             # Settings via pydantic-settings
│       ├── database.py           # SQLAlchemy engine & session factory
│       ├── models.py             # ORM models (User, Book, BorrowRecord, …)
│       ├── schemas.py            # Pydantic request/response schemas
│       ├── crud.py               # All database operations & business logic
│       ├── auth.py               # JWT creation, bcrypt verification, dependencies
│       └── routers/
│           ├── __init__.py
│           ├── auth.py           # /api/auth endpoints
│           ├── books.py          # /api/books endpoints
│           ├── borrow.py         # /api/borrow, /api/reserve, /api/notifications
│           └── reports.py        # /api/reports endpoints
│
└── frontend/
    ├── index.html                # Single-page application shell
    ├── style.css                 # All styles (dark theme, responsive)
    └── app.js                    # Full SPA logic (auth, books, borrow, UI)
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- `pip` (Python package manager)

### Option A — Quick Start (SQLite, Zero Config)

```bash
# 1. Clone or download the project
cd "library management system"

# 2. Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server (SQLite mode — no .env needed)
cd backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open your browser at **http://127.0.0.1:8000**

> Or simply double-click **`run_server.bat`** (Windows) / **`run_server.ps1`** (PowerShell).

---

### Option B — Supabase / PostgreSQL (Production)

1. Create a free project at [supabase.com](https://supabase.com)
2. Run the SQL in `supabase_schema.sql` in the **Supabase SQL Editor**
3. Copy your **PostgreSQL connection URI** from `Project Settings → Database → URI`
4. Create a `.env` file at the project root:

```env
DATABASE_URL=postgresql://postgres.xxxx:yourpassword@aws-0-us-east-1.pooler.supabase.com:5432/postgres
JWT_SECRET_KEY=your-very-secret-key-here
FINE_RATE_PER_DAY=10.00
DEFAULT_BORROW_DAYS=14
```

5. Run the server as in Option A — it will auto-detect PostgreSQL.

> See `supabase_setup_tutorial.md` for a detailed step-by-step guide.

---

## Default Credentials

The server auto-seeds these accounts on first startup:

| Role | Email | Username | Password |
|---|---|---|---|
| **Librarian** | librarian@library.com | librarian | `lib123` |
| **Member** | member@library.com | member | `mem123` |
| **Member** | rahul@library.com | rahul | `mem123` |

> Change default passwords in production.

---

## Environment Variables

All configuration is in `.env` (or `backend/.env`). A full template is at [`backend/.env.example`](backend/.env.example).

| Variable | Default | Description |
|---|---|---|
| `PORT` | `8000` | Uvicorn listen port |
| `HOST` | `127.0.0.1` | Uvicorn listen host |
| `DATABASE_URL` | *(empty)* | PostgreSQL URI — leave blank to use SQLite |
| `JWT_SECRET_KEY` | *(see .env.example)* | Secret for signing JWT tokens |
| `JWT_ALGORITHM` | `HS256` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `60` | JWT lifetime in minutes |
| `FINE_RATE_PER_DAY` | `10.00` | Late return fine per day (in local currency) |
| `DEFAULT_BORROW_DAYS` | `14` | Loan period in days |

---

## Fine Calculation Logic

Fines are **dynamically calculated** while a book is still borrowed, and **frozen at return time**.

```
Fine = max(0, days_overdue) × FINE_RATE_PER_DAY

where days_overdue = return_date (or today) − due_date
```

**Rules:**
- Fine accrues daily after the `due_date` passes
- Fine is **₹0** if book is returned on or before `due_date`
- Fine amount is locked (`fine_amount` column) when the book is returned
- Members must **return the book first** before paying the fine
- After payment, `fine_amount` resets to `0.00` and `fine_paid` becomes `true`

---

## Security Notes

- Passwords are hashed using **bcrypt** (cost factor 12) — never stored in plain text
- All protected endpoints require a valid **Bearer JWT** in the `Authorization` header
- The JWT payload includes `sub` (username), `id` (user UUID), `role`, and `exp` (expiry)
- Role-based access control enforced at the router level via FastAPI dependencies
- `verified` flag allows librarians to suspend/re-activate member accounts

---

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -m "feat: add my feature"`
4. Push and open a Pull Request

---

## License

This project is provided for educational purposes. Feel free to use and adapt it.
