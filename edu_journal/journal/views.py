from django.contrib.auth import login
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import redirect, render
from .forms import AttendanceForm, RegisterForm
from .models import Attendance, Group, Student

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

def is_teacher(user):
    return user.is_authenticated and user.is_staff

@login_required
@user_passes_test(is_teacher)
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

def attendance_list(request):
    attendances = Attendance.objects.select_related('student', 'student__group')
    return render(
        request, 
        'journal/attendance_list.html', 
        {'attendances': attendances, 'menu': menu}
    )
