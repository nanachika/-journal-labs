import json
from unittest.mock import patch
from urllib.error import URLError

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Attendance, Group, Lesson, Student, Subject, Teacher


class LoginRedirectTests(TestCase):
    def test_authenticated_user_is_redirected_from_login_to_home(self):
        user_model = get_user_model()
        user_model.objects.create_user(username='logged_in', password='test-password')
        self.client.login(username='logged_in', password='test-password')

        response = self.client.get(reverse('login'))

        self.assertRedirects(response, reverse('home'))


class ApiWomenPageTests(TestCase):
    @override_settings(LAB4_API_URL='http://127.0.0.1:8001/api/v1/womenlist/')
    @patch('journal.views.urlopen')
    def test_api_women_page_shows_data(self, mock_urlopen):
        mock_response = mock_urlopen.return_value.__enter__.return_value
        mock_response.read.return_value = json.dumps([
            {
                'id': 1,
                'title': 'Анна',
                'cat_id': 1,
                'cat_name': 'Классика',
                'is_published': True,
            },
        ]).encode('utf-8')

        response = self.client.get('/api/women/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Анна')
        self.assertContains(response, 'Классика')

    @override_settings(LAB4_API_URL='http://127.0.0.1:8001/api/v1/womenlist/')
    @patch('journal.views.urlopen')
    def test_api_women_page_shows_error_when_api_unavailable(self, mock_urlopen):
        mock_urlopen.side_effect = URLError('connection refused')

        response = self.client.get('/api/women/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Не удалось получить данные из API')


class AttendanceCsvTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.teacher_user = user_model.objects.create_user(
            username='csv_teacher', password='test-password',
        )
        teacher = Teacher.objects.create(
            name='Преподаватель CSV', user_profile=cls.teacher_user,
        )
        group = Group.objects.create(name='Группа CSV')
        student_user = user_model.objects.create_user(
            username='csv_student', password='test-password',
        )
        student = Student.objects.create(
            name='Студент CSV', group=group, user_profile=student_user,
        )
        subject = Subject.objects.create(name='Дисциплина CSV')
        teacher.subjects.add(subject)
        lesson = Lesson.objects.create(
            group=group,
            subject=subject,
            teacher=teacher,
            date='2026-01-01',
        )
        Attendance.objects.create(
            student=student,
            lesson=lesson,
            date='2026-01-01',
            present=True,
        )

    def test_csv_has_single_bom(self):
        self.client.force_login(self.teacher_user)

        response = self.client.get('/teacher/export/csv/')

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b'\xef\xbb\xbf'))
        self.assertEqual(response.content.count(b'\xef\xbb\xbf'), 1)
