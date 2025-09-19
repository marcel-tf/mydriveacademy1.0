# One-time helper to initialize tables in the configured DATABASE_URL
from app import app, db
with app.app_context():
    db.create_all()
    print("✅ Tables created in database.")
