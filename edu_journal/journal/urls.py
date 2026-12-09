from django.contrib.auth import views as auth_views
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='home'),
    path('about/', views.about, name='about'),
    path('accounts/register/', views.register, name='register'),
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(template_name='journal/login.html'),
        name='login',
    ),
    path(
        'accounts/logout/',
        auth_views.LogoutView.as_view(next_page='home'),
        name='logout',
    ),
    path('attendance/', views.attendance_list, name='attendance_list'),
    path('attendance/add/', views.add_attendance, name='attendance_add'),
    path('contacts/', views.contacts, name='contacts'),
    path('profile/', views.profile, name='profile'),
    path('my-attendance/', views.my_attendance, name='my_attendance'),
    path('teacher-panel/', views.teacher_panel, name='teacher_panel'),
    path('attendance/stats/', views.attendance_stats,
        name='attendance_stats'),
    path('attendance/groups/', views.group_stats, name='group_stats'),
    path('attendance/high-absences/', views.high_absences, name='high_absences'),



]