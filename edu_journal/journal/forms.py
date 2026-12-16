from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Attendance, Group, Period, Student, Subject

User = get_user_model()


class RegisterForm(UserCreationForm):
    email = forms.EmailField(label='Email', required=True)
    group = forms.ModelChoiceField(
        queryset=Group.objects.all(), label='Учебная группа', required=True
    )

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')
class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ('student', 'date', 'present')
        widgets = {
        'date': forms.DateInput(attrs={'type': 'date'}),
        }
class PeriodForm(forms.Form):
    start_date = forms.DateField(label='Начало', required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(label='Конец', required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean(self):
        data = super().clean()
        if data.get('start_date') and data.get('end_date') and data['start_date'] > data['end_date']:
            raise forms.ValidationError('Дата начала больше даты окончания!')
        return data
class LessonAttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ('student', 'present', 'status')

    def __init__(self, *args, lesson=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.lesson = lesson
        if lesson is not None:
            self.fields['student'].queryset = Student.objects.filter(group=lesson.group).order_by('name')  # type: ignore

    def clean_student(self):
        student = self.cleaned_data['student']
        if self.lesson and Attendance.objects.filter(student=student, lesson=self.lesson).exists():
            raise forms.ValidationError('Для этого студента на данном занятии уже есть отметка.')
        return student

class LessonFilterForm(forms.Form):
    subject = forms.ModelChoiceField(
        queryset=Subject.objects.all(),
        required=False,
        label='Дисциплина',
        empty_label='Все дисциплины',
    )
    period = forms.ModelChoiceField(
        queryset=Period.objects.all(),
        required=False,
        label='Период',
        empty_label='Все периоды',
    )

    def __init__(self, *args, teacher=None, **kwargs):
        super().__init__(*args, **kwargs)
        if teacher is not None:
            self.fields['subject'].queryset = (
                Subject.objects.filter(teachers=teacher).distinct().order_by('name')
            )
            self.fields['period'].queryset = (
                Period.objects.filter(lesson__teacher=teacher)
                .distinct()
                .order_by('-date_start', 'name')
            )


class LoginForm(AuthenticationForm):
    """Форма входа с Bootstrap-классами полей."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update({'class': 'form-control'})
        self.fields['password'].widget.attrs.update({'class': 'form-control'})
