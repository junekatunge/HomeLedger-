from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User


CATEGORY_CHOICES = [
    ('shopping',    '🛒 Shopping'),
    ('rent',        '🏠 Rent / Mortgage'),
    ('water',       '💧 Water'),
    ('electricity', '⚡ Electricity'),
    ('internet',    '📡 Internet'),
    ('transport',   '🚗 Transport'),
    ('food',        '🍽 Food & Dining'),
    ('health',      '💊 Health'),
    ('education',   '📚 Education'),
    ('other',       '📦 Other'),
]

INCOME_CATEGORY_CHOICES = [
    ('salary',     '💼 Salary'),
    ('freelance',  '💻 Freelance'),
    ('business',   '🏢 Business'),
    ('investment', '📈 Investment'),
    ('rental',     '🏘 Rental Income'),
    ('gift',       '🎁 Gift'),
    ('other',      '💰 Other'),
]

INCOME_CATEGORY_COLORS = {
    'salary':     '#10b981',
    'freelance':  '#3b82f6',
    'business':   '#8b5cf6',
    'investment': '#f59e0b',
    'rental':     '#ec4899',
    'gift':       '#06b6d4',
    'other':      '#6366f1',
}

CATEGORY_COLORS = {
    'shopping':    '#60a5fa',
    'rent':        '#a78bfa',
    'water':       '#38bdf8',
    'electricity': '#fbbf24',
    'internet':    '#34d399',
    'transport':   '#f87171',
    'food':        '#fb923c',
    'health':      '#e879f9',
    'education':   '#2dd4bf',
    'other':       '#94a3b8',
}


class Expense(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expenses')
    category    = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    description = models.CharField(max_length=255)
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    date        = models.DateField(default=timezone.now)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_category_display()} — {self.description} ({self.amount})"

    @property
    def color(self):
        return CATEGORY_COLORS.get(self.category, '#94a3b8')

    @property
    def icon(self):
        icons = {
            'shopping': '🛒', 'rent': '🏠', 'water': '💧',
            'electricity': '⚡', 'internet': '📡', 'transport': '🚗',
            'food': '🍽', 'health': '💊', 'education': '📚', 'other': '📦',
        }
        return icons.get(self.category, '📦')


class SavingGoal(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='saving_goals')
    name        = models.CharField(max_length=100)
    target      = models.DecimalField(max_digits=12, decimal_places=2)
    target_date = models.DateField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    @property
    def total_saved(self):
        return self.entries.aggregate(total=models.Sum('amount'))['total'] or 0

    @property
    def percentage(self):
        if self.target <= 0:
            return 0
        return min(100, round((float(self.total_saved) / float(self.target)) * 100))

    @property
    def days_left(self):
        if not self.target_date:
            return None
        from datetime import date
        return (self.target_date - date.today()).days


class SavingEntry(models.Model):
    goal       = models.ForeignKey(SavingGoal, on_delete=models.CASCADE, related_name='entries')
    amount     = models.DecimalField(max_digits=12, decimal_places=2)
    note       = models.CharField(max_length=255, blank=True)
    date       = models.DateField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.goal.name} — {self.amount}"


class Income(models.Model):
    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='incomes')
    category    = models.CharField(max_length=20, choices=INCOME_CATEGORY_CHOICES, default='other')
    description = models.CharField(max_length=255)
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    date        = models.DateField(default=timezone.now)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-created_at']

    def __str__(self):
        return f"{self.get_category_display()} — {self.description} ({self.amount})"

    @property
    def color(self):
        return INCOME_CATEGORY_COLORS.get(self.category, '#6366f1')

    @property
    def icon(self):
        icons = {
            'salary': '💼', 'freelance': '💻', 'business': '🏢',
            'investment': '📈', 'rental': '🏘', 'gift': '🎁', 'other': '💰',
        }
        return icons.get(self.category, '💰')


