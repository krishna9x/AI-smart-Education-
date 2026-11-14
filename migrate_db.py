import sqlite3
import os

db_path = os.path.join(os.path.dirname(__file__), 'instance', 'smart_education.db')
if not os.path.exists(db_path):
    db_path = os.path.join(os.path.dirname(__file__), 'smart_education.db')

print(f"Connecting to database at: {db_path}")
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# 1. Update lesson_videos table
cursor.execute("PRAGMA table_info(lesson_videos)")
lv_cols = [col[1] for col in cursor.fetchall()]
print("Current columns in lesson_videos:", lv_cols)

new_lv_cols = [
    ('playlist_id', 'TEXT'),
    ('language', "TEXT DEFAULT 'en'"),
    ('is_ai_generated', 'BOOLEAN DEFAULT 0'),
    ('ai_generation_status', 'TEXT'),
    ('ai_script', 'TEXT')
]

for col_name, col_type in new_lv_cols:
    if col_name not in lv_cols:
        print(f"Adding '{col_name}' column to lesson_videos table...")
        cursor.execute(f"ALTER TABLE lesson_videos ADD COLUMN {col_name} {col_type}")
        conn.commit()

# 2. Update courses table
cursor.execute("PRAGMA table_info(courses)")
course_cols = [col[1] for col in cursor.fetchall()]
if 'playlist_id' not in course_cols:
    print("Adding 'playlist_id' column to courses table...")
    cursor.execute("ALTER TABLE courses ADD COLUMN playlist_id TEXT")
    conn.commit()

if 'discipline' not in course_cols:
    print("Adding 'discipline' column to courses table...")
    cursor.execute("ALTER TABLE courses ADD COLUMN discipline TEXT DEFAULT 'Computer Science'")
    conn.commit()

print("Database schema migration completed successfully!")
conn.close()
