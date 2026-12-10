"""Development entrypoint for the TechSakhi API."""

import os

from app import create_app


app = create_app()

with app.app_context():
    from app.models import db
    db.create_all()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)
