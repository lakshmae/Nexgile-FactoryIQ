# Nexgile–FactoryIQ Manufacturing Excellence Portal

A centralized, full-stack manufacturing management portal connecting customers and internal R&D, NPI, Production, Quality, Supply Chain, Logistics, and After-Sales Service teams.

## Technology Stack

- **Frontend:** React.js (Vite), JavaScript, HTML5, CSS3, React Router DOM, Axios, Recharts, Lucide React
- **Backend:** Python 3.13, FastAPI, Pydantic v2, SQLAlchemy 2.0 ORM, Uvicorn, PyJWT, Passlib (`bcrypt`)
- **Database:** SQLite (`backend/factoryiq.db`, 35 normalized tables)
- **Storage & Reporting:** Local file uploads (`backend/uploads/`), CSV & Excel (`openpyxl`) exports, Print/PDF stylesheets

## Project Structure

```text
FactoryIQ/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, global search, error handlers
│   │   ├── config.py            # Environment settings (.env)
│   │   ├── database.py          # SQLite engine, FK pragma, session management
│   │   ├── init_db.py           # Database table initialization script
│   │   ├── seed.py              # Interconnected sample data seeder
│   │   ├── models/              # 35 SQLAlchemy ORM models across 11 modules
│   │   ├── schemas/             # Pydantic validation schemas
│   │   ├── routers/             # REST API routers for all modules
│   │   ├── services/            # Auth & notification business services
│   │   ├── dependencies/        # JWT authentication & 12-role RBAC enforcement
│   │   └── utils/               # Calculations, pagination, safe file uploads
│   ├── tests/                   # Automated pytest API & workflow suite
│   ├── uploads/                 # Local document & evidence storage
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/          # Reusable Layout, Common UI, and Recharts components
    │   ├── context/             # AuthContext (JWT session & expiration handling)
    │   ├── pages/               # Dashboard, Projects, Production, Quality, Supply Chain,
    │   │                        # Inventory, Logistics, After-Sales, Documents, Analytics,
    │   │                        # Notifications, User Management, Settings/Profile
    │   ├── services/            # Axios client & API service wrappers
    │   └── utils/               # Role-aware navigation permissions
    ├── package.json
    └── .env.example
```

## Local Setup & Running

### 1. Backend Setup (FastAPI + SQLite)

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env

# Initialize database tables and seed interconnected demo data
python -m app.init_db
python -m app.seed

# Start FastAPI server (Swagger UI available at http://127.0.0.1:8000/docs)
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend Setup (React + Vite)

```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

Open **http://localhost:5173** in your browser.

## Development Demo Login Credentials

All seeded development accounts use the password: **`FactoryIQ@2026`**

| Role | Username | Email |
|---|---|---|
| Super Admin | `admin` | `admin@factoryiq.local` |
| Customer (VoltDrive Mobility) | `customer_volt` | `claire@voltdrive.example` |
| Customer (Aetherion Avionics) | `customer_aero` | `henrik@aetherion.example` |
| Engineering Manager | `eng_mgr` | `eng.manager@factoryiq.local` |
| Project Manager | `pm_lead` | `pm.lead@factoryiq.local` |
| Production Manager | `prod_mgr` | `prod.manager@factoryiq.local` |
| Production Operator | `prod_op` | `operator@factoryiq.local` |
| Quality Manager | `qa_mgr` | `qa.manager@factoryiq.local` |
| Quality Engineer | `qa_eng` | `qa.engineer@factoryiq.local` |
| Supply Chain Manager | `scm_mgr` | `scm.manager@factoryiq.local` |
| Logistics Manager | `log_mgr` | `logistics.manager@factoryiq.local` |
| Service Manager | `svc_mgr` | `service.manager@factoryiq.local` |
| Service Engineer | `svc_eng` | `service.engineer@factoryiq.local` |

> **Security Note:** Change `SECRET_KEY` in `backend/.env` and replace demo passwords before deploying to any non-local environment.

## Running Automated Tests

```powershell
# Backend API, RBAC, workflow, upload, and analytics tests
cd backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production bundle check
cd frontend
npm run build
```

## Deployment Guidance (Persistent Storage for SQLite & Uploads)

- **Frontend Hosting:** Deploy the `frontend/dist` static bundle to Vercel, Netlify, or Cloudflare Pages, configuring `VITE_API_BASE_URL` to point to your hosted FastAPI URL.
- **Backend Hosting:** Deploy the FastAPI service (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`) on a container/VM platform that supports **persistent block storage** (e.g., Render Persistent Disk, Railway Volume, Fly.io Volume, or AWS EC2/ECS with EBS/EFS).
- **Important Persistence Rule:** Do **not** deploy SQLite or `backend/uploads/` onto ephemeral serverless filesystems (such as standard serverless functions) because container restarts will wipe `factoryiq.db` and uploaded files. Mount a persistent volume and point `DATABASE_URL=sqlite:////data/factoryiq.db` and `UPLOAD_DIR=/data/uploads` to that mounted volume, and update `CORS_ORIGINS` to your production frontend origin.
