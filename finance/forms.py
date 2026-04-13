from django import forms
from .models import Expense, SavingGoal, SavingEntry, Income, Budget, RecurringExpense, ExpectedIncome


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ['category', 'description', 'amount', 'date']
        widgets = {
            'category':    forms.Select(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Naivas groceries, KPLC bill…'}),
            'amount':      forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'date':        forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class SavingGoalForm(forms.ModelForm):
    class Meta:
        model = SavingGoal
        fields = ['name', 'target', 'target_date']
        widgets = {
            'name':        forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Emergency Fund, Vacation…'}),
            'target':      forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'target_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class SavingEntryForm(forms.ModelForm):
    class Meta:
        model = SavingEntry
        fields = ['goal', 'amount', 'note', 'date']
        widgets = {
            'goal':   forms.Select(attrs={'class': 'form-control'}),
            'amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'note':   forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. January contribution'}),
            'date':   forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['goal'].queryset = SavingGoal.objects.filter(user=user)


class IncomeForm(forms.ModelForm):
    class Meta:
        model = Income
        fields = ['category', 'description', 'amount', 'date']
        widgets = {
            'category':    forms.Select(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. January salary, Freelance project…'}),
            'amount':      forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'date':        forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class BudgetForm(forms.ModelForm):
    class Meta:
        model = Budget
        fields = ['category', 'amount', 'month', 'year']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control'}),
            'amount':   forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'month':    forms.NumberInput(attrs={'class': 'form-control', 'min': '1', 'max': '12'}),
            'year':     forms.NumberInput(attrs={'class': 'form-control', 'min': '2020'}),
        }


class RecurringExpenseForm(forms.ModelForm):
    class Meta:
        model = RecurringExpense
        fields = ['category', 'description', 'amount', 'frequency', 'start_date', 'end_date', 'is_active']
        widgets = {
            'category':    forms.Select(attrs={'class': 'form-control'}),
            'description': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Netflix subscription, Monthly rent…'}),
            'amount':      forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'frequency':   forms.Select(attrs={'class': 'form-control'}),
            'start_date':  forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date':    forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'is_active':   forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class ExpectedIncomeForm(forms.ModelForm):
    class Meta:
        model = ExpectedIncome
        fields = ['category', 'description', 'expected_amount', 'expected_date', 'notes']
        widgets = {
            'category':        forms.Select(attrs={'class': 'form-control'}),
            'description':     forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. Freelance payment, Bonus…'}),
            'expected_amount': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': '0.00', 'min': '0', 'step': '0.01'}),
            'expected_date':   forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'notes':           forms.Textarea(attrs={'class': 'form-control', 'rows': 2, 'placeholder': 'Optional notes…'}),
        }
