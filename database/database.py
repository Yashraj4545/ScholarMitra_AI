"""
Database management for ScholarMitra AI.
Uses Python's built-in sqlite3 module to manage student profiles, accounts,
and saved scholarships / applications with complete user isolation.
"""

import sqlite3
import os
import datetime

# Path to the SQLite database file
DATABASE_PATH = os.path.join("database", "scholarmitra.db")


def get_connection():
    """Create and return a database connection."""
    os.makedirs("database", exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


def create_tables():
    """Create the students and saved_scholarships tables if they do not exist, and apply migrations."""
    connection = get_connection()
    cursor = connection.cursor()

    # Table to store student accounts & profiles
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            age INTEGER,
            education TEXT,
            course TEXT,
            percentage REAL,
            income INTEGER,
            category TEXT,
            state TEXT,
            gender TEXT,
            disability TEXT,
            email TEXT,
            year_of_study TEXT,
            password TEXT DEFAULT 'password123',
            profile_completed INTEGER DEFAULT 0
        )
        """
    )

    # Table to store scholarships saved / applications by students
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS saved_scholarships (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER,
            student_name TEXT NOT NULL,
            scholarship_id INTEGER,
            scholarship_name TEXT NOT NULL,
            provider TEXT NOT NULL,
            benefit INTEGER NOT NULL,
            deadline TEXT NOT NULL,
            status TEXT DEFAULT 'Saved',
            applied_on TEXT DEFAULT '-',
            saved_at TEXT,
            application_started_at TEXT,
            submitted_at TEXT,
            last_updated_at TEXT
        )
        """
    )

    # Migration checks for students table
    cursor.execute("PRAGMA table_info(students)")
    student_cols = [col[1] for col in cursor.fetchall()]

    if "age" not in student_cols:
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN age INTEGER")
        except sqlite3.OperationalError:
            pass

    if "email" not in student_cols:
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN email TEXT")
        except sqlite3.OperationalError:
            pass

    if "year_of_study" not in student_cols:
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN year_of_study TEXT")
        except sqlite3.OperationalError:
            pass

    if "password" not in student_cols:
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN password TEXT DEFAULT 'password123'")
        except sqlite3.OperationalError:
            pass

    if "profile_completed" not in student_cols:
        try:
            cursor.execute("ALTER TABLE students ADD COLUMN profile_completed INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass

    # Migration checks for saved_scholarships table
    cursor.execute("PRAGMA table_info(saved_scholarships)")
    saved_cols = [col[1] for col in cursor.fetchall()]

    if "student_id" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN student_id INTEGER")
        except sqlite3.OperationalError:
            pass

    if "status" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN status TEXT DEFAULT 'Saved'")
        except sqlite3.OperationalError:
            pass

    if "applied_on" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN applied_on TEXT DEFAULT '-'")
        except sqlite3.OperationalError:
            pass

    if "saved_at" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN saved_at TEXT")
        except sqlite3.OperationalError:
            pass

    if "application_started_at" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN application_started_at TEXT")
        except sqlite3.OperationalError:
            pass

    if "submitted_at" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN submitted_at TEXT")
        except sqlite3.OperationalError:
            pass

    if "last_updated_at" not in saved_cols:
        try:
            cursor.execute("ALTER TABLE saved_scholarships ADD COLUMN last_updated_at TEXT")
        except sqlite3.OperationalError:
            pass

    connection.commit()
    connection.close()


def row_to_student_dict(row):
    """Helper to convert a students table row into a structured dictionary."""
    if not row:
        return None
    return {
        "id": row[0],
        "name": row[1] if row[1] is not None else "",
        "age": row[2] if row[2] is not None else None,
        "education": row[3] if row[3] is not None else "",
        "course": row[4] if row[4] is not None else "",
        "percentage": float(row[5]) if row[5] is not None else 0.0,
        "income": int(row[6]) if row[6] is not None else 0,
        "category": row[7] if row[7] is not None else "",
        "state": row[8] if row[8] is not None else "",
        "gender": row[9] if row[9] is not None else "",
        "disability": row[10] if row[10] is not None else "",
        "email": row[11] if len(row) > 11 and row[11] is not None else "",
        "year_of_study": row[12] if len(row) > 12 and row[12] is not None else "",
        "password": row[13] if len(row) > 13 and row[13] is not None else "password123",
        "profile_completed": int(row[14]) if len(row) > 14 and row[14] is not None else 0,
    }


def register_user(name, email, password="password123"):
    """
    Register a new student with minimum authentication info and an incomplete profile.
    Does NOT auto-populate demographic or academic fields.
    Returns (student_dict, error_message).
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    email_clean = email.strip().lower()
    name_clean = name.strip()

    # Check for existing email
    cursor.execute("SELECT id FROM students WHERE LOWER(email) = ?", (email_clean,))
    existing = cursor.fetchone()
    if existing:
        connection.close()
        return None, "An account with this email already exists. Please log in."

    cursor.execute(
        """
        INSERT INTO students (
            name, email, password, education, course, percentage, income,
            category, state, gender, disability, age, year_of_study, profile_completed
        )
        VALUES (?, ?, ?, '', '', 0.0, 0, '', '', '', '', NULL, '', 0)
        """,
        (name_clean, email_clean, password.strip()),
    )
    new_id = cursor.lastrowid
    connection.commit()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        WHERE id = ?
        """,
        (new_id,),
    )
    row = cursor.fetchone()
    connection.close()

    return row_to_student_dict(row), None


