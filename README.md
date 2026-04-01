# Punjabi University Patiala - Faculty Work Management Portal

A professional Flask + MongoDB web application for Punjabi University Patiala to manage admin-to-faculty template assignments, faculty submissions, re-submissions, and financial-year archival.

## What This Project Solves

1. Landing page with university details and a `Get Started` button.
2. Role selection page with `Admin Panel` and `Faculty Panel`.
3. Admin authentication and faculty authentication with separate credentials.
4. Admin can assign Word/Excel templates to specific faculty members.
5. Faculty can download assigned templates and submit filled files.
6. Faculty can re-submit updated files, and admin always sees the latest version.
7. Admin can preview `.docx`/`.xlsx` submissions directly in panel.
8. Financial-year archive section for previous years' data.
9. One-click `Archive + Reset` to clear current data from active tasks while preserving templates.
10. Optional auto yearly reset script for 1 April execution.

## Tech Stack

- Backend: Flask (Python)
- Database: MongoDB
- Auth: Session-based role login
- File handling: Word/Excel upload/download
- Preview: `python-docx` and `openpyxl`

## Project Structure

```text
Chat with PDF Notes system using Python Flask/
├── app.py
├── seed_data.py
├── yearly_reset_job.py
├── requirements.txt
├── .env.example
├── README.md
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── db.py
│   ├── decorators.py
│   ├── financial_year.py
│   ├── utils.py
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── public.py
│   │   ├── auth.py
│   │   ├── admin.py
│   │   └── faculty.py
│   └── services/
│       ├── __init__.py
│       ├── user_service.py
│       ├── file_service.py
│       ├── assignment_service.py
│       ├── archive_service.py
│       └── preview_service.py
├── templates/
│   ├── base.html
│   ├── public/
│   │   ├── index.html
│   │   └── choose_panel.html
│   ├── auth/
│   │   └── login.html
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── submission_preview.html
│   │   ├── history.html
│   │   └── history_year.html
│   └── faculty/
│       └── dashboard.html
├── static/
│   ├── css/style.css
│   └── js/app.js
└── uploads/
    ├── templates/
    ├── submissions/
    └── archives/
```

## Setup and Run (Step-by-Step)

### 1. Create virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment

```bash
cp .env.example .env
```

Edit `.env` if required (Mongo URI, admin credentials, etc.).

### 4. Start MongoDB

Make sure MongoDB service is running locally (default `mongodb://localhost:27017`).

### 5. Seed admin + 20 faculty users

```bash
python seed_data.py
```

If you want to reset passwords for existing faculty records:

```bash
python seed_data.py --reset-passwords
```

### 6. Run the Flask app

```bash
python app.py
```

Open in browser:

- `http://127.0.0.1:5000/`

## Default Admin Login

- Username: `admin`
- Password: `Admin@123`

(You can change these in `.env`.)

## 20 Sample Faculty Credentials

| # | Name | Username | Password | Employee Code |
|---|------|----------|----------|---------------|
| 1 | Dr. Amarjit Singh | `amarjit.singh` | `Faculty@1001` | FAC-001 |
| 2 | Dr. Baljeet Kaur | `baljeet.kaur` | `Faculty@1002` | FAC-002 |
| 3 | Dr. Charanjit Gill | `charanjit.gill` | `Faculty@1003` | FAC-003 |
| 4 | Dr. Davinder Pal | `davinder.pal` | `Faculty@1004` | FAC-004 |
| 5 | Dr. Ekta Sharma | `ekta.sharma` | `Faculty@1005` | FAC-005 |
| 6 | Dr. Fatehdeep Kaur | `fatehdeep.kaur` | `Faculty@1006` | FAC-006 |
| 7 | Dr. Gagandeep Singh | `gagandeep.singh` | `Faculty@1007` | FAC-007 |
| 8 | Dr. Harpreet Kaur | `harpreet.kaur` | `Faculty@1008` | FAC-008 |
| 9 | Dr. Inderjeet Singh | `inderjeet.singh` | `Faculty@1009` | FAC-009 |
| 10 | Dr. Jasleen Kaur | `jasleen.kaur` | `Faculty@1010` | FAC-010 |
| 11 | Dr. Kamaldeep Singh | `kamaldeep.singh` | `Faculty@1011` | FAC-011 |
| 12 | Dr. Lovepreet Kaur | `lovepreet.kaur` | `Faculty@1012` | FAC-012 |
| 13 | Dr. Maninder Singh | `maninder.singh` | `Faculty@1013` | FAC-013 |
| 14 | Dr. Navjot Kaur | `navjot.kaur` | `Faculty@1014` | FAC-014 |
| 15 | Dr. Onkar Singh | `onkar.singh` | `Faculty@1015` | FAC-015 |
| 16 | Dr. Paramjit Kaur | `paramjit.kaur` | `Faculty@1016` | FAC-016 |
| 17 | Dr. Rajinder Singh | `rajinder.singh` | `Faculty@1017` | FAC-017 |
| 18 | Dr. Simran Kaur | `simran.kaur` | `Faculty@1018` | FAC-018 |
| 19 | Dr. Tejinder Pal | `tejinder.pal` | `Faculty@1019` | FAC-019 |
| 20 | Dr. Udayveer Singh | `udayveer.singh` | `Faculty@1020` | FAC-020 |

## Admin Workflow

1. Login to admin panel.
2. Select faculty + task title + upload template (`.doc/.docx/.xls/.xlsx`).
3. Faculty submission appears in dashboard with latest version.
4. Use `Preview` to view `.docx`/`.xlsx` content in panel.
5. Use `Archive + Reset Current Data` at financial-year closure.
6. Open `Financial-Year History` to view previous data anytime.

## Faculty Workflow

1. Login with assigned faculty credentials.
2. Download template from dashboard.
3. Fill data and upload via submit button.
4. If correction needed, upload again (re-submit).
5. Admin panel immediately reflects latest version.

## Financial-Year Reset Behavior

When admin clicks `Archive + Reset Current Data`:

- Latest submission is copied into archive history (`uploads/archives/...`).
- Record is visible in admin `Financial-Year History` panel.
- Active assignment is reset back to template-only state.
- Templates remain intact.

## Automatic Yearly Reset (Optional)

You can schedule this command daily (cron/Task Scheduler):

```bash
python yearly_reset_job.py
```

- It only executes reset on **1 April** by default.
- Use `--force` for manual test:

```bash
python yearly_reset_job.py --force
```

## Important Notes

- Keep this portal on secure institutional hosting and HTTPS in production.
- Change all default passwords before real deployment.
- For production, use Gunicorn/uWSGI + Nginx and secure secret keys.

# naac-portal
