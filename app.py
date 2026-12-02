import csv
import io
import sqlite3
from flask import Flask, Response, render_template, request, redirect, url_for, flash, session

app = Flask(__name__)
app.secret_key = "iim_sambalpur_smartregister_final_key"
DB_NAME = "attendance.db"

SUBJECTS = [
    ("PRL", "Programming Lab-I"),
    ("OM", "Operations Management"),
    ("OR", "Operations Research"),
    ("DBMS", "Database Management Systems"),
]

ROLES = {
    "teacher": ("Prof. Sharma", "Teacher / User View", "PS"),
    "manager": ("Academic Admin", "Manager / Setup View", "AA"),
    "student": ("Student Portal", "Student Self-Check", "ST"),
}

SEED_STUDENTS = [
    ("BS01", "Aarav Sharma"), ("BS02", "Priya Patel"), ("BS03", "Rohan Das"),
    ("BS04", "Ananya Verma"), ("BS05", "Kabir Nair"), ("BS06", "Diya Sen"),
    ("BS07", "Vihaan Mishra"), ("BS08", "Ishita Mohanty"), ("BS09", "Aditya Panda"),
    ("BS10", "Sneha Sahoo"), ("BS11", "Arjun Reddy"), ("BS12", "Meera Iyer"),
    ("BS13", "Siddharth Joshi"), ("BS14", "Kavya Menon"), ("BS15", "Devansh Gupta"),
    ("BS16", "Riya Choudhury"), ("BS17", "Pranav Kulkarni"), ("BS18", "Tanvi Deshmukh"),
    ("BS19", "Karan Malhotra"), ("BS20", "Nisha Agarwal"), ("BS21", "Yashwant Rao"),
    ("BS22", "Pooja Behera"), ("BS23", "Harshvardhan Singh"), ("BS24", "Shreya Banerjee"),
    ("BS25", "Nikhil Tiwari"), ("BS26", "Aditi Saxena"), ("BS27", "Manav Bhatia"),
    ("BS28", "Ritika Ghosh"), ("BS29", "Saurabh Dubey"), ("BS30", "Neha Tripathy"),
    ("BS31", "Varun Kapoor"), ("BS32", "Simran Kaur"), ("BS33", "Abhishek Jena"),
    ("BS34", "Muskan Jain"), ("BS35", "Ayush Chatterjee"), ("BS36", "Pallavi Nayak"),
    ("BS37", "Kunal Sinha"), ("BS38", "Swati Swain"), ("BS39", "Rishabh Pandey"),
    ("BS40", "Aakanksha Roy"), ("BS41", "Tushar Mehta"), ("BS42", "Bhavna Rout"),
    ("BS43", "Gaurav Thakur"), ("BS44", "Sakshi Srivastava"), ("BS45", "Vivek Pattnaik"),
    ("BS46", "Komal Yadav"), ("BS47", "Deepak Mahapatra"), ("BS48", "Anjali Biswal"),
    ("BS49", "Shubham Verma"), ("BS50", "Kritika Acharya"),
]

SEED_CLASSES = [
    ("PRL", "2026-11-24"),
    ("OM", "2026-11-25"),
    ("OR", "2026-11-26"),
    ("DBMS", "2026-11-27"),
    ("PRL", "2026-11-28"),
    ("DBMS", "2026-12-01"),
]


