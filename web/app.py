# Flask app entry point for SeedGuard Web
from flask import Flask
from flask_cors import CORS
app = Flask(__name__)
CORS(app)

# Register routes after app is created
from .routes import register_routes
register_routes(app)

if __name__ == "__main__":
    app.run(debug=True)
