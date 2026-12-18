# Aurelia Grand Hotel — Pure-Python Full-Stack Hotel Management & Reservation System

![Aurelia Grand Hotel Banner](PROJECT_DOCUMENTATION/ASSETS/images/project_banner.png)

> **Documentation Package:** Complete academic report ([PDF](PROJECT_DOCUMENTATION/PROJECT_REPORT/Complete_Project_Report.pdf), [DOCX](PROJECT_DOCUMENTATION/SOURCE_DOCUMENTS/Complete_Project_Report.docx)), presentation deck ([PPTX](PROJECT_DOCUMENTATION/PRESENTATION/Project_Presentation.pptx)), diagrams, and live application screenshots are organized inside [`PROJECT_DOCUMENTATION/`](PROJECT_DOCUMENTATION/INDEX.md).

---

## 1. Project Overview

**Aurelia Grand Hotel** is a production-structured, **100% pure-Python** hotel booking, fine-dining, billing, and operational analytics platform. Built with **NiceGUI 4.2** for the reactive web user interface, **FastAPI** for typed REST API endpoints and Swagger OpenAPI documentation, **Pydantic v2** for strict schema validation, and **SQLite** (in WAL mode with foreign keys enabled) for transactional persistence, the platform unifies both frontend and backend inside a clean layered Python architecture with zero separate HTML, CSS, or JavaScript source files.

---

## 2. Abstract

Hospitality operations require coordinated workflows across room inventory checking, conflict-free reservation allocation, in-room/restaurant order tracking, itemized taxation, payment settlement, and management reporting. Early iterations of this project relied on a terminal-based CLI script (`test.py`) and an in-memory Flask prototype backed by parallel global Python lists (`data = {'name': [], ...}`), lacking persistence, date-conflict detection, itemized dining history, input validation, and automated tests.

This upgraded system re-engineers the entire stack into pure Python using clean separation of concerns (`domain`, `data`, `infrastructure`, `services`, `api`, and `ui` packages). Forty physical rooms across four tiers (`301–320` and `401–420`) and a 46-item restaurant catalog across seven culinary categories are managed through atomic SQLite transactions (`BEGIN IMMEDIATE`), Pydantic v2 validators, a 12% GST folio calculator, downloadable plain-text invoices, and a six-tab NiceGUI dashboard. Quality is verified through a 10-test `pytest` suite covering business services, HTTP endpoints, and simulated NiceGUI user interactions.

---

## 3. Introduction

Modern software engineering portfolios and academic hospitality systems benefit greatly from demonstrating clean architecture rather than ad-hoc scripting. In many small hotel management demos, business logic, SQL queries, and presentation templates are tightly coupled, making changes fragile and automated testing difficult.

Aurelia Grand Hotel addresses this challenge by exposing a single pure-Python business service (`HotelService`) to both an interactive NiceGUI web interface (`/` with 6 tabs) and a RESTful FastAPI service (`/api/*` with automatic Swagger UI at `/docs`). Every layer communicates through strongly typed enums (`StrEnum`), immutable frozen dataclasses, and Pydantic v2 DTOs.

---

## 4. Problem Statement

Traditional or prototype hotel management implementations frequently suffer from:
1. **Volatile In-Memory State:** Data stored in Python lists is lost on every server restart.
2. **Double-Booking Risk:** Random room number assignment without checking overlapping reservation dates permits multiple guests to be assigned the same room simultaneously.
3. **Opaque Dining Charges:** Accumulating a single integer restaurant total (`rc`) loses dish names, unit prices, and quantities, preventing itemized invoices.
4. **Weak Input Validation:** Missing phone normalization, weak date parsing, and unvalidated room capacities allow corrupt booking records.
5. **Stack Fragmentation & Untested Code:** Maintaining separate HTML/CSS/JS boilerplate alongside unmodularized backend routes without automated unit, API, or UI tests slows iteration.

---

## 5. Project Objectives

