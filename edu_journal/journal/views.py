from django.contrib.auth import login
from django.shortcuts import redirect, render
from .forms import AttendanceForm, RegisterForm, PeriodForm
from .models import Attendance, Group, Student
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Count, Q
from .decorators import teacher_required
import csv
import json
from urllib.error import HTTPError, URLError
from urllib.request import urlopen
from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from .decorators import student_required
from .forms import LessonAttendanceForm, LessonFilterForm
from .models import Lesson


menu = [
    {'title': 'Главная', 'url': 'home'},
    {'title': 'О системе', 'url': 'about'},
    {'title': 'Контакты', 'url': 'contacts'}, 
]

def index(request):
    context = {
        'welcome': 'Добро пожаловать в систему!',
        'menu': menu,
    }
    return render(request, 'journal/index.html', context)

def about(request):
    return render(request, 'journal/about.html', {'menu': menu})

def contacts(request):
    return render(request, 'journal/contacts.html', {'menu': menu})

def register(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                if 'group' in form.cleaned_data and form.cleaned_data['group']:
                    Student.objects.create(
                        name=user.get_full_name() or user.username,
                        group=form.cleaned_data['group'],
                        user_profile=user,
                        last_name=user.last_name,
                        first_name=user.first_name,
                    )
            login(request, user)
            return redirect('home')
    else:
        form = RegisterForm()
    return render(request, 'journal/register.html', {'form': form, 'menu': menu})



@teacher_required
def add_attendance(request):
    if request.method == 'POST':
        form = AttendanceForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('attendance_list') 
    else:
        form = AttendanceForm()

    return render(
        request,
        'journal/add_attendance.html',
        {'form': form, 'menu': menu},
    )

@login_required
def attendance_list(request):
    attendances = Attendance.objects.select_related('student', 'student__group')
    if not request.user.is_teacher():
        attendances = attendances.filter(student__user_profile=request.user)
    return render(
        request, 
        'journal/attendance_list.html', 
        {'attendances': attendances, 'menu': menu}
    )
@login_required
def profile(request):
    if request.user.is_teacher():
        return redirect('home')
    student = (
        request.user.student_profile
        if request.user.is_student() else None
    )
    return render(
        request,
        'journal/profile.html',
        {'student': student,'menu': menu},
    )




@login_required
def my_attendance(request):
    if request.user.is_teacher():
        return redirect('home')
    if not request.user.is_student():
        raise PermissionDenied
    
    student_profile = request.user.student_profile
    attendances = Attendance.objects.filter(student=student_profile).order_by('-date')
    return render(
        request, 
        'journal/my_attendance.html', 
        {'attendances': attendances, 'menu': menu}
    )
@teacher_required
def teacher_panel(request):
    return render(
        request, 
        'journal/teacher_panel.html', 
        {'menu': menu}
    )

@teacher_required
def attendance_stats(request):
    period_form = PeriodForm(request.GET)
    stats = Student.objects.select_related('group')

    if period_form.is_valid():
        start_date = period_form.cleaned_data.get('start_date')
        end_date = period_form.cleaned_data.get('end_date')

        date_filter = Q()
        if start_date:
            date_filter &= Q(attendance__date__gte=start_date)
        if end_date:
            date_filter &= Q(attendance__date__lte=end_date)

        stats = stats.annotate(
            total=Count('attendance', filter=date_filter),
            attended=Count(
                'attendance',
                filter=date_filter & Q(attendance__present=True),
            ),
            absences=Count(
                'attendance',
                filter=date_filter & Q(attendance__present=False),
            ),
        ).order_by('-absences', 'name', 'pk')
    else:
        # При ошибках валидации периода результаты не выводим.
        stats = stats.none()

    for student in stats:
        student.attendance_percent = (  # type: ignore
            student.attended * 100 / student.total  # type: ignore
            if student.total else None  # type: ignore
        )

    return render(
        request,
        'journal/stats.html',
        {'stats': stats, 'period_form': period_form, 'menu': menu},
    )

@teacher_required
def high_absences(request):
    sort = request.GET.get('sort', 'absences')
    order = ('name', 'pk') if sort == 'name' else ('-absences', 'name', 'pk')

    stats = (
        Student.objects.select_related('group')
        .annotate(
            total=Count('attendance'),
            attended=Count('attendance', filter=Q(attendance__present=True)),
            absences=Count('attendance', filter=Q(attendance__present=False)),
        )
        .filter(absences__gt=5)
        .order_by(*order)
    )

    for student in stats:
        student.attendance_percent = student.attended * 100 / student.total if student.total else None  # type: ignore

    return render(
        request,
        'journal/high_absences.html',
        {'stats': stats, 'sort': sort, 'menu': menu},
    )

@teacher_required
def group_stats(request):
    groups = (
        Group.objects.annotate(
            student_count=Count('student', distinct=True),
            present_count=Count(
                'student__attendance',
                filter=Q(student__attendance__present=True),
            ),
        )
        .order_by('name', 'pk')
    )
    return render(
        request, 
        'journal/group_stats.html', 
        {'group_stats': groups, 'menu': menu}
    )
@teacher_required
def teacher_groups(request):
    teacher = request.user.teacher_profile
    groups = Group.objects.filter(lessons__teacher=teacher).distinct().order_by('name', 'pk')
    page_obj = Paginator(groups, 10).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_groups.html', {'page_obj': page_obj, 'menu': menu})

@teacher_required
def teacher_group_students(request, group_id):
    teacher = request.user.teacher_profile
    allowed = Group.objects.filter(lessons__teacher=teacher).distinct()
    group = get_object_or_404(allowed, pk=group_id)
    students = Student.objects.filter(group=group).select_related('user_profile').order_by('name', 'pk')
    page_obj = Paginator(students, 20).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_group_students.html', {'group': group, 'page_obj': page_obj, 'menu': menu})

@teacher_required
def teacher_lessons(request):
    teacher = request.user.teacher_profile
    lessons = (
        Lesson.objects.filter(teacher=teacher)
        .select_related('group', 'subject', 'lesson_type', 'period')
        .order_by('-date', 'pk')
    )
    filter_form = LessonFilterForm(request.GET, teacher=teacher)
    if filter_form.is_valid():
        if filter_form.cleaned_data.get('subject'):
            lessons = lessons.filter(subject=filter_form.cleaned_data['subject'])
        if filter_form.cleaned_data.get('period'):
            lessons = lessons.filter(period=filter_form.cleaned_data['period'])

    page_obj = Paginator(lessons, 15).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_lessons.html', {'page_obj': page_obj, 'filter_form': filter_form, 'menu': menu})

@teacher_required
def teacher_lesson_attendance(request, lesson_id):
    teacher = request.user.teacher_profile
    lesson = get_object_or_404(Lesson.objects.select_related('group', 'subject'), pk=lesson_id, teacher=teacher)
    records = Attendance.objects.filter(lesson=lesson).select_related('student', 'status').order_by('student__name', 'pk')
    page_obj = Paginator(records, 30).get_page(request.GET.get('page'))
    return render(request, 'journal/teacher_lesson_attendance.html', {'lesson': lesson, 'page_obj': page_obj, 'menu': menu})

@teacher_required
def teacher_lesson_attendance_add(request, lesson_id):
    teacher = request.user.teacher_profile
    lesson = get_object_or_404(Lesson.objects.select_related('group', 'subject'), pk=lesson_id, teacher=teacher)
    if request.method == 'POST':
        form = LessonAttendanceForm(request.POST, lesson=lesson)
        if form.is_valid():
            record = form.save(commit=False)
            record.lesson = lesson
            record.date = lesson.date
            record.changed_by = request.user
            record.save()
            return redirect('teacher_lesson_attendance', lesson_id=lesson.pk)
    else:
        form = LessonAttendanceForm(lesson=lesson)
    return render(request, 'journal/teacher_lesson_attendance_add.html', {'lesson': lesson, 'form': form, 'menu': menu})

@teacher_required
def subject_group_absences(request):
    teacher = request.user.teacher_profile
    report = (
        Lesson.objects.filter(teacher=teacher)
        .values('subject__name', 'group__name')
        .annotate(
            lessons_count=Count('id', distinct=True),
            absences_count=Count('attendance_records', filter=Q(attendance_records__present=False)),
            presents_count=Count('attendance_records', filter=Q(attendance_records__present=True)),
        )
        .order_by('subject__name', 'group__name')
    )
    return render(request, 'journal/subject_group_absences.html', {'report': report, 'menu': menu})

@teacher_required
def export_attendance_csv(request):
    teacher = request.user.teacher_profile
    records = (
        Attendance.objects.filter(lesson__teacher=teacher)
        .select_related('student', 'student__group', 'lesson__subject', 'status')
        .order_by('-date', 'student__name', 'pk')
    )
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="attendance_export.csv"'
    # Один BOM в начале файла, чтобы Excel корректно открыл UTF-8.
    response.write('\ufeff')

    def clean_cell(val):
        text = '' if val is None else str(val)
        stripped = text.lstrip()
        if stripped.startswith(('=', '+', '-', '@')) and stripped != '-':
            return "'" + text
        return text

    writer = csv.writer(response, delimiter=';')
    writer.writerow(['Дата', 'Дисциплина', 'Группа', 'Студент', 'Присутствовал', 'Уточнённый статус'])
    for r in records:
        writer.writerow([
            clean_cell(r.date.strftime('%d.%m.%Y')),
            clean_cell(r.lesson.subject.name if r.lesson else 'Архивная запись'),
            clean_cell(r.student.group.name),
            clean_cell(r.student.name),
            clean_cell('Да' if r.present else 'Нет'),
            clean_cell(r.status.name if r.status else '-'),
        ])
    return response

@student_required
def student_attendance(request):
    records = (
        Attendance.objects.filter(student__user_profile=request.user)
        .select_related('lesson__subject', 'status')
        .order_by('-date', '-pk')
    )
    page_obj = Paginator(records, 15).get_page(request.GET.get('page'))
    return render(request, 'journal/student_attendance.html', {'page_obj': page_obj, 'menu': menu})


def api_women(request):
    """Страница лабораторной 4: получает список Women из внешнего API."""
    api_url = getattr(
        settings,
        'LAB4_API_URL',
        'http://127.0.0.1:8001/api/v1/womenlist/',
    )
    women = []
    error = ''
    try:
        with urlopen(api_url, timeout=5) as response:
            payload = response.read().decode('utf-8')
        data = json.loads(payload)
        if not isinstance(data, list):
            raise ValueError('API вернул не список')
        women = data
    except (HTTPError, URLError, TimeoutError, ValueError):
        error = (
            'Не удалось получить данные из API. '
            'Убедитесь, что API-сервер запущен и доступен.'
        )
    return render(
        request,
        'journal/api_women.html',
        {
            'women': women,
            'error': error,
            'api_url': api_url,
            'menu': menu,
        },
    )
