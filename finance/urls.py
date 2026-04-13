from django.urls import path
from . import views

urlpatterns = [
    # Authentication
    path('register/',                       views.register,           name='register'),
    path('login/',                          views.login_view,         name='login'),
    path('logout/',                         views.logout_view,        name='logout'),

    # Main pages
    path('',                                views.dashboard,          name='dashboard'),
    path('expenses/',                       views.expenses,           name='expenses'),
    path('expenses/edit/<int:pk>/',         views.edit_expense,       name='edit_expense'),
    path('expenses/delete/<int:pk>/',       views.delete_expense,     name='delete_expense'),
    path('income/',                         views.income,             name='income'),
    path('income/edit/<int:pk>/',           views.edit_income,        name='edit_income'),
    path('income/delete/<int:pk>/',         views.delete_income,      name='delete_income'),
    path('budget/',                         views.budget,             name='budget'),
    path('budget/delete/<int:pk>/',         views.delete_budget,      name='delete_budget'),
    path('recurring/',                      views.recurring,          name='recurring'),
    path('recurring/delete/<int:pk>/',      views.delete_recurring,   name='delete_recurring'),
    path('recurring/toggle/<int:pk>/',      views.toggle_recurring,   name='toggle_recurring'),
    path('savings/',                        views.savings,            name='savings'),
    path('savings/goal/edit/<int:pk>/',     views.edit_goal,          name='edit_goal'),
    path('savings/goal/delete/<int:pk>/',   views.delete_goal,        name='delete_goal'),
    path('savings/entry/delete/<int:pk>/',  views.delete_saving_entry, name='delete_saving_entry'),
    path('reports/',                        views.reports,            name='reports'),
    path('analytics/',                      views.analytics,          name='analytics'),
    path('analytics/transfer-to-savings/',  views.transfer_to_savings, name='transfer_to_savings'),
    path('history/',                        views.history,            name='history'),
    path('expected-income/',                views.expected_income,    name='expected_income'),
    path('expected-income/edit/<int:pk>/',  views.edit_expected_income, name='edit_expected_income'),
    path('expected-income/mark-received/<int:pk>/', views.mark_income_received, name='mark_income_received'),
    path('expected-income/delete/<int:pk>/', views.delete_expected_income, name='delete_expected_income'),
]
