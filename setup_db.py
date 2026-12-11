#libraries
import os
import sqlite3
from pathlib import Path

# Database path configuration
DB_PATH = os.environ.get("TUTORING_DB", str(Path(__file__).with_name("tutoring.db")))

# List of sample data for tutors and sessions
TUTORS = [
    (1, "Ava Chen", "Python Programming", "Computer science senior focused on Python fundamentals, debugging, and data structures.", 25.00, 4.9),
    (2, "Marcus Reed", "Artificial Intelligence", "Graduate student covering AI concepts, search, machine learning, and responsible AI.", 32.00, 4.8),
    (3, "Priya Patel", "Python and Data Science", "Helps students with Python, pandas, visualization, and introductory statistics.", 28.00, 4.9),
    (4, "Jordan Brooks", "Mathematics", "Peer tutor for calculus, linear algebra, and discrete mathematics.", 22.00, 4.7),
    (5, "Elena Garcia", "Artificial Intelligence and Python", "Explains machine learning workflows, Python projects, and neural-network basics.", 35.00, 4.8),
    (6, "Noah Williams", "Computer Science", "Supports algorithms, programming logic, Java, and introductory Python.", 27.00, 4.6),
]
SESSIONS = [
    (101, 1, "2026-12-10 10:00", 60, "available"),
    (102, 1, "2026-12-11 14:00", 45, "booked"),
    (103, 2, "2026-12-10 13:00", 60, "available"),
    (104, 2, "2026-12-12 11:00", 60, "unavailable"),
    (105, 3, "2026-12-10 15:30", 60, "available"),
    (106, 3, "2026-12-13 09:00", 45, "available"),
    (107, 4, "2026-12-11 12:00", 60, "available"),
    (108, 5, "2026-12-12 16:00", 60, "available"),
    (109, 6, "2026-12-13 13:00", 60, "unavailable"),
    (110, 5, "2026-12-14 10:30", 45, "available"),
]

# This function creates the database and prepares all its tables.
def create_database():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    conn.executescript("""
    
    DROP TABLE IF EXISTS bookings;
    DROP TABLE IF EXISTS sessions;
    DROP TABLE IF EXISTS tutors;
    CREATE TABLE tutors (
        id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        subject TEXT NOT NULL,
        bio TEXT NOT NULL,
        hourly_rate REAL NOT NULL CHECK(hourly_rate >= 0),
        rating REAL NOT NULL CHECK(rating BETWEEN 0 AND 5)
    );
    CREATE TABLE sessions (
        id INTEGER PRIMARY KEY,
        tutor_id INTEGER NOT NULL REFERENCES tutors(id),
        start_at TEXT NOT NULL,
        duration_minutes INTEGER NOT NULL CHECK(duration_minutes > 0),
        status TEXT NOT NULL CHECK(status IN ('available','booked','unavailable'))
    );
    CREATE TABLE bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        session_id INTEGER NOT NULL UNIQUE REFERENCES sessions(id),
        student_name TEXT NOT NULL,
        created_at TEXT NOT NULL
    );
    CREATE INDEX idx_tutors_subject ON tutors(subject);
    CREATE INDEX idx_sessions_tutor_status ON sessions(tutor_id, status);
    """)
    # Insert sample data into the database
    #executemany() is useful because it executes the same SQL statement multiple times using different sets of values.
    conn.executemany("INSERT INTO tutors VALUES (?, ?, ?, ?, ?, ?)", TUTORS)
    conn.executemany("INSERT INTO sessions VALUES (?, ?, ?, ?, ?)", SESSIONS)

    # Commit the changes and close the connection
    conn.commit()
    conn.close()

    #This displays a message confirming that the database was initialized.
    print(f"Database initialized at {DB_PATH} ({len(TUTORS)} tutors, {len(SESSIONS)} sessions).")

# Run the function
if __name__ == "__main__":
    create_database()
