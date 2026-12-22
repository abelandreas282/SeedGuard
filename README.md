# SeedGuard

Supply-chain integrity and fraud-monitoring prototype for agricultural seed batches, built with a **Flask** backend (:5000) and a **React/Vite** frontend (:5173).

## Key Features
- Role-based authentication (Admin, Distributor, Farmer) with SHA-256 password verification and JWT sessions
- SQLite persistence for users, seed batches, transfers, fraud alerts, and API metrics
- Tamper-evident log verification and SIEM-lite security activity feed

## Local Setup
### Backend (Flask)
- Run from seedguard_web with your Python virtual environment and pip install -r requirements.txt, then start pp.py.

### Frontend (Vite)
- Run 
pm install and 
pm run dev inside seedguard_web/frontend.

## Demo Notes
- Seed a fresh local demo database before publishing; do not commit real user records, Fernet keys, or active session tokens.
