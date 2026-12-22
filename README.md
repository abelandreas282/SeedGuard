<div align="center">

# SeedGuard

**Secure Seed Distribution Management System & SOC-Style Monitoring Dashboard**

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)

</div>

---

## Overview

**SeedGuard** is a full-stack security-focused web application designed to protect agricultural seed distribution workflows. It combines a high-contrast dark SOC-style dashboard with **Role-Based Access Control (RBAC)**, **Fernet symmetric encryption** for PII masking, **brute-force lockout protection**, and an interactive **SMS/USSD verification simulator**.

---

## Key Features

| Feature | Description |
| :--- | :--- |
| **Role-Based Access Control** | Dedicated flows and permissions for **Admin**, **Distributor**, and **Farmer** accounts. |
| **Data Masking & Encryption** | Sensitive fields (such as phone numbers) are protected at rest using **Fernet** symmetric encryption. |
| **Brute-Force Protection** | Automated rate limiting and account lockouts after repeated failed login attempts. |
| **SIEM-Lite & Fraud Dashboard** | Admin visibility into user management, seed batch tracking, and security events. |
| **SMS/USSD Verification Modal** | Built-in simulator for testing bag ID and distributor phone verification flows. |
| **Dark SOC-Style UI** | High-contrast dark theme engineered for operational clarity. |

---

## Screenshots

<img width="1344" height="756" alt="image" src="https://github.com/user-attachments/assets/8b100953-51e8-4776-874c-78ca43ba29f1" />

<!-- Add screenshots here -->
- **Admin & Fraud Dashboard:** *(coming soon)*
- **SMS/USSD Simulator:** *(coming soon)*
- **Login & Lockout Protection:** *(coming soon)*

---

## Tech Stack

- **Backend:** Python, Flask
- **Frontend:** React, Vite, Custom Dark SOC CSS
- **Database:** SQLite
- **Security:** Fernet encryption, RBAC, automated login lockouts

---

## Project Structure

```text
SeedGuard/
├── backend/       # Core backend logic & utilities
├── web/           # Flask routes, auth, and API endpoints
├── frontend/      # React/Vite UI & dark SOC stylesheets
├── run.py         # Application entry point
└── start_all.ps1  # Local PowerShell startup script