def authenticate_user(email, password="password123"):
    """
    Authenticate student by email and password.
    Returns (student_dict, error_message).
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    email_clean = email.strip().lower()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        WHERE LOWER(email) = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (email_clean,),
    )
    row = cursor.fetchone()
    connection.close()

    if not row:
        return None, "No account found with this email. Please check your email or register."

    db_password = row[13] if len(row) > 13 and row[13] else "password123"
    if password.strip() != db_password:
        return None, "Incorrect password. Please try again."

    return row_to_student_dict(row), None


def get_student_by_id(student_id):
    """Fetch student profile by integer primary key ID."""
    if student_id is None:
        return None
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        WHERE id = ?
        """,
        (int(student_id),),
    )
    row = cursor.fetchone()
    connection.close()
    return row_to_student_dict(row)


def get_student_by_email(email):
    """Fetch student profile by email address."""
    if not email:
        return None
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        WHERE LOWER(email) = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (email.strip().lower(),),
    )
    row = cursor.fetchone()
    connection.close()
    return row_to_student_dict(row)


def save_student_profile(student_id, student_data):
    """
    Update or insert a student's profile information.
    Accepts student_id and dictionary containing profile details.
    Returns the updated student dictionary.
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    name = str(student_data.get("name", "")).strip()
    age = int(student_data["age"]) if student_data.get("age") is not None and str(student_data["age"]).isdigit() else None
    email = str(student_data.get("email", "")).strip().lower()
    year_of_study = str(student_data.get("year_of_study", "")).strip()
    education = str(student_data.get("education", "")).strip()
    course = str(student_data.get("course", "")).strip()
    percentage = float(student_data.get("percentage", 0.0))
    income = int(student_data.get("income", 0))
    category = str(student_data.get("category", "")).strip()
    state = str(student_data.get("state", "")).strip()
    gender = str(student_data.get("gender", "")).strip()
    disability = str(student_data.get("disability", "")).strip()
    profile_completed = 1

    sid = int(student_id) if student_id is not None else None

    # Check if student exists
    row = None
    if sid:
        cursor.execute("SELECT id FROM students WHERE id = ?", (sid,))
        row = cursor.fetchone()
    elif email:
        cursor.execute("SELECT id FROM students WHERE LOWER(email) = ?", (email,))
        row = cursor.fetchone()

    if row:
        target_id = row[0]
        cursor.execute(
            """
            UPDATE students
            SET name = ?, email = ?, age = ?, year_of_study = ?, education = ?,
                course = ?, percentage = ?, income = ?, category = ?, state = ?,
                gender = ?, disability = ?, profile_completed = ?
            WHERE id = ?
            """,
            (
                name,
                email,
                age,
                year_of_study,
                education,
                course,
                percentage,
                income,
                category,
                state,
                gender,
                disability,
                profile_completed,
                target_id,
            ),
        )
    else:
        cursor.execute(
            """
            INSERT INTO students (
                name, email, age, year_of_study, education, course, percentage,
                income, category, state, gender, disability, profile_completed
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                name,
                email,
                age,
                year_of_study,
                education,
                course,
                percentage,
                income,
                category,
                state,
                gender,
                disability,
                profile_completed,
            ),
        )
        target_id = cursor.lastrowid

    connection.commit()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        WHERE id = ?
        """,
        (target_id,),
    )
    updated_row = cursor.fetchone()
    connection.close()

    return row_to_student_dict(updated_row)


def save_student(student):
    """Compatibility wrapper for save_student_profile."""
    sid = student.get("id")
    return save_student_profile(sid, student)


def get_latest_student():
    """Fetch the most recently registered student profile, if any (for backward compatibility)."""
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT id, name, age, education, course, percentage, income,
               category, state, gender, disability, email, year_of_study, password, profile_completed
        FROM students
        ORDER BY id DESC
        LIMIT 1
        """
    )
    row = cursor.fetchone()
    connection.close()

    return row_to_student_dict(row)


