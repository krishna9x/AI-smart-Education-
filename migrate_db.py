"""
migrate_db.py — Safe schema migration & table creation for Smart Education LMS.
"""
import os
import sqlite3
from app import app
from models import db


def run_migrations():
    db_path = os.path.join(os.path.dirname(__file__), 'instance', 'smart_education.db')
    if os.path.exists(db_path):
        conn = sqlite3.connect(db_path)
        cur = conn.cursor()

        # Safely alter certificates table
        cert_cols = [r[1] for r in cur.execute("PRAGMA table_info(certificates)").fetchall()]
        alter_certs = [
            ("recipient_name", "VARCHAR(150)"),
            ("founder_name", "VARCHAR(100) DEFAULT 'KRISHNA TIWARI'"),
            ("exam_attempt_id", "INTEGER"),
            ("download_count", "INTEGER DEFAULT 0"),
        ]
        for col, col_def in alter_certs:
            if col not in cert_cols:
                cur.execute(f"ALTER TABLE certificates ADD COLUMN {col} {col_def}")
                print(f"Added column certificates.{col}")

        # Safely alter messages table
        msg_cols = [r[1] for r in cur.execute("PRAGMA table_info(messages)").fetchall()]
        if "image_path" not in msg_cols:
            cur.execute("ALTER TABLE messages ADD COLUMN image_path VARCHAR(350)")
            print("Added column messages.image_path")

        # Safely alter users table
        user_cols = [r[1] for r in cur.execute("PRAGMA table_info(users)").fetchall()]
        alter_users = [
            ("google_id", "VARCHAR(128)"),
            ("auth_provider", "VARCHAR(20) DEFAULT 'local'"),
            ("selected_class", "VARCHAR(20)"),
            ("selected_board", "VARCHAR(60) DEFAULT 'CBSE'"),
            ("selected_stream", "VARCHAR(40)"),
            ("selected_medium", "VARCHAR(20) DEFAULT 'English'"),
        ]
        for col, col_def in alter_users:
            if col not in user_cols:
                cur.execute(f"ALTER TABLE users ADD COLUMN {col} {col_def}")
                print(f"Added column users.{col}")

        # Safely alter academic_resources table
        if cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='academic_resources'").fetchone():
            ar_cols = [r[1] for r in cur.execute("PRAGMA table_info(academic_resources)").fetchall()]
            for col, col_def in [
                ("verification_status", "VARCHAR(40) DEFAULT 'Verified'"),
                ("access_type", "VARCHAR(60) DEFAULT 'Open Educational Resource'"),
                ("syllabus_version", "VARCHAR(120)"),
                ("table_of_contents_json", "TEXT"),
                ("library_section", "VARCHAR(20) DEFAULT 'theory'"),
            ]:
                if col not in ar_cols:
                    cur.execute(f"ALTER TABLE academic_resources ADD COLUMN {col} {col_def}")
                    print(f"Added column academic_resources.{col}")

        conn.commit()
        conn.close()

    with app.app_context():
        db.create_all()
        print("Database schema synchronized successfully.")


if __name__ == "__main__":
    run_migrations()
