# SeedGuard

A secure seed distribution management system with a dark SOC-style dashboard, role-based access control (RBAC), encrypted PII handling, and an SMS/USSD verification simulator.

## Tech Stack
- Backend: Python, Flask
- Frontend: React, Vite
- Database: SQLite
- Security: Fernet symmetric encryption, RBAC, brute-force lockout protection

## Key Features
- Role-Based Access Control (RBAC): Admin, Distributor, and Farmer flows.
- Data Masking & Encryption: Fernet protection for sensitive fields like phone numbers.
- Brute-Force Protection: Automated lockouts after repeated failed logins.
- SIEM-Lite & Fraud Monitoring: User management, batch tracking, and security events.
- SMS/USSD Simulation Modal: Interactive simulator for bag ID and distributor phone checks.
- Dark SOC-Style UI: High-contrast dark dashboard.

## Local Setup
1. Clone: git clone [https://github.com/abelandreas282/SeedGuard.git](https://github.com/abelandreas282/SeedGuard.git) && cd SeedGuard
2. Backend: python -m venv .venv && .\.venv\Scripts\Activate.ps1 && pip install -r backend/requirements.txt && python -m web.app
3. Frontend: cd frontend && npm install && npm run dev (open http://localhost:5173/)

## Known Issues
- Minor redirect issue on initial Farmer login.
