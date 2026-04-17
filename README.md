# Smart Campus Event Management System (FastAPI)

Complete DBMS mini-project using FastAPI + MySQL + Bootstrap.

## 1) Features Included

- Admin login and dashboard
- Student registration and login
- Create/manage events
- Manage venues
- Student event registration with:
  - duplicate check
  - capacity check
- Participants list + attendance marking
- Reports:
  - registrations per event
  - events by category
  - upcoming events

## 2) Project Structure

```
FINAL PROJECT/
├── app/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── auth.py
│   ├── static/css/style.css
│   └── templates/
├── sql/schema.sql
├── requirements.txt
└── .env.example
```

## 3) Install (Beginner Friendly)

### A. Install software

1. Install Python 3.11+ from [python.org](https://www.python.org/downloads/).
2. Install MySQL Server or XAMPP MySQL.
3. Open terminal in project folder.

### B. Create virtual environment

```bash
python -m venv .venv
```

Activate:

- Windows PowerShell:
```bash
.venv\Scripts\Activate.ps1
```

### C. Install packages

```bash
pip install -r requirements.txt
```

### D. Configure environment

Create `.env` file in root:

```env
DATABASE_URL=mysql+pymysql://root:your_mysql_password@127.0.0.1:3306/smart_campus_events
SESSION_SECRET=any_random_long_secret
```

> If you are not ready with MySQL, app still runs with SQLite automatically.

### E. Create database (MySQL)

Option 1: Import `sql/schema.sql` in MySQL Workbench / phpMyAdmin.

Option 2: run only:

```sql
CREATE DATABASE smart_campus_events;
```

Then app auto-creates tables on startup.

## 4) Run Project

```bash
uvicorn app.main:app --reload
```

Open:

- App: [http://127.0.0.1:8000](http://127.0.0.1:8000)
- API Docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Default admin created automatically on first run:

- username: `admin`
- password: `admin123`

## 5) How To Use (Demo Flow)

1. Open home page.
2. Register a student.
3. Login as admin (`admin/admin123`).
4. Add venues if needed.
5. Create events.
6. Logout admin, login student.
7. Browse events and register.
8. Login admin again and view participants / mark attendance.
9. Open reports page.

## 6) Deploy FastAPI (Easy Method: Render)

### A. Push project to GitHub

```bash
git init
git add .
git commit -m "Initial FastAPI smart campus events project"
git branch -M main
git remote add origin <your-repo-url>
git push -u origin main
```

### B. Deploy on Render

1. Go to [https://render.com](https://render.com), sign in with GitHub.
2. Click **New +** -> **Web Service**.
3. Select your repository.
4. Fill:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables in Render:
   - `DATABASE_URL` (use cloud MySQL URL)
   - `SESSION_SECRET`
6. Deploy.

## 7) Notes for Viva

- Many-to-many relationship handled by `registrations` table.
- Unique constraint on `(student_id, event_id)` prevents duplicate registration.
- Foreign keys enforce referential integrity.
- Reports use JOIN + GROUP BY aggregate queries.
