from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.db.models import Sum, Count
from django.db import models
from django.utils import timezone
from datetime import date
from decimal import Decimal
import json

from .models import (Expense, SavingGoal, SavingEntry, Income, Budget, RecurringExpense, ExpectedIncome,
                     CATEGORY_COLORS, CATEGORY_CHOICES, INCOME_CATEGORY_CHOICES, INCOME_CATEGORY_COLORS)
from .forms import (ExpenseForm, SavingGoalForm, SavingEntryForm, IncomeForm,
                    BudgetForm, RecurringExpenseForm, ExpectedIncomeForm)


def fmt_kes(value):
    try:
        return f"KES {float(value):,.2f}"
    except (TypeError, ValueError):
        return "KES 0.00"


def get_last_n_months(n=6):
    today = date.today()
    months = []
    for i in range(n - 1, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        months.append((y, m))
    return months


# ── DASHBOARD ──────────────────────────────────
@login_required
def dashboard(request):
    today = date.today()
    month_expenses = Expense.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    month_income   = Income.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    total_month    = month_expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_income   = month_income.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    net_savings    = total_income - total_month
    tx_count       = month_expenses.count()
    total_saved    = SavingEntry.objects.filter(goal__user=request.user).aggregate(t=Sum('amount'))['t'] or Decimal('0')
    goals_count    = SavingGoal.objects.filter(user=request.user).count()
    total_goal_tgt = SavingGoal.objects.filter(user=request.user).aggregate(t=Sum('target'))['t'] or Decimal('0')

    cat_data = month_expenses.values('category').annotate(total=Sum('amount')).order_by('-total')
    chart_labels  = [d['category'].title() for d in cat_data]
    chart_amounts = [float(d['total']) for d in cat_data]
    chart_colors  = [CATEGORY_COLORS.get(d['category'], '#94a3b8') for d in cat_data]

    # Calculate savings rate and net position
    income_count = month_income.count()
    net_positive = net_savings >= 0
    savings_rate = round((float(net_savings) / float(total_income)) * 100) if total_income > 0 else 0

    # 6-month trend for both income and expenses
    months = get_last_n_months(6)
    trend_labels   = [date(y, m, 1).strftime('%b') for y, m in months]
    trend_expenses = [float(Expense.objects.filter(user=request.user, date__year=y, date__month=m).aggregate(t=Sum('amount'))['t'] or 0) for y, m in months]
    trend_income   = [float(Income.objects.filter(user=request.user, date__year=y, date__month=m).aggregate(t=Sum('amount'))['t'] or 0) for y, m in months]

    # Combined recent transactions (income + expenses)
    recent_transactions = []
    for e in Expense.objects.filter(user=request.user).order_by('-date')[:10]:
        recent_transactions.append({
            'type': 'expense',
            'date': e.date,
            'description': e.description,
            'category_display': e.get_category_display(),
            'amount': e.amount,
            'icon': e.icon,
            'color': e.color
        })
    for i in Income.objects.filter(user=request.user).order_by('-date')[:10]:
        recent_transactions.append({
            'type': 'income',
            'date': i.date,
            'description': i.description,
            'category_display': i.get_category_display(),
            'amount': i.amount,
            'icon': i.icon,
            'color': i.color
        })
    recent_transactions = sorted(recent_transactions, key=lambda x: x['date'], reverse=True)[:10]

    # Get all savings goals for transfer feature
    all_goals = SavingGoal.objects.filter(user=request.user)

    context = {
        'total_month':    fmt_kes(total_month),
        'total_income':   fmt_kes(total_income),
        'net_savings':    fmt_kes(net_savings),
        'net_savings_raw': float(net_savings),
        'tx_count':       tx_count,
        'income_count':   income_count,
        'net_positive':   net_positive,
        'savings_rate':   savings_rate,
        'total_saved':    fmt_kes(total_saved),
        'goals_count':    goals_count,
        'total_goal_tgt': fmt_kes(total_goal_tgt),
        'chart_labels':   json.dumps(chart_labels),
        'chart_amounts':  json.dumps(chart_amounts),
        'chart_colors':   json.dumps(chart_colors),
        'trend_labels':   json.dumps(trend_labels),
        'trend_expenses': json.dumps(trend_expenses),
        'trend_income':   json.dumps(trend_income),
        'recent_transactions': recent_transactions,
        'goals':          all_goals[:4],
        'all_goals':      all_goals,
        'active_page':    'dashboard',
        'current_month':  today.strftime('%B %Y'),
    }
    return render(request, 'finance/dashboard.html', context)


# ── EXPENSES ───────────────────────────────────
@login_required
def expenses(request):
    today      = date.today()
    filter_cat = request.GET.get('category', 'all')
    form       = ExpenseForm(initial={'date': today})

    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save(commit=False)
            expense.user = request.user
            expense.save()
            messages.success(request, 'Expense added successfully.')
            return redirect('expenses')

    qs = Expense.objects.filter(user=request.user)
    if filter_cat != 'all':
        qs = qs.filter(category=filter_cat)

    month_expenses = Expense.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    total_month    = month_expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    cat_breakdown  = list(month_expenses.values('category').annotate(total=Sum('amount')).order_by('-total'))
    for item in cat_breakdown:
        item['pct']   = round((float(item['total']) / float(total_month)) * 100) if total_month else 0
        item['color'] = CATEGORY_COLORS.get(item['category'], '#94a3b8')
        item['label'] = dict(CATEGORY_CHOICES).get(item['category'], item['category'])

    monthly_summary = []
    for i in range(3):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        t = Expense.objects.filter(user=request.user, date__year=y, date__month=m).aggregate(t=Sum('amount'))['t'] or 0
        monthly_summary.append({'label': date(y, m, 1).strftime('%B %Y'), 'total': fmt_kes(t)})

    context = {
        'form':            form,
        'expenses':        qs,
        'cat_breakdown':   cat_breakdown,
        'monthly_summary': monthly_summary,
        'filter_cat':      filter_cat,
        'category_choices': CATEGORY_CHOICES,
        'active_page':     'expenses',
        'current_month':   today.strftime('%B %Y'),
    }
    return render(request, 'finance/expenses.html', context)


@login_required
def edit_expense(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expense updated.')
            return redirect('expenses')
    else:
        form = ExpenseForm(instance=expense)

    context = {
        'form': form,
        'expense': expense,
        'active_page': 'expenses',
        'current_month': date.today().strftime('%B %Y'),
    }
    return render(request, 'finance/edit_expense.html', context)


@login_required
def delete_expense(request, pk):
    get_object_or_404(Expense, pk=pk, user=request.user).delete()
    messages.success(request, 'Expense deleted.')
    return redirect('expenses')


# ── SAVINGS ────────────────────────────────────
@login_required
def savings(request):
    today      = date.today()
    goal_form  = SavingGoalForm()
    entry_form = SavingEntryForm(user=request.user, initial={'date': today})

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_goal':
            goal_form = SavingGoalForm(request.POST)
            if goal_form.is_valid():
                goal = goal_form.save(commit=False)
                goal.user = request.user
                goal.save()
                messages.success(request, 'Saving goal created.')
                return redirect('savings')
        elif action == 'add_entry':
            entry_form = SavingEntryForm(request.POST, user=request.user)
            if entry_form.is_valid():
                entry_form.save()
                messages.success(request, 'Saving entry recorded.')
                return redirect('savings')

    # Calculate unspent money for current month
    month_expenses = Expense.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    month_income = Income.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    total_expense = month_expenses.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_income = month_income.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    unspent = total_income - total_expense
    unspent_positive = unspent > 0

    context = {
        'goal_form':       goal_form,
        'entry_form':      entry_form,
        'goals':           SavingGoal.objects.filter(user=request.user).prefetch_related('entries'),
        'entries':         SavingEntry.objects.filter(goal__user=request.user).select_related('goal'),
        'unspent_amount':  fmt_kes(unspent),
        'unspent_raw':     float(unspent),
        'unspent_positive': unspent_positive,
        'active_page':     'savings',
        'current_month':   today.strftime('%B %Y'),
    }
    return render(request, 'finance/savings.html', context)


@login_required
def edit_goal(request, pk):
    goal = get_object_or_404(SavingGoal, pk=pk, user=request.user)
    if request.method == 'POST':
        form = SavingGoalForm(request.POST, instance=goal)
        if form.is_valid():
            form.save()
            messages.success(request, 'Savings goal updated.')
            return redirect('savings')
    else:
        form = SavingGoalForm(instance=goal)

    context = {
        'form': form,
        'goal': goal,
        'active_page': 'savings',
        'current_month': date.today().strftime('%B %Y'),
    }
    return render(request, 'finance/edit_goal.html', context)


@login_required
def delete_goal(request, pk):
    get_object_or_404(SavingGoal, pk=pk, user=request.user).delete()
    messages.success(request, 'Goal deleted.')
    return redirect('savings')


@login_required
def delete_saving_entry(request, pk):
    get_object_or_404(SavingEntry, pk=pk, goal__user=request.user).delete()
    messages.success(request, 'Entry deleted.')
    return redirect('savings')


# ── HISTORY ────────────────────────────────────
@login_required
def history(request):
    today       = date.today()
    sel_year    = int(request.GET.get('year',  today.year))
    sel_month   = int(request.GET.get('month', today.month))
    type_filter = request.GET.get('type', 'all')

    items = []
    if type_filter in ('all', 'expense'):
        for e in Expense.objects.filter(user=request.user, date__year=sel_year, date__month=sel_month):
            items.append({'type':'expense','date':e.date,'label':e.description,'sub':e.get_category_display(),'amount':e.amount,'icon':e.icon,'color':e.color})
    if type_filter in ('all', 'saving'):
        for s in SavingEntry.objects.filter(goal__user=request.user, date__year=sel_year, date__month=sel_month).select_related('goal'):
            items.append({'type':'saving','date':s.date,'label':s.goal.name,'sub':s.note or 'Saving entry','amount':s.amount,'icon':'💰','color':'#34d399'})
    if type_filter in ('all', 'income'):
        for i in Income.objects.filter(user=request.user, date__year=sel_year, date__month=sel_month):
            items.append({'type':'income','date':i.date,'label':i.description,'sub':i.get_category_display(),'amount':i.amount,'icon':i.icon,'color':i.color})
    items.sort(key=lambda x: x['date'], reverse=True)

    total_exp = sum(i['amount'] for i in items if i['type'] == 'expense')
    total_sav = sum(i['amount'] for i in items if i['type'] == 'saving')
    total_inc = sum(i['amount'] for i in items if i['type'] == 'income')

    month_options = []
    for i in range(11, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        month_options.append({'year':y,'month':m,'label':date(y,m,1).strftime('%b %Y'),'active':(y==sel_year and m==sel_month)})

    context = {
        'items':         items,
        'month_options': month_options,
        'sel_year':      sel_year,
        'sel_month':     sel_month,
        'type_filter':   type_filter,
        'total_exp':     fmt_kes(total_exp),
        'total_sav':     fmt_kes(total_sav),
        'total_inc':     fmt_kes(total_inc),
        'item_count':    len(items),
        'active_page':   'history',
        'current_month': today.strftime('%B %Y'),
    }
    return render(request, 'finance/history.html', context)


# ── INCOME ─────────────────────────────────────
@login_required
def income(request):
    today = date.today()
    form  = IncomeForm(initial={'date': today})

    if request.method == 'POST':
        form = IncomeForm(request.POST)
        if form.is_valid():
            income_obj = form.save(commit=False)
            income_obj.user = request.user
            income_obj.save()
            messages.success(request, 'Income added successfully.')
            return redirect('income')

    month_income = Income.objects.filter(user=request.user, date__year=today.year, date__month=today.month)
    total_month  = month_income.aggregate(t=Sum('amount'))['t'] or Decimal('0')

    cat_breakdown = list(month_income.values('category').annotate(total=Sum('amount')).order_by('-total'))
    for item in cat_breakdown:
        item['pct']   = round((float(item['total']) / float(total_month)) * 100) if total_month else 0
        item['color'] = INCOME_CATEGORY_COLORS.get(item['category'], '#6366f1')
        item['label'] = dict(INCOME_CATEGORY_CHOICES).get(item['category'], item['category'])

    context = {
        'form':           form,
        'incomes':        Income.objects.filter(user=request.user),
        'cat_breakdown':  cat_breakdown,
        'total_month':    fmt_kes(total_month),
        'active_page':    'income',
        'current_month':  today.strftime('%B %Y'),
    }
    return render(request, 'finance/income.html', context)


@login_required
def edit_income(request, pk):
    income_obj = get_object_or_404(Income, pk=pk, user=request.user)
    if request.method == 'POST':
        form = IncomeForm(request.POST, instance=income_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Income updated.')
            return redirect('income')
    else:
        form = IncomeForm(instance=income_obj)

    context = {
        'form': form,
        'income': income_obj,
        'active_page': 'income',
        'current_month': date.today().strftime('%B %Y'),
    }
    return render(request, 'finance/edit_income.html', context)


@login_required
def delete_income(request, pk):
    get_object_or_404(Income, pk=pk, user=request.user).delete()
    messages.success(request, 'Income deleted.')
    return redirect('income')


# ── BUDGET ─────────────────────────────────────
@login_required
def budget(request):
    today = date.today()
    form  = BudgetForm(initial={'month': today.month, 'year': today.year})

    if request.method == 'POST':
        form = BudgetForm(request.POST)
        if form.is_valid():
            budget_obj = form.save(commit=False)
            budget_obj.user = request.user
            budget_obj.save()
            messages.success(request, 'Budget created.')
            return redirect('budget')

    budgets = Budget.objects.filter(user=request.user, year=today.year, month=today.month)

    # Get total budget vs actual
    total_budget = budgets.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_spent  = sum(b.spent for b in budgets)

    context = {
        'form':          form,
        'budgets':       budgets,
        'total_budget':  fmt_kes(total_budget),
        'total_spent':   fmt_kes(total_spent),
        'total_remain':  fmt_kes(total_budget - total_spent),
        'active_page':   'budget',
        'current_month': today.strftime('%B %Y'),
    }
    return render(request, 'finance/budget.html', context)


@login_required
def delete_budget(request, pk):
    get_object_or_404(Budget, pk=pk, user=request.user).delete()
    messages.success(request, 'Budget deleted.')
    return redirect('budget')


# ── RECURRING EXPENSES ─────────────────────────
@login_required
def recurring(request):
    today = date.today()
    form  = RecurringExpenseForm(initial={'start_date': today, 'is_active': True})

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add':
            form = RecurringExpenseForm(request.POST)
            if form.is_valid():
                recurring_obj = form.save(commit=False)
                recurring_obj.user = request.user
                recurring_obj.save()
                messages.success(request, 'Recurring expense created.')
                return redirect('recurring')
        elif action == 'process':
            # Process all active recurring expenses
            count = 0
            for rec in RecurringExpense.objects.filter(user=request.user, is_active=True):
                if rec.should_create_expense():
                    rec.create_expense()
                    count += 1
            messages.success(request, f'{count} expense(s) created from recurring expenses.')
            return redirect('recurring')

    context = {
        'form':          form,
        'recurring':     RecurringExpense.objects.filter(user=request.user),
        'active_page':   'recurring',
        'current_month': today.strftime('%B %Y'),
    }
    return render(request, 'finance/recurring.html', context)


@login_required
def delete_recurring(request, pk):
    get_object_or_404(RecurringExpense, pk=pk, user=request.user).delete()
    messages.success(request, 'Recurring expense deleted.')
    return redirect('recurring')


@login_required
def toggle_recurring(request, pk):
    rec = get_object_or_404(RecurringExpense, pk=pk, user=request.user)
    rec.is_active = not rec.is_active
    rec.save()
    status = 'activated' if rec.is_active else 'deactivated'
    messages.success(request, f'Recurring expense {status}.')
    return redirect('recurring')


# ── REPORTS ────────────────────────────────────
@login_required
def reports(request):
    import csv
    from django.http import HttpResponse

    today = date.today()
    export_type = request.GET.get('export')

    # Year-over-year comparison
    current_year_exp = Expense.objects.filter(user=request.user, date__year=today.year).aggregate(t=Sum('amount'))['t'] or 0
    last_year_exp    = Expense.objects.filter(user=request.user, date__year=today.year-1).aggregate(t=Sum('amount'))['t'] or 0
    current_year_inc = Income.objects.filter(user=request.user, date__year=today.year).aggregate(t=Sum('amount'))['t'] or 0
    last_year_inc    = Income.objects.filter(user=request.user, date__year=today.year-1).aggregate(t=Sum('amount'))['t'] or 0

    # Average monthly spending by category
    cat_avg = []
    for cat_code, cat_name in CATEGORY_CHOICES:
        total = Expense.objects.filter(user=request.user, category=cat_code).aggregate(t=Sum('amount'))['t'] or 0
        count = Expense.objects.filter(user=request.user, category=cat_code).count()
        avg   = total / count if count > 0 else 0
        if total > 0:
            cat_avg.append({'category': cat_name, 'total': total, 'avg': avg, 'color': CATEGORY_COLORS.get(cat_code, '#94a3b8')})
    cat_avg.sort(key=lambda x: x['total'], reverse=True)

    # Monthly breakdown for current year
    monthly_data = []
    for m in range(1, 13):
        exp = Expense.objects.filter(user=request.user, date__year=today.year, date__month=m).aggregate(t=Sum('amount'))['t'] or 0
        inc = Income.objects.filter(user=request.user, date__year=today.year, date__month=m).aggregate(t=Sum('amount'))['t'] or 0
        monthly_data.append({
            'month': date(today.year, m, 1).strftime('%B'),
            'expenses': float(exp),
            'income': float(inc),
            'net': float(inc - exp)
        })

    # Handle export
    if export_type == 'expenses_csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="expenses.csv"'
        writer = csv.writer(response)
        writer.writerow(['Date', 'Category', 'Description', 'Amount'])
        for e in Expense.objects.filter(user=request.user):
            writer.writerow([e.date, e.get_category_display(), e.description, e.amount])
        return response
    elif export_type == 'income_csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="income.csv"'
        writer = csv.writer(response)
        writer.writerow(['Date', 'Category', 'Description', 'Amount'])
        for i in Income.objects.filter(user=request.user):
            writer.writerow([i.date, i.get_category_display(), i.description, i.amount])
        return response

    context = {
        'current_year_exp': fmt_kes(current_year_exp),
        'last_year_exp':    fmt_kes(last_year_exp),
        'current_year_inc': fmt_kes(current_year_inc),
        'last_year_inc':    fmt_kes(last_year_inc),
        'cat_avg':          cat_avg,
        'monthly_data':     monthly_data,
        'monthly_labels':   json.dumps([d['month'] for d in monthly_data]),
        'monthly_expenses': json.dumps([d['expenses'] for d in monthly_data]),
        'monthly_income':   json.dumps([d['income'] for d in monthly_data]),
        'active_page':      'reports',
        'current_month':    today.strftime('%B %Y'),
    }
    return render(request, 'finance/reports.html', context)


# ── ANALYTICS ──────────────────────────────────
@login_required
def analytics(request):
    from datetime import timedelta
    from collections import defaultdict

    today = date.today()

    # Date range selection
    range_type = request.GET.get('range', '3m')
    if range_type == '1m':
        start_date = today - timedelta(days=30)
        range_label = 'Last 30 Days'
    elif range_type == '6m':
        start_date = today - timedelta(days=180)
        range_label = 'Last 6 Months'
    elif range_type == '1y':
        start_date = today - timedelta(days=365)
        range_label = 'Last Year'
    else:  # 3m default
        start_date = today - timedelta(days=90)
        range_label = 'Last 3 Months'

    expenses_in_range = Expense.objects.filter(user=request.user, date__gte=start_date, date__lte=today)
    income_in_range = Income.objects.filter(user=request.user, date__gte=start_date, date__lte=today)

    # Total spending and income in range
    total_spent = expenses_in_range.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_income = income_in_range.aggregate(t=Sum('amount'))['t'] or Decimal('0')
    total_count = expenses_in_range.count()
    income_count = income_in_range.count()
    avg_transaction = total_spent / total_count if total_count > 0 else Decimal('0')
    avg_income = total_income / income_count if income_count > 0 else Decimal('0')

    # Net calculations
    net_amount = total_income - total_spent
    net_positive = net_amount >= 0
    savings_rate = round((float(net_amount) / float(total_income)) * 100) if total_income > 0 else 0

    # Daily averages
    days_in_range = (today - start_date).days or 1
    daily_avg_expense = total_spent / days_in_range
    daily_avg_income = total_income / days_in_range

    # Top 5 spending categories
    top_categories = list(expenses_in_range.values('category').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')[:5])

    for cat in top_categories:
        cat['label'] = dict(CATEGORY_CHOICES).get(cat['category'], cat['category'])
        cat['color'] = CATEGORY_COLORS.get(cat['category'], '#94a3b8')
        cat['avg'] = cat['total'] / cat['count'] if cat['count'] > 0 else 0
        cat['pct'] = round((float(cat['total']) / float(total_spent)) * 100) if total_spent else 0

    # Top 5 income categories
    top_income_categories = list(income_in_range.values('category').annotate(
        total=Sum('amount'),
        count=Count('id')
    ).order_by('-total')[:5])

    for cat in top_income_categories:
        cat['label'] = dict(INCOME_CATEGORY_CHOICES).get(cat['category'], cat['category'])
        cat['color'] = INCOME_CATEGORY_COLORS.get(cat['category'], '#6366f1')
        cat['avg'] = cat['total'] / cat['count'] if cat['count'] > 0 else 0
        cat['pct'] = round((float(cat['total']) / float(total_income)) * 100) if total_income else 0

    # Spending by day of week
    day_of_week_data = defaultdict(lambda: {'total': 0, 'count': 0})
    for exp in expenses_in_range:
        day_name = exp.date.strftime('%A')
        day_of_week_data[day_name]['total'] += float(exp.amount)
        day_of_week_data[day_name]['count'] += 1

    day_order = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    day_labels = []
    day_amounts = []
    for day in day_order:
        day_labels.append(day[:3])
        day_amounts.append(day_of_week_data[day]['total'])

    # Month-over-month comparison (last 6 months) - Income vs Expenses
    monthly_comparison = []
    for i in range(5, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1

        month_start = date(y, m, 1)
        if m == 12:
            month_end = date(y + 1, 1, 1) - timedelta(days=1)
        else:
            month_end = date(y, m + 1, 1) - timedelta(days=1)

        month_expenses = Expense.objects.filter(user=request.user, date__gte=month_start, date__lte=month_end).aggregate(t=Sum('amount'))['t'] or 0
        month_income = Income.objects.filter(user=request.user, date__gte=month_start, date__lte=month_end).aggregate(t=Sum('amount'))['t'] or 0
        month_net = month_income - month_expenses

        # Calculate change from previous month
        if i < 5:
            prev_expenses = monthly_comparison[-1]['expenses'] if monthly_comparison else 0
            change = ((float(month_expenses) - float(prev_expenses)) / float(prev_expenses) * 100) if prev_expenses > 0 else 0
        else:
            change = 0

        monthly_comparison.append({
            'month': month_start.strftime('%B'),
            'month_short': month_start.strftime('%b'),
            'expenses': month_expenses,
            'income': month_income,
            'net': month_net,
            'net_positive': month_net >= 0,
            'change': round(change, 1),
            'increased': change > 0
        })

    # Category trends (last 3 months for top 3 categories)
    trend_months = []
    for i in range(2, -1, -1):
        m = today.month - i
        y = today.year
        while m <= 0:
            m += 12
            y -= 1
        trend_months.append({'month': m, 'year': y, 'label': date(y, m, 1).strftime('%b')})

    category_trends = {}
    top_3_cats = [cat['category'] for cat in top_categories[:3]]

    for cat in top_3_cats:
        cat_data = []
        for tm in trend_months:
            total = Expense.objects.filter(
                user=request.user,
                category=cat,
                date__year=tm['year'],
                date__month=tm['month']
            ).aggregate(t=Sum('amount'))['t'] or 0
            cat_data.append(float(total))
        category_trends[cat] = {
            'label': dict(CATEGORY_CHOICES).get(cat, cat),
            'data': cat_data,
            'color': CATEGORY_COLORS.get(cat, '#94a3b8')
        }

    # Top 10 individual expenses
    top_expenses = expenses_in_range.order_by('-amount')[:10]

    # Spending patterns - morning, afternoon, evening, night
    # For now, we'll use category-based patterns instead since we don't have time data

    # Insights generation
    insights = []

    # Insight 1: Surplus/Deficit and savings recommendation
    if net_positive and net_amount > 0:
        insights.append({
            'icon': '💰',
            'title': 'Unspent Surplus',
            'text': f"You have {fmt_kes(net_amount)} unspent ({savings_rate}% of income). Consider moving this to your savings goals!",
            'success': True
        })
    elif not net_positive:
        insights.append({
            'icon': '⚠️',
            'title': 'Budget Deficit',
            'text': f"You spent {fmt_kes(abs(net_amount))} more than you earned. Review your expenses to get back on track.",
            'warning': True
        })

    # Insight 2: Highest spending category
    if top_categories:
        top_cat = top_categories[0]
        insights.append({
            'icon': '📊',
            'title': 'Top Spending Category',
            'text': f"{top_cat['label']} accounts for {top_cat['pct']}% of your spending ({fmt_kes(top_cat['total'])})."
        })

    # Insight 3: Top income source
    if top_income_categories:
        top_inc = top_income_categories[0]
        insights.append({
            'icon': '💼',
            'title': 'Primary Income Source',
            'text': f"{top_inc['label']} accounts for {top_inc['pct']}% of your income ({fmt_kes(top_inc['total'])})."
        })

    # Insight 4: Day of week spending
    if day_amounts:
        max_day_idx = day_amounts.index(max(day_amounts))
        max_day = day_order[max_day_idx]
        insights.append({
            'icon': '📅',
            'title': 'Peak Spending Day',
            'text': f"You spend most on {max_day}s with an average of {fmt_kes(day_of_week_data[max_day]['total'] / max(day_of_week_data[max_day]['count'], 1))} per transaction."
        })

    # Insight 5: Month-over-month trend
    if len(monthly_comparison) >= 2:
        latest = monthly_comparison[-1]
        if latest['increased']:
            insights.append({
                'icon': '📈',
                'title': 'Spending Increased',
                'text': f"Your spending increased by {abs(latest['change'])}% from last month. Consider reviewing your budget.",
                'warning': True
            })
        else:
            insights.append({
                'icon': '📉',
                'title': 'Great Job!',
                'text': f"Your spending decreased by {abs(latest['change'])}% from last month. Keep it up!",
                'success': True
            })

    # Get savings goals for transfer
    savings_goals = SavingGoal.objects.filter(user=request.user)

    context = {
        'range_type':            range_type,
        'range_label':           range_label,
        'total_spent':           fmt_kes(total_spent),
        'total_income':          fmt_kes(total_income),
        'net_amount':            fmt_kes(net_amount),
        'net_amount_raw':        float(net_amount),
        'net_positive':          net_positive,
        'savings_rate':          savings_rate,
        'total_count':           total_count,
        'income_count':          income_count,
        'avg_transaction':       fmt_kes(avg_transaction),
        'avg_income':            fmt_kes(avg_income),
        'daily_avg_expense':     fmt_kes(daily_avg_expense),
        'daily_avg_income':      fmt_kes(daily_avg_income),
        'top_categories':        top_categories,
        'top_income_categories': top_income_categories,
        'day_labels':            json.dumps(day_labels),
        'day_amounts':           json.dumps(day_amounts),
        'monthly_comparison':    monthly_comparison,
        'monthly_labels':        json.dumps([m['month_short'] for m in monthly_comparison]),
        'monthly_expenses':      json.dumps([float(m['expenses']) for m in monthly_comparison]),
        'monthly_income':        json.dumps([float(m['income']) for m in monthly_comparison]),
        'monthly_net':           json.dumps([float(m['net']) for m in monthly_comparison]),
        'trend_months_labels':   json.dumps([tm['label'] for tm in trend_months]),
        'category_trends':       category_trends,
        'top_expenses':          top_expenses,
        'insights':              insights,
        'savings_goals':         savings_goals,
        'active_page':           'analytics',
        'current_month':         today.strftime('%B %Y'),
    }
    return render(request, 'finance/analytics.html', context)


@login_required
def transfer_to_savings(request):
    """Transfer unspent money to savings goal"""
    if request.method == 'POST':
        goal_id = request.POST.get('goal_id')
        amount = request.POST.get('amount')

        if not goal_id or not amount:
            messages.error(request, 'Please select a savings goal and amount.')
            return redirect('analytics')

        try:
            goal = get_object_or_404(SavingGoal, pk=goal_id, user=request.user)
            amount = Decimal(amount)

            if amount <= 0:
                messages.error(request, 'Amount must be greater than zero.')
                return redirect('analytics')

            # Create savings entry
            SavingEntry.objects.create(
                goal=goal,
                amount=amount,
                note='Auto-transfer from unspent surplus',
                date=date.today()
            )

            messages.success(request, f'Successfully transferred {fmt_kes(amount)} to {goal.name}!')
            return redirect('savings')

        except Exception as e:
            messages.error(request, f'Error transferring to savings: {str(e)}')
            return redirect('analytics')

    return redirect('analytics')


# ── EXPECTED INCOME ────────────────────────────
@login_required
def expected_income(request):
    """Manage expected incomes"""
    today = date.today()
    form = ExpectedIncomeForm(initial={'expected_date': today})

    if request.method == 'POST':
        form = ExpectedIncomeForm(request.POST)
        if form.is_valid():
            expected = form.save(commit=False)
            expected.user = request.user
            expected.save()
            messages.success(request, 'Expected income added.')
            return redirect('expected_income')

    # Get all expected incomes grouped by status
    pending_expected = ExpectedIncome.objects.filter(user=request.user, is_received=False)
    received_expected = ExpectedIncome.objects.filter(user=request.user, is_received=True)

    # Calculate totals
    total_pending = pending_expected.aggregate(t=Sum('expected_amount'))['t'] or Decimal('0')
    total_received = received_expected.aggregate(t=Sum('actual_amount'))['t'] or Decimal('0')

    # Get overdue items
    overdue = [exp for exp in pending_expected if exp.is_overdue]
    upcoming = [exp for exp in pending_expected if not exp.is_overdue]

    context = {
        'form': form,
        'pending': upcoming,
        'overdue': overdue,
        'received': received_expected[:10],  # Last 10 received
        'total_pending': fmt_kes(total_pending),
        'total_received': fmt_kes(total_received),
        'active_page': 'expected_income',
        'current_month': today.strftime('%B %Y'),
    }
    return render(request, 'finance/expected_income.html', context)


@login_required
def mark_income_received(request, pk):
    """Mark expected income as received and create actual income entry"""
    expected = get_object_or_404(ExpectedIncome, pk=pk, user=request.user)

    if request.method == 'POST':
        actual_amount = request.POST.get('actual_amount')
        received_date = request.POST.get('received_date')

        try:
            amount = Decimal(actual_amount) if actual_amount else expected.expected_amount
            rec_date = date.fromisoformat(received_date) if received_date else date.today()

            # Mark as received and create income entry
            expected.mark_as_received(actual_amount=amount, received_date=rec_date)
            messages.success(request, f'Marked as received and added to income!')
            return redirect('expected_income')
        except Exception as e:
            messages.error(request, f'Error: {str(e)}')
            return redirect('expected_income')

    return redirect('expected_income')


@login_required
def edit_expected_income(request, pk):
    """Edit expected income"""
    expected = get_object_or_404(ExpectedIncome, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ExpectedIncomeForm(request.POST, instance=expected)
        if form.is_valid():
            form.save()
            messages.success(request, 'Expected income updated.')
            return redirect('expected_income')
    else:
        form = ExpectedIncomeForm(instance=expected)

    context = {
        'form': form,
        'expected': expected,
        'active_page': 'expected_income',
        'current_month': date.today().strftime('%B %Y'),
    }
    return render(request, 'finance/edit_expected_income.html', context)


@login_required
def delete_expected_income(request, pk):
    """Delete expected income"""
    get_object_or_404(ExpectedIncome, pk=pk, user=request.user).delete()
    messages.success(request, 'Expected income deleted.')
    return redirect('expected_income')


# ── AUTHENTICATION ─────────────────────────────
def register(request):
    """User registration"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Welcome {user.username}! Your account has been created.')
            return redirect('dashboard')
    else:
        form = UserCreationForm()

    return render(request, 'finance/register.html', {'form': form})


def login_view(request):
    """User login"""
    if request.user.is_authenticated:
        return redirect('dashboard')

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                next_url = request.GET.get('next', 'dashboard')
                return redirect(next_url)
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()

    return render(request, 'finance/login.html', {'form': form})


def logout_view(request):
    """User logout"""
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')
