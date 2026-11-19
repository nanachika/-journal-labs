from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from .models import Attendance, Group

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