class Budget(models.Model):
    user     = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    amount   = models.DecimalField(max_digits=12, decimal_places=2)
    month    = models.IntegerField()  # 1-12
    year     = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-year', '-month']
        unique_together = ['user', 'category', 'month', 'year']

    def __str__(self):
        return f"{self.get_category_display()} — {self.year}-{self.month:02d} (Budget: {self.amount})"

    @property
    def spent(self):
        from datetime import date
        total = Expense.objects.filter(
            user=self.user,
            category=self.category,
            date__year=self.year,
            date__month=self.month
        ).aggregate(total=models.Sum('amount'))['total'] or 0
        return total

    @property
    def remaining(self):
        return self.amount - self.spent

    @property
    def percentage(self):
        if self.amount <= 0:
            return 0
        return min(100, round((float(self.spent) / float(self.amount)) * 100))

    @property
    def is_exceeded(self):
        return self.spent > self.amount


class RecurringExpense(models.Model):
    FREQUENCY_CHOICES = [
        ('daily',    'Daily'),
        ('weekly',   'Weekly'),
        ('monthly',  'Monthly'),
        ('yearly',   'Yearly'),
    ]

    user        = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recurring_expenses')
    category    = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')
    description = models.CharField(max_length=255)
    amount      = models.DecimalField(max_digits=12, decimal_places=2)
    frequency   = models.CharField(max_length=10, choices=FREQUENCY_CHOICES, default='monthly')
    start_date  = models.DateField()
    end_date    = models.DateField(null=True, blank=True)
    last_created = models.DateField(null=True, blank=True)
    is_active   = models.BooleanField(default=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.description} — {self.get_frequency_display()} ({self.amount})"

    def should_create_expense(self, check_date=None):
        """Check if a new expense should be created for the given date"""
        from datetime import date, timedelta

        if not self.is_active:
            return False

        if check_date is None:
            check_date = date.today()

        if check_date < self.start_date:
            return False

        if self.end_date and check_date > self.end_date:
            return False

        if not self.last_created:
            return True

        delta = (check_date - self.last_created).days

        if self.frequency == 'daily' and delta >= 1:
            return True
        elif self.frequency == 'weekly' and delta >= 7:
            return True
        elif self.frequency == 'monthly' and delta >= 28:
            return True
        elif self.frequency == 'yearly' and delta >= 365:
            return True

        return False

    def create_expense(self):
        """Create an expense from this recurring expense"""
        from datetime import date
        expense = Expense.objects.create(
            user=self.user,
            category=self.category,
            description=self.description,
            amount=self.amount,
            date=date.today()
        )
        self.last_created = date.today()
        self.save()
        return expense


class ExpectedIncome(models.Model):
    user            = models.ForeignKey(User, on_delete=models.CASCADE, related_name='expected_incomes')
    category        = models.CharField(max_length=20, choices=INCOME_CATEGORY_CHOICES, default='other')
    description     = models.CharField(max_length=255)
    expected_amount = models.DecimalField(max_digits=12, decimal_places=2)
    expected_date   = models.DateField()
    is_received     = models.BooleanField(default=False)
    actual_amount   = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    received_date   = models.DateField(null=True, blank=True)
    notes           = models.TextField(blank=True)
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['expected_date', '-created_at']

    def __str__(self):
        status = "Received" if self.is_received else "Pending"
        return f"{self.description} — {self.expected_amount} ({status})"

    @property
    def is_overdue(self):
        """Check if expected income is overdue"""
        if self.is_received:
            return False
        from datetime import date
        return date.today() > self.expected_date

    @property
    def days_until(self):
        """Days until expected date"""
        from datetime import date
        return (self.expected_date - date.today()).days

    def mark_as_received(self, actual_amount=None, received_date=None):
        """Mark expected income as received and optionally create Income entry"""
        from datetime import date
        self.is_received = True
        self.actual_amount = actual_amount or self.expected_amount
        self.received_date = received_date or date.today()
        self.save()

        # Create actual income entry
        income = Income.objects.create(
            user=self.user,
            category=self.category,
            description=self.description,
            amount=self.actual_amount,
            date=self.received_date
        )
        return income
