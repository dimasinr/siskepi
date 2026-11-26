from datetime import date

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import SchoolSettings
from scheduling.models import DutyPeriod, DutySlot
from teachers.models import Teacher


class ReportsAndAuthTests(TestCase):
    def setUp(self):
        SchoolSettings.get_solo()
        self.user = User.objects.create_user('admin_test', password='password123')
        self.teacher = Teacher.objects.create(teacher_code='G-01', full_name='Dewi Sartika', status_active=True)
        self.period = DutyPeriod.objects.create(
            name='Periode Uji Export',
            start_date=date(2026, 12, 7),
            end_date=date(2026, 12, 11),
            selected_school_days=['2026-12-07'],
            status='final',
        )
        DutySlot.objects.create(
            period=self.period,
            duty_date=date(2026, 12, 7),
            weekday=0,
            assigned_teacher=self.teacher,
            classification_result='Layak',
            slot_status='filled',
        )

    def test_requires_login(self):
        resp = self.client.get(reverse('accounts:dashboard'))
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/login/', resp.url)

    def test_export_pdf_and_excel(self):
        self.client.login(username='admin_test', password='password123')

        pdf_resp = self.client.get(reverse('reports:export_pdf', args=[self.period.pk]))
        self.assertEqual(pdf_resp.status_code, 200)
        self.assertEqual(pdf_resp['Content-Type'], 'application/pdf')
        self.assertTrue(pdf_resp.content.startswith(b'%PDF'))

        xlsx_resp = self.client.get(reverse('reports:export_excel', args=[self.period.pk]))
        self.assertEqual(xlsx_resp.status_code, 200)
        self.assertIn('spreadsheetml', xlsx_resp['Content-Type'])
        self.assertTrue(xlsx_resp.content.startswith(b'PK'))

    def test_teacher_search_and_az_order(self):
        Teacher.objects.create(teacher_code='G-02', full_name='Abdurrahman', status_active=True)
        self.client.login(username='admin_test', password='password123')

        resp = self.client.get(reverse('teachers:list'))
        self.assertEqual(resp.status_code, 200)
        teachers = list(resp.context['page_obj'])
        self.assertEqual(teachers[0].full_name, 'Abdurrahman')
        self.assertEqual(teachers[1].full_name, 'Dewi Sartika')

        search_resp = self.client.get(reverse('teachers:list') + '?q=Dewi')
        self.assertEqual(len(search_resp.context['page_obj']), 1)