- **Pure-Python Full-Stack Delivery:** Build both the reactive web UI and REST backend exclusively in Python.
- **Transactional Data Persistence:** Persist reservations, itemized dining orders, and payment receipts in a normalized SQLite relational schema.
- **Conflict-Free Room Allocation:** Prevent overlapping reservations across all 40 physical rooms using date-window overlap checks inside atomic database transactions.
- **Transparent Itemized Billing:** Track dish-level dining orders, calculate subtotal and 12% Hospitality GST, generate unique payment references (`PAY-YYYYMMDD-XXXXXX`), and export `.txt` invoices.
- **Real-Time Operational Visibility:** Provide interactive ECharts analytics for revenue by room tier, top ordered dishes, and live occupancy percentages.
- **Automated Verification:** Cover service rules, FastAPI routes, and NiceGUI workflows using `pytest`.

---

## 6. Proposed Solution

The solution implements a six-layer pure-Python architecture anchored by `HotelService`:
1. **Domain Layer (`app/domain/`):** Defines `RoomType`, `BookingStatus`, `PaymentMethod`, `MenuCategory`, custom `HotelError` exceptions, and Pydantic v2 validation models (`BookingCreate`, `DiningOrderCreate`, `PaymentRequest`, `BillSummary`, `HotelAnalytics`).
2. **Data & Config Layer (`app/data/`, `app/config.py`):** Stores immutable `RoomSpec` and `MenuItem` catalogs alongside environment-configurable `Settings` (`HOTEL_*`).
3. **Infrastructure Layer (`app/infrastructure/`):** Manages SQLite WAL connections (`DatabaseManager`) and parameterized queries (`HotelRepository`).
4. **Service Layer (`app/services/`):** Enforces room capacity, overlapping stay checks, atomic room allocation, itemized billing, cancellation room release, and demo data seeding.
5. **API Layer (`app/api/`):** Exposes 12 FastAPI endpoints with global exception handlers and `/docs` Swagger documentation.
6. **Pure-Python UI Layer (`app/ui/`):** Renders a 6-tab NiceGUI dashboard sharing `HotelService` directly with zero hand-written frontend asset files.

---

## 7. Existing System

Prior to this transformation, the project evolved through two preliminary stages observed in the repository history:
- **Stage 1 (`test.py`):** A 399-line procedural Python console menu using parallel global lists (`name`, `phno`, `add`, `checkin`, `checkout`, `room`, `price`, `rc`, `p`, `roomno`, `custid`, `day`), recursive function calls, and numeric menu prompts.
- **Stage 2 (`backend/app.py` + `index.html` + `static/style.css` + `static/script.js`):** A Flask wrapper retaining the exact same parallel global lists in memory while adding a hand-coded HTML/CSS/JS frontend with basic REST routes (`/api/rooms-info`, `/api/booking`, `/api/records`, `/api/payment`, `/api/confirm-payment`, `/api/restaurant`).

---

## 8. Limitations of Existing System

| Limitation Area | Legacy Behavior (`test.py` / `backend/app.py`) | Impact |
|---|---|---|
| **Data Persistence** | Global in-memory Python dictionaries/lists | All bookings wiped on restart |
| **Room Assignment** | `random.randrange` loop without date awareness | Could double-book dates or fail on scale |
| **Restaurant Tracking** | Single cumulative integer (`rc`) | No dish names, quantities, or itemized receipts |
| **Billing & Cancellation** | No tax calculation, no cancellation endpoint | Incomplete folio lifecycle |
| **Validation & Typing** | Manual string splitting; no Pydantic or enums | Fragile error handling & runtime bugs |
| **Frontend Stack** | 1,500+ lines across HTML, CSS, and JS | High maintenance; mixed tech stack |
| **Testing** | Manual execution only (`test.py` was a CLI script) | Zero automated regression coverage |

---

## 9. Proposed System

The proposed pure-Python system resolves every limitation by introducing:
- **Normalized SQLite Schema:** 4 foreign-key-constrained tables (`bookings`, `dining_orders`, `dining_order_items`, `payments`).
- **Deterministic Atomic Room Pool:** Rooms `301–310` (Standard Non-AC), `311–320` (Standard AC), `401–410` (3-Bed Non-AC), and `411–420` (3-Bed AC) allocated via `check_in < existing_out AND check_out > existing_in` overlap filtering inside `BEGIN IMMEDIATE`.
- **Unified FastAPI + NiceGUI Runtime:** Single process (`python main.py`) serving both web UI and OpenAPI REST API.
- **Itemized Cart & Folio Lifecycle:** Quantity-based dining orders, automatic 12% GST computation, multi-method payment settlement, unpaid reservation cancellation, and `.txt` invoice download.