def save_scholarship(
    student_id,
    student_name,
    scholarship_id,
    scholarship_name,
    provider,
    benefit,
    deadline,
    status="Saved",
):
    """
    Save a scholarship for a specific student.
    Prevents duplicates by checking if the scholarship is already saved for this student ID / student name.
    Returns True if successfully saved, False if already exists.
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    sid = int(scholarship_id) if scholarship_id is not None else None
    st_id = int(student_id) if student_id is not None else None
    now_str = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
    today_date = datetime.date.today().strftime("%d %b %Y")
    now_iso = datetime.datetime.now().isoformat()

    # Check for existing record for this student
    if st_id:
        cursor.execute(
            """
            SELECT id FROM saved_scholarships
            WHERE student_id = ? AND (scholarship_id = ? OR scholarship_name = ?)
            """,
            (st_id, sid, scholarship_name),
        )
    else:
        cursor.execute(
            """
            SELECT id FROM saved_scholarships
            WHERE student_name = ? AND (scholarship_id = ? OR scholarship_name = ?)
            """,
            (student_name, sid, scholarship_name),
        )

    existing = cursor.fetchone()
    if existing is not None:
        connection.close()
        return False  # Already saved

    # Insert new record with accurate timestamps
    cursor.execute(
        """
        INSERT INTO saved_scholarships (
            student_id, student_name, scholarship_id, scholarship_name, provider,
            benefit, deadline, status, applied_on, saved_at, last_updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            st_id,
            student_name,
            sid,
            scholarship_name,
            provider,
            int(benefit),
            deadline,
            status,
            today_date,
            now_str,
            now_iso,
        ),
    )

    connection.commit()
    connection.close()
    return True


def mark_application_started(
    student_id,
    student_name,
    scholarship_id,
    scholarship_name=None,
    provider=None,
    benefit=0,
    deadline="-",
):
    """
    Marks application as 'Application Started' when student initiates official portal process.
    Stores application_started_at timestamp.
    Does NOT mark as submitted.
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    sid = int(scholarship_id) if scholarship_id is not None else None
    st_id = int(student_id) if student_id is not None else None
    now_str = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
    today_date = datetime.date.today().strftime("%d %b %Y")
    now_iso = datetime.datetime.now().isoformat()

    # Check if record exists
    if st_id:
        cursor.execute(
            """
            SELECT id FROM saved_scholarships
            WHERE student_id = ? AND scholarship_id = ?
            """,
            (st_id, sid),
        )
    else:
        cursor.execute(
            """
            SELECT id FROM saved_scholarships
            WHERE student_name = ? AND scholarship_id = ?
            """,
            (student_name, sid),
        )

    existing = cursor.fetchone()

    if existing:
        cursor.execute(
            """
            UPDATE saved_scholarships
            SET status = 'Application Started', application_started_at = ?,
                applied_on = ?, last_updated_at = ?
            WHERE id = ?
            """,
            (now_str, today_date, now_iso, existing[0]),
        )
    else:
        # Create record directly with Application Started
        cursor.execute(
            """
            INSERT INTO saved_scholarships (
                student_id, student_name, scholarship_id, scholarship_name, provider,
                benefit, deadline, status, applied_on, saved_at, application_started_at, last_updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, 'Application Started', ?, ?, ?, ?)
            """,
            (
                st_id,
                student_name,
                sid,
                scholarship_name or f"Scholarship #{sid}",
                provider or "Official Portal",
                int(benefit),
                deadline,
                today_date,
                now_str,
                now_str,
                now_iso,
            ),
        )

    connection.commit()
    connection.close()
    return True


def mark_application_submitted(student_id, student_name, scholarship_id):
    """
    Marks application as 'Submitted' when student explicitly confirms submission.
    Stores submitted_at timestamp.
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    sid = int(scholarship_id) if scholarship_id is not None else None
    st_id = int(student_id) if student_id is not None else None
    now_str = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
    today_date = datetime.date.today().strftime("%d %b %Y")
    now_iso = datetime.datetime.now().isoformat()

    if st_id:
        cursor.execute(
            """
            UPDATE saved_scholarships
            SET status = 'Submitted', submitted_at = ?, applied_on = ?, last_updated_at = ?
            WHERE student_id = ? AND scholarship_id = ?
            """,
            (now_str, today_date, now_iso, st_id, sid),
        )
    else:
        cursor.execute(
            """
            UPDATE saved_scholarships
            SET status = 'Submitted', submitted_at = ?, applied_on = ?, last_updated_at = ?
            WHERE student_name = ? AND scholarship_id = ?
            """,
            (now_str, today_date, now_iso, student_name, sid),
        )

    connection.commit()
    connection.close()
    return True


