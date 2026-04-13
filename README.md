# HomeLedger — Household Finance Tracker

A Django web application for tracking household expenses and savings.

## Features
- **Dashboard** — monthly overview, category doughnut chart, 6-month trend
- **Expenses** — log shopping, rent, water, electricity, internet, food, transport, health, education
- **Savings** — create saving goals with targets and deadlines, record contributions
- **History** — browse all transactions by month with type filtering

## Quick Start

```bash
# 1. Clone / copy the project
cd homeLedger

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations
python manage.py migrate

# 5. (Optional) Load demo data
python manage.py loaddata demo   # if provided

# 6. Create admin user
python manage.py createsuperuser

# 7. Run
python manage.py runserver

# Visit http://127.0.0.1:8000
```

## Stack
- Python / Django 4.2
- SQLite (default) — swap to PostgreSQL via DATABASES in settings.py
- Chart.js (CDN) for charts
- No external CSS framework — custom dark-themed CSS
