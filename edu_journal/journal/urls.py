from django.contrib.auth import views as auth_views
from django.urls import path
from . import views
from .forms import LoginForm

urlpatterns = [
    path('', views.index, name='home'),
    path('about/', views.about, name='about'),
    path('accounts/register/', views.register, name='register'),
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(
            template_name='journal/login.html',
            authentication_form=LoginForm,
            redirect_authenticated_user=True,
        ),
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
    path('api/women/', views.api_women, name='api_women'),
    path('profile/', views.profile, name='profile'),
    path('my-attendance/', views.my_attendance, name='my_attendance'),
    path('teacher-panel/', views.teacher_panel, name='teacher_panel'),
    path('attendance/stats/', views.attendance_stats,
        name='attendance_stats'),
    path('attendance/groups/', views.group_stats, name='group_stats'),
    path('attendance/high-absences/', views.high_absences, name='high_absences'),
    path('teacher/groups/', views.teacher_groups, name='teacher_groups'),
    path('teacher/groups/<int:group_id>/students/', views.teacher_group_students, name='teacher_group_students'),
    path('teacher/lessons/', views.teacher_lessons, name='teacher_lessons'),
    path('teacher/lessons/<int:lesson_id>/attendance/', views.teacher_lesson_attendance, name='teacher_lesson_attendance'),
    path('teacher/lessons/<int:lesson_id>/attendance/add/', views.teacher_lesson_attendance_add, name='teacher_lesson_attendance_add'),
    path('teacher/reports/subjects/', views.subject_group_absences, name='subject_group_absences'),
    path('teacher/export/csv/', views.export_attendance_csv, name='export_attendance_csv'),
    path('student/attendance/', views.student_attendance, name='student_attendance'),




]