---

## 10. Key Features

- **Real-Time Property Pulse & KPI Overview:** Displays occupied rooms out of 40, occupancy percentage, active stays, dining revenue, and gross revenue.
- **Date-Window Suite Availability Checker:** Dynamically counts available rooms per category for any user-selected check-in/check-out window.
- **Validated Reservation Engine:** Normalizes 10–15 digit phone numbers, accepts `YYYY-MM-DD` and `DD/MM/YYYY` dates, enforces `<= 60` night stays and room guest capacities, and displays a live pre-booking price + 12% GST quote.
- **46-Dish Fine Dining System:** Filterable by 7 categories (`Beverages`, `Soups`, `Main Course`, `Roti`, `Rice`, `South Indian`, `Ice Cream`) or text search, with quantity `+`/`-` cart controls and per-stay posted order history.
- **Flexible Guest Folio & Checkout:** Lookup by customer code (`AG-1002`), phone number, active room number, or numeric booking ID; supports Card, UPI, Paytm/PhonePe, and Cash settlement, cancellation dialogs, and `.txt` receipt downloads.
- **Interactive Operational Analytics:** ECharts visualizations of Revenue by Room Category and Top Ordered Restaurant Dishes paired with a searchable, sortable, filterable reservations table.
- **Swagger OpenAPI Explorer:** Built-in interactive API testing console at `/docs`.

![Room Tiers Comparison](PROJECT_DOCUMENTATION/ASSETS/images/room_tiers_comparison.png)

---

## 11. Technologies Used

| Layer | Technology | Version / Specification | Purpose |
|---|---|---|---|
| **Language** | Python | `>= 3.12` (verified on `3.13.14`) | Unified frontend & backend language |
| **Web UI Framework** | NiceGUI | `>= 4.0, < 5.0` (`4.2.0`) | Pure-Python reactive UI components & ECharts |
| **API Framework** | FastAPI | `>= 0.115, < 1.0` (`0.168.1`) | Typed REST routes & OpenAPI `/docs` |
| **Validation & Config** | Pydantic & Pydantic Settings | `2.14.4` / `2.16.4` | DTO validation & `HOTEL_*` environment settings |
| **ASGI Server** | Uvicorn | `>= 0.34, < 1.0` (`0.58.0`) | High-performance async HTTP/WebSocket server |
| **Database** | SQLite (`sqlite3`) | Python standard library (WAL mode) | Zero-config ACID relational persistence |
| **Testing** | pytest & httpx | `9.2.0` / `0.29.0` | Unit, API integration, and NiceGUI UI simulation |

---

## 12. System Requirements

### Hardware Requirements (Minimum / Recommended)
- **Processor:** Dual-core x64/ARM64 CPU (1.8 GHz+)
- **RAM:** 512 MB minimum (2 GB+ recommended for smooth browser rendering)
- **Disk Space:** 150 MB for Python virtual environment, packages, and SQLite database

### Software Requirements
- **Operating System:** Windows 10/11, macOS, or Linux
- **Python Runtime:** Python 3.12 or 3.13+
- **Browser:** Any modern WebSocket-capable browser (Chrome, Edge, Firefox, Safari)

---

## 13. System Architecture

The application enforces strict unidirectional dependencies from presentation/API down to domain and SQLite persistence, ensuring `HotelService` remains completely decoupled from both NiceGUI and FastAPI.

![System Architecture](PROJECT_DOCUMENTATION/ASSETS/diagrams/system_architecture.png)

---

## 14. Project Folder Structure

