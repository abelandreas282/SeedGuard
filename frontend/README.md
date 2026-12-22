# SeedGuard React Frontend

This React app is the frontend for the SeedGuard system. It communicates with the Flask backend via REST API endpoints and uses JWT authentication.

## Features
- Login with JWT authentication
- Role-based dashboards (admin/farmer)
- Admin dashboard: activity feed, user management, session management
- Farmer dashboard: claim ownership, view seed batches
- Secure API calls with session enforcement
- Error handling and user feedback

## Getting Started

1. Start your Flask backend (usually on http://localhost:5000).
2. In another terminal, run the React frontend:
   ```sh
   cd frontend
   npm install
   npm run dev
   ```
   The app will be available at http://localhost:5173

## API Integration
- All API calls use the Flask backend endpoints (e.g., http://localhost:5000/api/login).
- JWT token is stored in localStorage and sent in the Authorization header for protected endpoints.

## Structure
- `src/components/` — React components for dashboards, login, etc.
- `src/utils/secureFetch.js` — Secure fetch wrapper for API calls
- `App.jsx` — Main app logic and routing

## Next Steps
- UI polish (add a component library or custom styles)
- Add new features as needed
- Prepare for deployment if required

---
For questions, contact your backend developer or see the backend API documentation.
