import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'smart_education.db')
if not os.path.exists(db_path):
    db_path = os.path.join(os.path.dirname(__file__), 'smart_education.db')

print(f"Connecting to database at: {db_path}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Check table lessons columns
cursor.execute("PRAGMA table_info(lessons)")
columns = [col[1] for col in cursor.fetchall()]
print("Current columns in lessons table:", columns)

if 'is_preview' not in columns:
    print("Adding 'is_preview' column to lessons table...")
    cursor.execute("ALTER TABLE lessons ADD COLUMN is_preview BOOLEAN DEFAULT 0")
    conn.commit()
    print("Column 'is_preview' added successfully!")

conn.close()