```text
hotel-booking-system/
├── app/
│   ├── __init__.py
│   ├── config.py                     # Settings class (HOTEL_* environment variables)
│   ├── api/
│   │   ├── __init__.py
│   │   ├── factory.py                # FastAPI factory, lifespan & HotelError handler
│   │   └── routes.py                 # 12 REST API routes (/api/*)
│   ├── data/
│   │   ├── __init__.py
│   │   └── catalog.py                # ROOM_CATALOG (4 tiers) & MENU_CATALOG (46 dishes)
│   ├── domain/
│   │   ├── __init__.py
│   │   ├── enums.py                  # RoomType, BookingStatus, PaymentMethod, MenuCategory
│   │   ├── exceptions.py             # HotelError, ValidationError, NotFoundError, etc.
│   │   └── models.py                 # Pydantic v2 models & computed properties
│   ├── infrastructure/
│   │   ├── __init__.py
│   │   ├── database.py               # DatabaseManager, SQLite schema DDL & WAL pragmas
│   │   └── repository.py             # HotelRepository CRUD & aggregation queries
│   ├── services/
│   │   ├── __init__.py
│   │   └── hotel_service.py          # Core hospitality business logic & analytics
│   └── ui/
│       ├── __init__.py
│       ├── components.py             # Reusable KPI, suite, arrival & badge widgets
│       ├── pages.py                  # HotelDashboardSession (6 interactive tabs)
│       └── theme.py                  # Palette tokens, Google fonts & currency formatter
├── tests/
│   ├── __init__.py
│   ├── conftest.py                   # Isolated temp SQLite & TestClient fixtures
│   ├── test_api.py                   # FastAPI endpoint & mount integration tests
│   ├── test_service.py               # Business rule & persistence unit tests
│   └── test_ui.py                    # NiceGUI user_simulation end-to-end UI tests
├── PROJECT_DOCUMENTATION/            # Complete README, PDF Report, PPTX, DOCX & Assets
├── .gitignore
├── main.py                           # Unified FastAPI + NiceGUI Uvicorn entrypoint
├── pyproject.toml                    # Package metadata & pytest configuration
├── README.md                         # Project documentation
└── requirements.txt                  # Pip dependencies
```

![Module Architecture](PROJECT_DOCUMENTATION/ASSETS/diagrams/module_architecture.png)

---

## 15. Module Description

| Module | File Path | Core Responsibilities |
|---|---|---|
| **Entrypoint** | `main.py` | Configures logging, loads `Settings`, calls `create_fastapi_app()` and `register_ui()`, launches Uvicorn |
| **Configuration** | `app/config.py` | Loads runtime defaults (`app_name`, `currency_symbol="Rs."`, `tax_rate=0.12`, `db_path`, `host`, `port`) via `pydantic-settings` |
| **Domain Enums** | `app/domain/enums.py` | Strongly typed string enums for room tiers, stay statuses, payment channels, and dining categories |
| **Domain Exceptions** | `app/domain/exceptions.py` | Custom exceptions (`404`, `409`, `422`) translated uniformly by FastAPI and NiceGUI notifications |
| **Domain Models** | `app/domain/models.py` | Pydantic v2 validation (`parse_flexible_date`, phone digit extraction, guest capacity checks) and response schemas |
| **Catalogs** | `app/data/catalog.py` | Immutable `RoomSpec` (4 tiers, 40 rooms) and `MenuItem` (46 dishes) catalogs plus `get_menu_by_category()` |
| **Database Manager** | `app/infrastructure/database.py` | Thread-safe `RLock` connection context manager, `:memory:` & file WAL support, table & index DDL |
| **Repository** | `app/infrastructure/repository.py` | Parameterized SQL queries, `BEGIN IMMEDIATE` atomic room booking, dining insertion, payment settlement, analytics aggregations |
| **Service Layer** | `app/services/hotel_service.py` | Orchestrates demo seeding, availability checks, booking creation/lookup/cancellation, itemized billing, `.txt` receipts, KPIs |
| **REST API** | `app/api/factory.py`, `routes.py` | FastAPI dependency injection (`get_hotel_service`), JSON error handler, and 12 OpenAPI endpoints |
| **NiceGUI UI** | `app/ui/theme.py`, `components.py`, `pages.py` | Per-session `HotelDashboardSession`, refreshable UI panels, live quote preview, dining cart, ECharts, and tables |

---

## 16. Application Workflow

![Application Workflow](PROJECT_DOCUMENTATION/ASSETS/diagrams/application_workflow.png)

