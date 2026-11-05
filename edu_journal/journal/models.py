from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
class User(AbstractUser):
    def __str__(self):
        return self.get_full_name() or self.username
    def is_student(self):
        return hasattr(self, 'student_profile')
    def is_teacher(self):
        return hasattr(self, 'teacher_profile')


class Teacher(models.Model):
    name = models.CharField('ФИО преподавателя', max_length=100)
    user_profile = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='teacher_profile',
        verbose_name='Учётная запись',
    )
    class Meta:
        verbose_name = 'Преподаватель'
        verbose_name_plural = 'Преподаватели'
        def __str__(self):
            return self.name


class Group(models.Model):
    name = models.CharField('Название группы', max_length=50)
    course = models.PositiveSmallIntegerField('Курс', null=True, blank=True)
    def student_count(self):
        return self.student_set.count() #type: ignore
    def __str__(self):
        return self.name
    class Meta:
        verbose_name = 'Группа'
        verbose_name_plural = 'Группы'


class Student(models.Model):
    name = models.CharField('ФИО студента', max_length=100)
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        verbose_name='Группа',
    )
    user_profile = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='student_profile',
        verbose_name='Учётная запись',
    )
    birth_date = models.DateField('Дата рождения', null=True, blank=True)
    def __str__(self):
        return f'{self.name} ({self.group.name})'
    class Meta:
        verbose_name = 'Студент'
        verbose_name_plural = 'Студенты' 

class Attendance(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        verbose_name='Студент',
    )
    date = models.DateField('Дата занятия')
    present = models.BooleanField('Присутствовал', default=True)
    class Meta:
        constraints = [
            models.UniqueConstraint(
            fields=['student', 'date'],
            name='unique_student_attendance_date',
            ),
        ]
        verbose_name = 'Посещаемость'
        verbose_name_plural = 'Посещаемость'
    def __str__(self):
        status = 'Присутствовал' if self.present else 'Отсутствовал'
        return f'{self.student.name} - {self.date}: {status}'