def update_application_status(student_name, scholarship_id, new_status, applied_on=None, student_id=None):
    """Update application status of a saved scholarship (backward compatible)."""
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    sid = int(scholarship_id) if scholarship_id is not None else None
    st_id = int(student_id) if student_id is not None else None
    now_str = datetime.datetime.now().strftime("%d %b %Y, %I:%M %p")
    now_iso = datetime.datetime.now().isoformat()

    if st_id:
        if new_status == "Submitted":
            cursor.execute(
                """
                UPDATE saved_scholarships
                SET status = ?, applied_on = COALESCE(?, applied_on), submitted_at = ?, last_updated_at = ?
                WHERE student_id = ? AND scholarship_id = ?
                """,
                (new_status, applied_on, now_str, now_iso, st_id, sid),
            )
        elif new_status == "Application Started":
            cursor.execute(
                """
                UPDATE saved_scholarships
                SET status = ?, applied_on = COALESCE(?, applied_on), application_started_at = ?, last_updated_at = ?
                WHERE student_id = ? AND scholarship_id = ?
                """,
                (new_status, applied_on, now_str, now_iso, st_id, sid),
            )
        else:
            cursor.execute(
                """
                UPDATE saved_scholarships
                SET status = ?, applied_on = COALESCE(?, applied_on), last_updated_at = ?
                WHERE student_id = ? AND scholarship_id = ?
                """,
                (new_status, applied_on, now_iso, st_id, sid),
            )
    else:
        cursor.execute(
            """
            UPDATE saved_scholarships
            SET status = ?, applied_on = COALESCE(?, applied_on), last_updated_at = ?
            WHERE student_name = ? AND scholarship_id = ?
            """,
            (new_status, applied_on, now_iso, student_name, sid),
        )

    connection.commit()
    connection.close()


def get_saved_scholarships(student_name, student_id=None):
    """
    Retrieve all scholarships saved / applied by a specific student.
    Ensures strict user data isolation.
    Returns a list of dictionaries with full lifecycle details.
    """
    create_tables()
    connection = get_connection()
    cursor = connection.cursor()

    st_id = int(student_id) if student_id is not None else None

    if st_id:
        cursor.execute(
            """
            SELECT id, scholarship_id, scholarship_name, provider, benefit, deadline,
                   status, applied_on, saved_at, application_started_at, submitted_at, last_updated_at
            FROM saved_scholarships
            WHERE student_id = ?
            ORDER BY id DESC
            """,
            (st_id,),
        )
    else:
        cursor.execute(
            """
            SELECT id, scholarship_id, scholarship_name, provider, benefit, deadline,
                   status, applied_on, saved_at, application_started_at, submitted_at, last_updated_at
            FROM saved_scholarships
            WHERE student_name = ?
            ORDER BY id DESC
            """,
            (student_name,),
        )

    rows = cursor.fetchall()
    connection.close()

    saved_list = []
    for row in rows:
        saved_list.append({
            "id": row[0],
            "scholarship_id": row[1],
            "name": row[2],
            "scholarship_name": row[2],
            "provider": row[3],
            "benefit": row[4],
            "deadline": row[5],
            "status": row[6] if len(row) > 6 and row[6] else "Saved",
            "applied_on": row[7] if len(row) > 7 and row[7] else "-",
            "saved_at": row[8] if len(row) > 8 and row[8] else None,
            "application_started_at": row[9] if len(row) > 9 and row[9] else None,
            "submitted_at": row[10] if len(row) > 10 and row[10] else None,
            "last_updated_at": row[11] if len(row) > 11 and row[11] else None,
        })

    return saved_list


if __name__ == "__main__":
    create_tables()
    print("Database tables initialized and migrated successfully.")