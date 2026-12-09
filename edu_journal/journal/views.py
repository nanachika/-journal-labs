from django.contrib.auth import login
from django.shortcuts import redirect, render
from .forms import AttendanceForm, RegisterForm, PeriodForm
from .models import Attendance, Group, Student
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from .decorators import teacher_required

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
            user = form.save()
            if 'group' in form.cleaned_data and form.cleaned_data['group']:
                Student.objects.create(
                    name=user.get_full_name() or user.username,
                    group=form.cleaned_data['group'],
                    user_profile=user,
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
    stats = (
        Student.objects.select_related('group')
        .annotate(
            total=Count('attendance'),
            attended=Count(
                'attendance',
                filter=Q(attendance__present=True),
            ),
            absences=Count(
                'attendance',
                filter=Q(attendance__present=False),
            ),
        )
        .order_by('-absences', 'name', 'pk')
    )

    for student in stats:
        student.attendance_percent = (  # type: ignore
            student.attended * 100 / student.total  # type: ignore
            if student.total else None  # type: ignore
        )

    return render(request, 'journal/stats.html', {'stats': stats, 'menu': menu})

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