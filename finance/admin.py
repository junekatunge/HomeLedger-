from django.contrib import admin
from .models import Expense, SavingGoal, SavingEntry, Income, Budget, RecurringExpense, ExpectedIncome

@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display  = ['description', 'category', 'amount', 'date']
    list_filter   = ['category', 'date']
    search_fields = ['description']

@admin.register(SavingGoal)
class SavingGoalAdmin(admin.ModelAdmin):
    list_display = ['name', 'target', 'target_date', 'total_saved', 'percentage']

@admin.register(SavingEntry)
class SavingEntryAdmin(admin.ModelAdmin):
    list_display  = ['goal', 'amount', 'note', 'date']
    list_filter   = ['goal']

@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display  = ['description', 'category', 'amount', 'date']
    list_filter   = ['category', 'date']
    search_fields = ['description']

@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display  = ['category', 'amount', 'month', 'year', 'spent', 'remaining', 'percentage']
    list_filter   = ['category', 'year', 'month']

@admin.register(RecurringExpense)
class RecurringExpenseAdmin(admin.ModelAdmin):
    list_display  = ['description', 'category', 'amount', 'frequency', 'start_date', 'is_active']
    list_filter   = ['category', 'frequency', 'is_active']
    search_fields = ['description']
    actions       = ['create_expenses_for_selected']

    def create_expenses_for_selected(self, request, queryset):
        count = 0
        for recurring in queryset:
            if recurring.should_create_expense():
                recurring.create_expense()
                count += 1
        self.message_user(request, f'{count} expense(s) created from recurring expenses.')
    create_expenses_for_selected.short_description = 'Create expenses for selected recurring items'

@admin.register(ExpectedIncome)
class ExpectedIncomeAdmin(admin.ModelAdmin):
    list_display  = ['description', 'category', 'expected_amount', 'expected_date', 'is_received', 'is_overdue']
    list_filter   = ['category', 'is_received', 'expected_date']
    search_fields = ['description']
    actions       = ['mark_as_received']

    def mark_as_received(self, request, queryset):
        count = 0
        for expected in queryset.filter(is_received=False):
            expected.mark_as_received()
            count += 1
        self.message_user(request, f'{count} expected income(s) marked as received and added to income.')
    mark_as_received.short_description = 'Mark selected as received'
