web: python -c "from app import app, db; app.app_context().push(); db.create_all()" && python seed_data.py && gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120