1. **Startup & Seeding:** `main.py` initializes SQLite (`data/hotel.db`), creates tables/indexes if missing, and seeds 5 sample reservations (2 `PAID`, 3 `ACTIVE`) only if the `bookings` table is empty.
2. **Discovery & Availability:** Guests or front-desk staff check room availability for any date window (`check_in`, `check_out`) and select a suite.
3. **Reservation & Room Allocation:** `BookingCreate` validates inputs; `HotelRepository.insert_booking_atomic` checks active date overlaps (`check_in < requested_out AND check_out > requested_in`) and assigns the first free physical room number and sequential `AG-xxxx` code.
4. **In-Room Fine Dining:** Staff filter/search the 46-dish menu, adjust quantities in the cart, and submit an order to an `ACTIVE` stay; `HotelService` merges duplicate IDs and saves line items.
5. **Billing & Checkout:** Lookup by `AG` code, phone number, room number, or ID renders room charges + dining breakdown + 12% GST. Checkout records a `PAY-YYYYMMDD-XXXXXX` payment and transitions status to `PAID`, enabling `.txt` invoice download. Unpaid `ACTIVE` stays can be cancelled to immediately release the room.
6. **Records & Analytics:** Managers filter reservations and inspect live ECharts occupancy and revenue graphs.

---

## 17. Installation and Setup Instructions

```bash
# 1. Clone the repository
git clone https://github.com/LeelaprasadPaila/hotel-booking-system.git
cd hotel-booking-system

# 2. Create a virtual environment (Python 3.12+ required)
python -m venv .venv

# 3. Activate the virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt
```

---

## 18. Execution Instructions

### Run the Full Application (UI + REST API)
```bash
python main.py
```
- **Pure-Python NiceGUI Web UI:** `http://127.0.0.1:8000`
- **Interactive Swagger API Docs:** `http://127.0.0.1:8000/docs`
- **Health Endpoint:** `http://127.0.0.1:8000/api/health`

### Run via Environment Overrides (Example for Deployment)
```bash
HOTEL_HOST=0.0.0.0 HOTEL_PORT=8080 HOTEL_TAX_RATE=0.12 uvicorn main:app --host 0.0.0.0 --port 8080
```

### Run the Automated Test Suite
```bash
pytest
```

---

## 19. Screenshots and Visual Demonstrations

### Overview & Live Property Pulse
![Overview Dashboard](PROJECT_DOCUMENTATION/ASSETS/screenshots/01_overview_dashboard.png)

### Rooms & Date-Window Availability
![Rooms & Date Availability](PROJECT_DOCUMENTATION/ASSETS/screenshots/02_rooms_availability.png)

### Book a Stay (with Live GST Quote)
![Book a Stay](PROJECT_DOCUMENTATION/ASSETS/screenshots/03_book_stay.png)

### Fine Dining Menu & Order Cart
![Fine Dining Menu](PROJECT_DOCUMENTATION/ASSETS/screenshots/04_fine_dining.png)

### Itemized Billing & Checkout
![Billing and Checkout](PROJECT_DOCUMENTATION/ASSETS/screenshots/05_billing_checkout.png)

### Booking Records & ECharts Analytics
![Records and Analytics](PROJECT_DOCUMENTATION/ASSETS/screenshots/06_records_analytics.png)

### FastAPI Swagger OpenAPI Documentation
![Swagger API Docs](PROJECT_DOCUMENTATION/ASSETS/screenshots/07_swagger_api_docs.png)

---

## 20. Database Design

SQLite runs with `PRAGMA foreign_keys = ON` and `PRAGMA journal_mode = WAL`, enforcing referential integrity across four normalized tables:

![Database ER Diagram](PROJECT_DOCUMENTATION/ASSETS/diagrams/database_er_diagram.png)

- **`bookings`**: Primary reservation records (`customer_code` unique, indexed `status`, `phone`, and `(room_type, check_in, check_out)`).
- **`dining_orders`**: Order headers linked `N:1` to `bookings` with `ON DELETE CASCADE`.
- **`dining_order_items`**: Itemized dish snapshots (`item_id`, `item_name`, `category`, `unit_price`, `quantity`, `line_total`) linked `N:1` to `dining_orders`.
- **`payments`**: Immutable settlement records (`UNIQUE booking_id`, `UNIQUE reference_code`) linked `0..1:1` to `bookings`.

