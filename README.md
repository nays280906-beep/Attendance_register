# SmartRegister — Attendance & Class Participation Dashboard

A Flask + SQLite teacher dashboard built for **Programming Lab-I (B.S. Data Science & AI, IIM Sambalpur)**. Pre-loaded with **50 students (`BS01`–`BS50`)** and **4 core subjects (`PRL`, `OM`, `OR`, `DBMS`)**.

## Key Features
- **Teacher Dashboard (`/`):** Soft mauve & warm cream UI with circular progress rings (Attendance %, Class Participation %, Above-75% %), Below-75% watchlist, recent classes, subject overview cards, and live student search.
- **Quick Attendance (`/attendance`):** 1-click **Mark All Present** button, instant roll-call filter, fast Present/Absent & Class Participation toggles, plus a duplicate-protected individual mark form.
- **Students & Participation (`/register`):** Full 50-student register with subject filters (`PRL`, `OM`, `OR`, `DBMS`), zero-division protection, and **Export CSV**.
- **Below 75% SQL Summary (`/summary`):** Computed directly in SQLite using `COUNT`, `SUM`, `CASE WHEN`, and `HAVING percentage < 75.0`.
- **Manager Setup (`/manager`):** Add students, add class sessions, safely delete only students with zero attendance records, and reset demo data in one click.

## How to Run Locally or in GitHub Codespaces
```bash
pip install -r requirements.txt
python app.py
```
Open `http://127.0.0.1:5000` in your browser.