def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def seed_sample_data(conn):
    """Populate 50 students (BS01-BS50), 6 classes (PRL, OM, OR, DBMS), and 5 marked sessions."""
    conn.executemany(
        "INSERT INTO students (roll_no, name) VALUES (?, ?)",
        SEED_STUDENTS,
    )
    conn.executemany(
        "INSERT INTO class_days (subject, class_date) VALUES (?, ?)",
        SEED_CLASSES,
    )

    student_rows = conn.execute("SELECT student_id FROM students ORDER BY student_id").fetchall()
    class_rows = conn.execute("SELECT class_id FROM class_days ORDER BY class_id").fetchall()

    # Leave class #6 (DBMS 2026-12-01) unmarked so the teacher can demo 1-click roll call
    records = []
    for c_idx, c_row in enumerate(class_rows[:5]):
        cid = c_row["class_id"]
        for s_idx, s_row in enumerate(student_rows):
            sid = s_row["student_id"]
            if (s_idx + 1) in (3, 7, 12, 18, 22, 29, 34, 41, 46, 50):
                present = 1 if (c_idx + s_idx) % 2 == 0 else 0
            elif (s_idx + 1) % 9 == 0 and c_idx == 2:
                present = 0
            else:
                present = 1
            participation = 1 if (present == 1 and (s_idx + c_idx) % 3 != 0) else 0
            records.append((cid, sid, present, participation))

    conn.executemany(
        "INSERT INTO attendance (class_id, student_id, present, participation) VALUES (?, ?, ?, ?)",
        records,
    )


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS students (
            student_id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS class_days (
            class_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject TEXT NOT NULL,
            class_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS attendance (
            att_id INTEGER PRIMARY KEY AUTOINCREMENT,
            class_id INTEGER NOT NULL,
            student_id INTEGER NOT NULL,
            present INTEGER NOT NULL CHECK(present IN (0, 1)),
            participation INTEGER NOT NULL DEFAULT 0 CHECK(participation IN (0, 1)),
            UNIQUE(class_id, student_id),
            FOREIGN KEY(class_id) REFERENCES class_days(class_id),
            FOREIGN KEY(student_id) REFERENCES students(student_id)
        );
    """)

    student_count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if student_count == 0:
        seed_sample_data(conn)

    conn.commit()
    conn.close()


@app.context_processor
def inject_role():
    role = session.get("role", "teacher")
    if role not in ROLES:
        role = "teacher"
    name, subtitle, initials = ROLES[role]
    return {
        "current_role": role,
        "role_name": name,
        "role_subtitle": subtitle,
        "role_initials": initials,
    }


@app.route("/switch_role/<role>")
def switch_role(role):
    if role not in ROLES:
        flash("Invalid user class selected.", "error")
        return redirect(url_for("dashboard"))
    session["role"] = role
    if role == "manager":
        flash("Switched to Manager (Admin) View.", "success")
        return redirect(url_for("manager_page"))
    if role == "student":
        flash("Switched to Student Self-Check Portal.", "success")
        return redirect(url_for("student_portal"))
    flash("Switched to Teacher (User) View.", "success")
    return redirect(url_for("dashboard"))


def get_student_metrics(conn, subject_filter="", search_query=""):
    params = []
    class_where = ""
    if subject_filter:
        class_where = "WHERE subject = ?"
        params.append(subject_filter)

    total_classes = conn.execute(
        f"SELECT COUNT(*) FROM class_days {class_where}", params
    ).fetchone()[0]

    join_cond = "s.student_id = a.student_id"
    query_params = []
    if subject_filter:
        join_cond += " AND a.class_id IN (SELECT class_id FROM class_days WHERE subject = ?)"
        query_params.append(subject_filter)

    where_clause = ""
    if search_query:
        where_clause = "WHERE LOWER(s.name) LIKE ? OR LOWER(s.roll_no) LIKE ?"
        like_val = f"%{search_query.lower()}%"
        query_params.extend([like_val, like_val])

    sql = f"""
        SELECT
            s.student_id,
            s.roll_no,
            s.name,
            COALESCE(SUM(a.present), 0) AS present_classes,
            COALESCE(SUM(a.participation), 0) AS participation_count,
            {total_classes} AS total_classes,
            CASE
                WHEN {total_classes} = 0 THEN 0.0
                ELSE ROUND(100.0 * COALESCE(SUM(a.present), 0) / {total_classes}, 1)
            END AS percentage,
            CASE
                WHEN COALESCE(SUM(a.present), 0) = 0 THEN 0.0
                ELSE ROUND(100.0 * COALESCE(SUM(a.participation), 0) / COALESCE(SUM(a.present), 0), 1)
            END AS participation_pct
        FROM students s
        LEFT JOIN attendance a ON {join_cond}
        {where_clause}
        GROUP BY s.student_id, s.roll_no, s.name
        ORDER BY s.student_id ASC
    """
    rows = conn.execute(sql, query_params).fetchall()
    return rows, total_classes


# ========================
# DASHBOARD (TEACHER VIEW)
# ========================
@app.route("/")
def dashboard():
    if session.get("role") == "student":
        return redirect(url_for("student_portal"))
    search_q = request.args.get("q", "").strip()
    conn = get_db()

    all_metrics, total_classes = get_student_metrics(conn, search_query=search_q)
    full_metrics, _ = get_student_metrics(conn)
    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]

    overall_att = conn.execute("""
        SELECT
            CASE WHEN COUNT(*) = 0 THEN 0.0
                 ELSE ROUND(100.0 * SUM(present) / COUNT(*), 0)
            END AS avg_att,
            CASE WHEN SUM(present) = 0 OR SUM(present) IS NULL THEN 0.0
                 ELSE ROUND(100.0 * SUM(participation) / SUM(present), 0)
            END AS avg_part
        FROM attendance
    """).fetchone()

    avg_attendance = int(overall_att["avg_att"] or 0)
    avg_participation = int(overall_att["avg_part"] or 0)

    above_75_count = sum(1 for m in full_metrics if m["percentage"] >= 75.0)
    above_75_pct = round(100 * above_75_count / len(full_metrics)) if full_metrics else 0

    low_attendance = sorted(
        [m for m in full_metrics if m["percentage"] < 75.0],
        key=lambda x: x["percentage"],
    )[:5]

    recent_classes = conn.execute("""
        SELECT
            c.class_id,
            c.subject,
            c.class_date,
            COUNT(a.att_id) AS marked_count,
            COALESCE(SUM(a.present), 0) AS present_count,
            COALESCE(SUM(a.participation), 0) AS part_count
        FROM class_days c
        LEFT JOIN attendance a ON c.class_id = a.class_id
        GROUP BY c.class_id, c.subject, c.class_date
        ORDER BY c.class_date DESC, c.class_id DESC
        LIMIT 6
    """).fetchall()

    subject_stats = conn.execute("""
        SELECT
            c.subject,
            COUNT(DISTINCT c.class_id) AS classes_held,
            CASE WHEN COUNT(a.att_id) = 0 THEN 0.0
                 ELSE ROUND(100.0 * SUM(a.present) / COUNT(a.att_id), 1)
            END AS avg_att,
            COALESCE(SUM(a.participation), 0) AS total_part
        FROM class_days c
        LEFT JOIN attendance a ON c.class_id = a.class_id
        GROUP BY c.subject
        ORDER BY c.subject
    """).fetchall()

    conn.close()
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        search_q=search_q,
        total_students=total_students,
        total_classes=total_classes,
        avg_attendance=avg_attendance,
        avg_participation=avg_participation,
        above_75_pct=above_75_pct,
        low_attendance=low_attendance,
        recent_classes=recent_classes,
        subject_stats=subject_stats,
        subjects=SUBJECTS,
        search_results=all_metrics if search_q else [],
    )


# ========================
# QUICK ATTENDANCE (TEACHER / USER SIDE)
# ========================
@app.route("/attendance")
def attendance_page():
    selected_class_id = request.args.get("class_id", type=int)
    subject_filter = request.args.get("subject", "").strip()
    conn = get_db()

    if subject_filter:
        classes = conn.execute(
            "SELECT * FROM class_days WHERE subject = ? ORDER BY class_date DESC, class_id DESC",
            (subject_filter,),
        ).fetchall()
    else:
        classes = conn.execute(
            "SELECT * FROM class_days ORDER BY class_date DESC, class_id DESC"
        ).fetchall()

    if not selected_class_id and classes:
        selected_class_id = classes[0]["class_id"]

    selected_class = None
    grid_rows = []
    if selected_class_id:
        selected_class = conn.execute(
            "SELECT * FROM class_days WHERE class_id = ?", (selected_class_id,)
        ).fetchone()
        if selected_class:
            grid_rows = conn.execute("""
                SELECT
                    s.student_id,
                    s.roll_no,
                    s.name,
                    a.att_id,
                    a.present,
                    a.participation
                FROM students s
                LEFT JOIN attendance a
                    ON s.student_id = a.student_id AND a.class_id = ?
                ORDER BY s.student_id ASC
            """, (selected_class_id,)).fetchall()

    students = conn.execute("SELECT * FROM students ORDER BY student_id ASC").fetchall()
    marked_count = sum(1 for r in grid_rows if r["att_id"] is not None)
    present_count = sum(1 for r in grid_rows if r["present"] == 1)
    part_count = sum(1 for r in grid_rows if r["participation"] == 1)

    conn.close()
    return render_template(
        "attendance.html",
        active_page="attendance",
        classes=classes,
        selected_class=selected_class,
        grid_rows=grid_rows,
        students=students,
        subjects=SUBJECTS,
        subject_filter=subject_filter,
        marked_count=marked_count,
        present_count=present_count,
        part_count=part_count,
    )


@app.route("/attendance/mark_single", methods=["POST"])
def mark_single():
    """Enforces core rule: a student can be marked only once per class."""
    class_id = request.form.get("class_id", type=int)
    student_id = request.form.get("student_id", type=int)
    status = request.form.get("status")
    participation = 1 if request.form.get("participation") == "1" else 0

    if not class_id or not student_id or status not in ("0", "1"):
        flash("Please select a valid class, student, and Present/Absent status.", "error")
        return redirect(url_for("attendance_page"))

    if status == "0":
        participation = 0

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO attendance (class_id, student_id, present, participation) VALUES (?, ?, ?, ?)",
            (class_id, student_id, int(status), participation),
        )
        conn.commit()
        label = "Present" if status == "1" else "Absent"
        flash(f"Marked student as {label}.", "success")
    except sqlite3.IntegrityError:
        flash("Refused: This student has already been marked for this class!", "error")
    finally:
        conn.close()

    return redirect(url_for("attendance_page", class_id=class_id))


@app.route("/attendance/mark_all_present", methods=["POST"])
def mark_all_present():
    """Optional extra: One-click Mark All Present, then flip absentees."""
    class_id = request.form.get("class_id", type=int)
    if not class_id:
        flash("Please select a class first.", "error")
        return redirect(url_for("attendance_page"))

    conn = get_db()
    students = conn.execute("SELECT student_id FROM students").fetchall()
    added = 0
    for s in students:
        cur = conn.execute(
            "INSERT OR IGNORE INTO attendance (class_id, student_id, present, participation) VALUES (?, ?, 1, 0)",
            (class_id, s["student_id"]),
        )
        added += cur.rowcount
    conn.commit()
    conn.close()

    if added > 0:
        flash(f"Marked {added} student(s) Present! Click any card below to flip Absent or award Participation.", "success")
    else:
        flash("All students are already marked for this class.", "error")

    return redirect(url_for("attendance_page", class_id=class_id))


@app.route("/attendance/toggle_status/<int:att_id>", methods=["POST"])
def toggle_status(att_id):
    class_id = request.form.get("class_id", type=int)
    conn = get_db()
    row = conn.execute("SELECT present FROM attendance WHERE att_id = ?", (att_id,)).fetchone()
    if row:
        new_present = 0 if row["present"] == 1 else 1
        if new_present == 0:
            conn.execute(
                "UPDATE attendance SET present = 0, participation = 0 WHERE att_id = ?",
                (att_id,),
            )
        else:
            conn.execute(
                "UPDATE attendance SET present = 1 WHERE att_id = ?",
                (att_id,),
            )
        conn.commit()
    else:
        flash("Attendance record not found.", "error")
    conn.close()
    return redirect(url_for("attendance_page", class_id=class_id))


@app.route("/attendance/toggle_participation/<int:att_id>", methods=["POST"])
def toggle_participation(att_id):
    class_id = request.form.get("class_id", type=int)
    conn = get_db()
    row = conn.execute(
        "SELECT present, participation FROM attendance WHERE att_id = ?", (att_id,)
    ).fetchone()
    if row:
        if row["present"] == 0:
            flash("Cannot mark class participation for an Absent student.", "error")
        else:
            new_part = 0 if row["participation"] == 1 else 1
            conn.execute(
                "UPDATE attendance SET participation = ? WHERE att_id = ?",
                (new_part, att_id),
            )
            conn.commit()
    else:
        flash("Attendance record not found.", "error")
    conn.close()
    return redirect(url_for("attendance_page", class_id=class_id))


# ========================
# FULL REGISTER & CSV EXPORT
# ========================
@app.route("/register")
def register_page():
    subject_filter = request.args.get("subject", "").strip()
    search_q = request.args.get("q", "").strip()
    conn = get_db()
    rows, total_classes = get_student_metrics(conn, subject_filter=subject_filter, search_query=search_q)
    conn.close()
    return render_template(
        "register.html",
        active_page="register",
        rows=rows,
        total_classes=total_classes,
        subjects=SUBJECTS,
        subject_filter=subject_filter,
        search_q=search_q,
    )


@app.route("/register/export")
def export_csv():
    subject_filter = request.args.get("subject", "").strip()
    conn = get_db()
    rows, _ = get_student_metrics(conn, subject_filter=subject_filter)
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Roll No", "Student Name", "Present", "Classes Held", "Attendance %", "Participation Count", "Participation %"])
    for r in rows:
        writer.writerow([
            r["roll_no"],
            r["name"],
            r["present_classes"],
            r["total_classes"],
            f"{r['percentage']}%",
            r["participation_count"],
            f"{r['participation_pct']}%",
        ])

    filename = f"attendance_{subject_filter or 'all'}.csv"
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ========================
# SUMMARY PAGE (SQL < 75%)
# ========================
@app.route("/summary")
def summary_page():
    subject_filter = request.args.get("subject", "").strip()
    conn = get_db()

    total_students = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
    if subject_filter:
        total_classes = conn.execute(
            "SELECT COUNT(*) FROM class_days WHERE subject = ?", (subject_filter,)
        ).fetchone()[0]
        below_75 = conn.execute("""
            SELECT
                s.roll_no,
                s.name,
                COALESCE(SUM(a.present), 0) AS present_classes,
                COALESCE(SUM(a.participation), 0) AS participation_count,
                (SELECT COUNT(*) FROM class_days WHERE subject = ?) AS total_classes,
                CASE
                    WHEN (SELECT COUNT(*) FROM class_days WHERE subject = ?) = 0 THEN 0.0
                    ELSE ROUND(100.0 * COALESCE(SUM(a.present), 0) / (SELECT COUNT(*) FROM class_days WHERE subject = ?), 1)
                END AS percentage
            FROM students s
            LEFT JOIN attendance a
                ON s.student_id = a.student_id
                AND a.class_id IN (SELECT class_id FROM class_days WHERE subject = ?)
            GROUP BY s.student_id, s.roll_no, s.name
            HAVING percentage < 75.0
            ORDER BY percentage ASC, s.student_id ASC
        """, (subject_filter, subject_filter, subject_filter, subject_filter)).fetchall()
    else:
        total_classes = conn.execute("SELECT COUNT(*) FROM class_days").fetchone()[0]
        below_75 = conn.execute("""
            SELECT
                s.roll_no,
                s.name,
                COALESCE(SUM(a.present), 0) AS present_classes,
                COALESCE(SUM(a.participation), 0) AS participation_count,
                (SELECT COUNT(*) FROM class_days) AS total_classes,
                CASE
                    WHEN (SELECT COUNT(*) FROM class_days) = 0 THEN 0.0
                    ELSE ROUND(100.0 * COALESCE(SUM(a.present), 0) / (SELECT COUNT(*) FROM class_days), 1)
                END AS percentage
            FROM students s
            LEFT JOIN attendance a ON s.student_id = a.student_id
            GROUP BY s.student_id, s.roll_no, s.name
            HAVING percentage < 75.0
            ORDER BY percentage ASC, s.student_id ASC
        """).fetchall()

    conn.close()
    return render_template(
        "summary.html",
        active_page="summary",
        below_75=below_75,
        total_students=total_students,
        total_classes=total_classes,
        subjects=SUBJECTS,
        subject_filter=subject_filter,
    )


# ========================
# STUDENT PORTAL (3rd USER CLASS)
# ========================
@app.route("/student")
def student_portal():
    roll_no = request.args.get("roll_no", "BS01").strip().upper()
    conn = get_db()
    all_students = conn.execute("SELECT roll_no, name FROM students ORDER BY student_id ASC").fetchall()
    student = conn.execute("SELECT * FROM students WHERE roll_no = ?", (roll_no,)).fetchone()

    overall = None
    subject_breakdown = []
    history = []

    if student:
        total_classes = conn.execute("SELECT COUNT(*) FROM class_days").fetchone()[0]
        overall = conn.execute("""
            SELECT
                COALESCE(SUM(a.present), 0) AS present_classes,
                COALESCE(SUM(a.participation), 0) AS participation_count,
                ? AS total_classes,
                CASE
                    WHEN ? = 0 THEN 0.0
                    ELSE ROUND(100.0 * COALESCE(SUM(a.present), 0) / ?, 1)
                END AS percentage
            FROM attendance a
            WHERE a.student_id = ?
        """, (total_classes, total_classes, total_classes, student["student_id"])).fetchone()

        subject_breakdown = conn.execute("""
            SELECT
                c.subject,
                COUNT(c.class_id) AS classes_held,
                COALESCE(SUM(a.present), 0) AS present_classes,
                COALESCE(SUM(a.participation), 0) AS participation_count,
                CASE
                    WHEN COUNT(c.class_id) = 0 THEN 0.0
                    ELSE ROUND(100.0 * COALESCE(SUM(a.present), 0) / COUNT(c.class_id), 1)
                END AS percentage
            FROM class_days c
            LEFT JOIN attendance a
                ON c.class_id = a.class_id AND a.student_id = ?
            GROUP BY c.subject
            ORDER BY c.subject
        """, (student["student_id"],)).fetchall()

        history = conn.execute("""
            SELECT c.subject, c.class_date, a.present, a.participation
            FROM class_days c
            LEFT JOIN attendance a
                ON c.class_id = a.class_id AND a.student_id = ?
            ORDER BY c.class_date DESC, c.class_id DESC
        """, (student["student_id"],)).fetchall()
    else:
        flash(f"No student found with Roll Number '{roll_no}'.", "error")

    conn.close()
    return render_template(
        "student.html",
        active_page="student",
        all_students=all_students,
        student=student,
        roll_no=roll_no,
        overall=overall,
        subject_breakdown=subject_breakdown,
        history=history,
    )


# ========================
# MANAGER SIDE (ADMIN SETUP)
# ========================
@app.route("/manager")
def manager_page():
    conn = get_db()
    students = conn.execute("""
        SELECT s.student_id, s.roll_no, s.name, COUNT(a.att_id) AS record_count
        FROM students s
        LEFT JOIN attendance a ON s.student_id = a.student_id
        GROUP BY s.student_id, s.roll_no, s.name
        ORDER BY s.student_id DESC
    """).fetchall()
    classes = conn.execute(
        "SELECT * FROM class_days ORDER BY class_date DESC, class_id DESC"
    ).fetchall()
    conn.close()
    return render_template(
        "manager.html",
        active_page="manager",
        students=students,
        classes=classes,
        subjects=SUBJECTS,
    )


@app.route("/manager/add_student", methods=["POST"])
def add_student():
    roll_no = request.form.get("roll_no", "").strip().upper()
    name = request.form.get("name", "").strip()

    if not roll_no or not name:
        flash("Please enter both Roll Number and Student Name.", "error")
        return redirect(url_for("manager_page"))

    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO students (roll_no, name) VALUES (?, ?)", (roll_no, name)
        )
        conn.commit()
        flash(f"Student '{name}' ({roll_no}) added successfully.", "success")
    except sqlite3.IntegrityError:
        flash(f"Roll number '{roll_no}' already exists!", "error")
    finally:
        conn.close()

    return redirect(url_for("manager_page"))


@app.route("/manager/delete_student/<int:student_id>", methods=["POST"])
def delete_student(student_id):
    conn = get_db()
    record_count = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE student_id = ?", (student_id,)
    ).fetchone()[0]

    if record_count > 0:
        flash("Refused: Cannot delete a student who already has attendance records.", "error")
    else:
        cur = conn.execute("DELETE FROM students WHERE student_id = ?", (student_id,))
        conn.commit()
        if cur.rowcount == 0:
            flash("Student not found.", "error")
        else:
            flash("Student deleted successfully.", "success")

    conn.close()
    return redirect(url_for("manager_page"))


@app.route("/manager/add_class", methods=["POST"])
def add_class():
    subject = request.form.get("subject", "").strip()
    custom_subject = request.form.get("custom_subject", "").strip().upper()
    class_date = request.form.get("class_date", "").strip()

    final_subject = custom_subject if subject == "OTHER" else subject

    if not final_subject or not class_date:
        flash("Please select a Subject and Date.", "error")
        return redirect(url_for("manager_page"))

    conn = get_db()
    conn.execute(
        "INSERT INTO class_days (subject, class_date) VALUES (?, ?)",
        (final_subject, class_date),
    )
    conn.commit()
    conn.close()
    flash(f"Class '{final_subject}' on {class_date} added.", "success")
    return redirect(url_for("manager_page"))


@app.route("/manager/test_zero_classes", methods=["POST"])
def test_zero_classes():
    """Clears class_days & attendance to demonstrate the 0-class division-by-zero guard live."""
    conn = get_db()
    conn.execute("DELETE FROM attendance")
    conn.execute("DELETE FROM class_days")
    conn.commit()
    conn.close()
    flash("0-Class Edge Case Active: All classes cleared. Notice the app safely displays 0.0% without crashing! Use 'Reset Demo Data' in Manager Setup to restore.", "success")
    return redirect(url_for("register_page"))


@app.route("/manager/reset_demo", methods=["POST"])
def reset_demo():
    """Restores the 50 pre-seeded students and 6 sample classes for demo practice."""
    conn = get_db()
    conn.execute("DELETE FROM attendance")
    conn.execute("DELETE FROM class_days")
    conn.execute("DELETE FROM students")
    conn.execute("DELETE FROM sqlite_sequence")
    seed_sample_data(conn)
    conn.commit()
    conn.close()
    flash("Demo data restored: 50 students (BS01–BS50) and 6 classes ready.", "success")
    return redirect(url_for("dashboard"))


@app.errorhandler(404)
def page_not_found(_):
    flash("That page does not exist. Redirected to Dashboard.", "error")
    return redirect(url_for("dashboard"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