---

## 21. API Documentation

| Method | Endpoint | Description | Status Codes |
|---|---|---|---|
| `GET` | `/api/health` | Service liveness check | `200` |
| `GET` | `/api/rooms` | Room tiers & availability for optional `check_in`/`check_out` | `200`, `422` |
| `GET` | `/api/menu` | 46 dishes grouped by `MenuCategory` | `200` |
| `GET` | `/api/bookings` | Filter reservations by `status`, `room_type`, or `search` | `200` |
| `POST` | `/api/bookings` | Create reservation & allocate physical room | `201`, `409`, `422` |
| `GET` | `/api/bookings/lookup?q=...` | Lookup by customer code, phone, room #, or ID | `200`, `404` |
| `GET` | `/api/bookings/{booking_id}` | Fetch single booking record | `200`, `404` |
| `POST` | `/api/bookings/{booking_id}/orders` | Attach itemized dining order to active stay | `201`, `404`, `409`, `422` |
| `GET` | `/api/bookings/{booking_id}/bill` | Compute room + dining + 12% GST folio | `200`, `404` |
| `POST` | `/api/bookings/{booking_id}/pay` | Settle active booking & create payment receipt | `200`, `404`, `409`, `422` |
| `POST` | `/api/bookings/{booking_id}/cancel` | Cancel active booking & release room | `200`, `404`, `409` |
| `GET` | `/api/analytics` | Occupancy %, revenue by tier & top dishes | `200` |

---

## 22. Advantages

1. **Single-Language Maintainability:** Zero context-switching across HTML/CSS/JS; everything from UI cards to SQL transactions is typed Python.
2. **ACID Persistence & Concurrency Safety:** `BEGIN IMMEDIATE` room allocation prevents double-booking collisions.
3. **Dual Interface (UI + API):** Human operators get an intuitive NiceGUI interface while external tools get OpenAPI `/docs` endpoints backed by the exact same `HotelService`.
4. **High Testability:** Verified by 10 automated tests (`pytest`) covering business logic, HTTP contracts, and simulated browser sessions.

---

## 23. Applications and Use Cases

- Boutique hotels, resorts, and guesthouses requiring lightweight local or containerized PMS (Property Management System) software.
- Front-desk reception check-in, dining charge posting, and GST invoice checkout workflows.
- Academic capstone / portfolio demonstration of clean layered Python software architecture.

---

## 24. Future Enhancements

- Role-based staff authentication and session audit logs.
- PostgreSQL backend adapter alongside SQLite for multi-instance horizontal scaling.
- Online payment gateway webhook integration (Razorpay / Stripe) and automated PDF/email invoice delivery.
- Housekeeping room status tracking (`CLEAN`, `INSPECTION`, `MAINTENANCE`) and seasonal dynamic pricing rules.

---

## 25. Conclusion

Aurelia Grand Hotel successfully transforms a legacy global-list prototype into a cohesive, clean, pure-Python full-stack application. Combining NiceGUI, FastAPI, Pydantic v2, SQLite WAL, and automated `pytest` coverage yields a maintainable, production-inspired hospitality system with both visual polish and strong software engineering discipline.

---

## 26. Acknowledgement

Developed and maintained by **Leelaprasad Paila** ([GitHub Repository](https://github.com/LeelaprasadPaila/hotel-booking-system/)). Gratitude is extended to the open-source Python ecosystem—specifically the maintainers of **NiceGUI**, **FastAPI**, **Pydantic**, **Uvicorn**, **SQLite**, and **pytest**—and to academic mentors and reviewers whose feedback shaped the system's modular architecture.

---

## 27. References

1. NiceGUI Documentation (v4.x) — https://nicegui.io/documentation
2. FastAPI Official Documentation — https://fastapi.tiangolo.com/
3. Pydantic v2 & Pydantic Settings Documentation — https://docs.pydantic.dev/latest/
4. Python `sqlite3` Standard Library & WAL Mode Reference — https://docs.python.org/3/library/sqlite3.html
5. pytest Documentation — https://docs.pytest.org/
6. Project GitHub Repository — https://github.com/LeelaprasadPaila/hotel-booking-system/
