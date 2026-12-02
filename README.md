# SmartRegister — Attendance & Class Participation Register

A Flask + SQLite web application built for **Programming Lab-I (B.S. Data Science & AI, IIM Sambalpur)**. Pre-loaded with **50 students (`BS01`–`BS50`)** and **4 core subjects (`PRL`, `OM`, `OR`, `DBMS`)**.

## Three User Classes (Role Switcher in Sidebar)
1. **Teacher (User View):** Dashboard with circular KPI rings, 1-click **Mark All Present** + fast roll-call board, class participation tracking, individual duplicate-protected attendance marking, CSV export, and SQL `<75%` report.
2. **Manager (Admin View):** Add students, add class sessions, guarded student deletion (only students with 0 attendance records), **Test 0-Class Guard** (live division-by-zero test), and **Reset Demo Data**.
3. **Student (Self-Check Portal):** View personal overall attendance, subject-wise breakdown (`PRL`, `OM`, `OR`, `DBMS`), participation count, and class history.

## How to Run
```bash
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000` in your browser.
