# Aurelia Grand Hotel — Pure-Python Hotel Booking System

![Aurelia Grand Hotel Banner](PROJECT_DOCUMENTATION/ASSETS/images/project_banner.png)

A **100% pure-Python** hotel booking, fine-dining, GST billing, and analytics platform powered by **NiceGUI**, **FastAPI**, **Pydantic v2**, and **SQLite** — with zero HTML, CSS, or JavaScript files.

> **Full Academic Package:** [PDF Report](PROJECT_DOCUMENTATION/PROJECT_REPORT/Complete_Project_Report.pdf) · [Editable DOCX](PROJECT_DOCUMENTATION/SOURCE_DOCUMENTS/Complete_Project_Report.docx) · [Presentation (PPTX)](PROJECT_DOCUMENTATION/PRESENTATION/Project_Presentation.pptx) · [Docs Index](PROJECT_DOCUMENTATION/INDEX.md)

---

## Screenshots

### Overview Dashboard & Property Pulse
![Overview Dashboard](PROJECT_DOCUMENTATION/ASSETS/screenshots/01_overview_dashboard.png)

### Rooms & Live Date Availability
![Rooms & Availability](PROJECT_DOCUMENTATION/ASSETS/screenshots/02_rooms_availability.png)

### Reservations & Live GST Quote
![Book a Stay](PROJECT_DOCUMENTATION/ASSETS/screenshots/03_book_stay.png)

### Fine Dining Menu & Cart (46 Dishes)
![Fine Dining](PROJECT_DOCUMENTATION/ASSETS/screenshots/04_fine_dining.png)

### Itemized Billing & Checkout
![Billing & Checkout](PROJECT_DOCUMENTATION/ASSETS/screenshots/05_billing_checkout.png)

### Operational Records & ECharts Analytics
![Records & Analytics](PROJECT_DOCUMENTATION/ASSETS/screenshots/06_records_analytics.png)

### FastAPI Swagger Docs (`/docs`)
![Swagger API Docs](PROJECT_DOCUMENTATION/ASSETS/screenshots/07_swagger_api_docs.png)

---

## Key Features

- **100% Python Full Stack:** Reactive 6-tab **NiceGUI** UI and **FastAPI** backend sharing one typed service layer (`HotelService`).
- **Conflict-Free Room Pool:** Atomically allocates 40 physical rooms (`301–320`, `401–420`) across 4 tiers using SQLite `BEGIN IMMEDIATE` date-overlap checks.
- **Strict Pydantic v2 Validation:** Normalizes phone numbers, validates `YYYY-MM-DD` / `DD/MM/YYYY` dates, and enforces guest capacities.
- **46-Dish Fine Dining Cart:** Category filters, dish search, quantity controls, and itemized folio posting.
- **GST Billing & `.txt` Receipts:** Lookup by code (`AG-1002`), phone, or room; computes 12% GST; settles via Card, UPI, Wallet, or Cash; supports cancellations and `.txt` invoice downloads.
- **Automated `pytest` Coverage:** 10 passing tests across service logic, REST endpoints, and NiceGUI UI simulation.

---

## Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Frontend UI** | NiceGUI (`4.2.0`) | Pure-Python web UI, forms, tables & ECharts |
| **Backend API** | FastAPI (`0.168.1`) + Uvicorn | REST endpoints (`/api/*`) & Swagger UI (`/docs`) |
| **Validation** | Pydantic v2 + `pydantic-settings` | Input validation & `HOTEL_*` config |
| **Database** | SQLite (`sqlite3`, WAL mode) | Relational storage with foreign keys & indexes |
| **Testing** | `pytest` + `httpx` | Unit, API, and NiceGUI UI tests |

---

## System Architecture & Database

![System Architecture](PROJECT_DOCUMENTATION/ASSETS/diagrams/system_architecture.png)

![Database ER Diagram](PROJECT_DOCUMENTATION/ASSETS/diagrams/database_er_diagram.png)

---

## Project Structure

```text
hotel-booking-system/
├── app/
│   ├── config.py                 # Environment-backed Settings (HOTEL_*)
│   ├── data/catalog.py           # 4 room tiers (40 rooms) & 46 dining items
│   ├── domain/                   # StrEnums, HotelError exceptions, Pydantic v2 models
│   ├── infrastructure/           # SQLite WAL DatabaseManager & HotelRepository
│   ├── services/hotel_service.py # Core booking, dining, billing & analytics logic
│   ├── api/                      # FastAPI factory & 12 REST routes
│   └── ui/                       # Pure-Python NiceGUI theme, components & 6-tab UI
├── tests/                        # Unit, API & NiceGUI UI tests (10/10 passing)
├── PROJECT_DOCUMENTATION/        # PDF report, DOCX source, PPTX slides & visuals
├── main.py                       # Unified Uvicorn entrypoint
├── pyproject.toml                # Project metadata & pytest config
└── requirements.txt              # Python dependencies
```

---

## Quick Start

```bash
# 1. Clone & enter project
git clone https://github.com/LeelaprasadPaila/hotel-booking-system.git
cd hotel-booking-system

# 2. Create & activate virtual environment (Python 3.12+)
python -m venv .venv
.\.venv\Scripts\Activate.ps1      # Windows PowerShell
# source .venv/bin/activate       # macOS / Linux

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
python main.py
```

- **Web App:** http://127.0.0.1:8000
- **API Docs (Swagger):** http://127.0.0.1:8000/docs
- **Run Tests:** `pytest`

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/rooms` | List 4 room tiers with date-window availability |
| `GET` | `/api/menu` | List 46 dining dishes grouped by category |
| `GET` | `/api/bookings` | Filter reservations by `status`, `room_type`, or `search` |
| `POST` | `/api/bookings` | Create reservation & assign available room |
| `GET` | `/api/bookings/lookup?q=...` | Find booking by code (`AG-xxxx`), phone, room, or ID |
| `GET` | `/api/bookings/{booking_id}` | Get booking details |
| `POST` | `/api/bookings/{booking_id}/orders` | Add itemized dining order to active stay |
| `GET` | `/api/bookings/{booking_id}/bill` | Get itemized room + dining + 12% GST folio |
| `POST` | `/api/bookings/{booking_id}/pay` | Settle folio & generate payment reference |
| `POST` | `/api/bookings/{booking_id}/cancel` | Cancel unpaid stay & release room |
| `GET` | `/api/analytics` | Live occupancy %, revenue breakdown & top dishes |

---

## Documentation Deliverables

| Artifact | Location |
|---|---|
| **Academic Project Report (PDF)** | [Complete_Project_Report.pdf](PROJECT_DOCUMENTATION/PROJECT_REPORT/Complete_Project_Report.pdf) |
| **Editable Report (DOCX)** | [Complete_Project_Report.docx](PROJECT_DOCUMENTATION/SOURCE_DOCUMENTS/Complete_Project_Report.docx) |
| **Presentation Deck (PPTX)** | [Project_Presentation.pptx](PROJECT_DOCUMENTATION/PRESENTATION/Project_Presentation.pptx) |
| **Diagrams & Screenshots** | [PROJECT_DOCUMENTATION/ASSETS](PROJECT_DOCUMENTATION/INDEX.md) |

---

## Author

**Leelaprasad Paila** — [GitHub Repository](https://github.com/LeelaprasadPaila/hotel-booking-system/)
