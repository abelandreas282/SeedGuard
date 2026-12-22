# Entrypoint for SeedGuard Web

from web.app import app
from backend.db_handler import init_db

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
