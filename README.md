# HomeLedger — Household Finance Tracker

A comprehensive Django web application for managing personal finances with authentication, income tracking, expense management, budgeting, and analytics.

## Features
- **User Authentication** — Secure login, registration, and user-specific data isolation
- **Dashboard** — Monthly overview, income vs expenses, savings rate, 6-month trends
- **Income Tracking** — Log all income sources with categories (salary, freelance, business, etc.)
- **Expected Income** — Track anticipated income with overdue alerts, auto-convert to actual income
- **Expense Management** — Track expenses across 10 categories with edit capabilities
- **Budget Planning** — Set monthly budgets per category with spending alerts
- **Savings Goals** — Create goals with targets, track progress, transfer unspent surplus
- **Recurring Expenses** — Automate monthly bills (rent, utilities, subscriptions)
- **Analytics** — Income vs expense comparison, category breakdowns, trends, smart insights
- **Reports** — Year-over-year comparisons, CSV exports, monthly breakdowns
- **History** — Browse all transactions by month with filtering
- **Multi-Theme** — 6 themes: Dark, Light, Blue, Green, Purple, Rose

## Quick Start

```bash
# 1. Clone the project
git clone https://github.com/junekatunge/HomeLedger-.git
cd HomeLedger-

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Apply migrations
python manage.py migrate

# 5. Create your user account
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver

# 7. Visit http://127.0.0.1:8000
```

## Technology Stack
- **Backend:** Python 3.13 / Django 4.2
- **Database:** SQLite (default) — configurable to PostgreSQL
- **Charts:** Chart.js (CDN)
- **Styling:** Custom CSS with CSS variables for theming
- **Authentication:** Django built-in authentication system

## Project Structure
```
homeLedger_django/
├── finance/              # Main app
│   ├── models.py        # 7 models (Expense, Income, ExpectedIncome, etc.)
│   ├── views.py         # 25+ views
│   ├── forms.py         # Model forms
│   ├── templates/       # 15 HTML templates
│   └── migrations/      # Database migrations
├── homeLedger/          # Project settings
├── manage.py
└── requirements.txt
```

## Models
1. **Expense** — Track spending with categories
2. **Income** — Record all income sources
3. **ExpectedIncome** — Manage anticipated income
4. **SavingGoal** — Set and track savings targets
5. **SavingEntry** — Record contributions to goals
6. **Budget** — Monthly budgets by category
7. **RecurringExpense** — Automate recurring bills

## Security
- User authentication required for all pages
- Data isolation (users only see their own data)
- CSRF protection enabled
- Password validation enforced

## License
MIT

## Author
June Katunge
