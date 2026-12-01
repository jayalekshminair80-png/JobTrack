from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from jobs.models import JobApplication, PendingRegistration


class LogoutTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='jobtrack-user',
            password='test-password',
        )
        self.client.force_login(self.user)

    def test_post_logout_clears_session_and_redirects_home(self):
        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_get_logout_is_not_allowed(self):
        response = self.client.get(reverse('logout'))

        self.assertEqual(response.status_code, 405)
        self.assertIn('_auth_user_id', self.client.session)


class PageBackButtonTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='back-button-user',
            password='test-password',
        )
        self.client.force_login(self.user)
        today = timezone.localdate()
        self.application = JobApplication.objects.create(
            user=self.user,
            company_name='Example Company',
            job_role='Developer',
            location='Remote',
            applied_date=today,
        )
        pending = PendingRegistration.objects.create(
            first_name='Pending',
            username='pending-user',
            email='pending@example.com',
            password_hash='unused',
            otp_hash='unused',
            expires_at=timezone.now() + timedelta(minutes=5),
        )
        session = self.client.session
        session['pending_registration_id'] = pending.id
        session.save()

    def test_back_button_is_shown_on_every_non_home_page(self):
        urls = [
            reverse('login'),
            reverse('register'),
            reverse('verify_otp'),
            reverse('dashboard'),
            reverse('add_job'),
            reverse('my_applications'),
            reverse('edit_job', args=[self.application.id]),
            reverse('delete_job', args=[self.application.id]),
            reverse('interviews'),
            reverse('manage_interview', args=[self.application.id]),
            reverse('application_notes', args=[self.application.id]),
        ]

        for url in urls:
            with self.subTest(url=url):
                self.assertContains(
                    self.client.get(url),
                    '<button type="button" class="page-back-button"',
                    html=False,
                )

    def test_home_page_does_not_show_back_button(self):
        self.assertNotContains(
            self.client.get(reverse('home')),
            '<button type="button" class="page-back-button"',
            html=False,
        )


@override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
class SendRemindersTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username='reminder-user',
            email='reminder@example.com',
            password='test-password',
        )
        self.today = timezone.localdate()

    def create_application(self, **overrides):
        details = {
            'user': self.user,
            'company_name': 'Example Company',
            'job_role': 'Developer',
            'location': 'Remote',
            'applied_date': self.today - timedelta(days=7),
        }
        details.update(overrides)
        return JobApplication.objects.create(**details)

    def test_sends_each_due_reminder_once(self):
        tomorrow_interview = self.create_application(
            interview_date=self.today + timedelta(days=1),
        )
        today_interview_and_follow_up = self.create_application(
            company_name='Today Company',
            interview_date=self.today,
            follow_up_date=self.today,
        )

        with patch(
            'jobs.management.commands.send_reminders.timezone.localdate',
            return_value=self.today,
        ):
            call_command('send_reminders', verbosity=0)

        self.assertEqual(len(mail.outbox), 3)
        tomorrow_interview.refresh_from_db()
        today_interview_and_follow_up.refresh_from_db()
        self.assertTrue(tomorrow_interview.interview_one_day_reminder_sent)
        self.assertTrue(today_interview_and_follow_up.interview_day_reminder_sent)
        self.assertTrue(today_interview_and_follow_up.follow_up_reminder_sent)

        with patch(
            'jobs.management.commands.send_reminders.timezone.localdate',
            return_value=self.today,
        ):
            call_command('send_reminders', verbosity=0)

        self.assertEqual(len(mail.outbox), 3)

    def test_changed_interview_date_rearms_interview_reminders(self):
        application = self.create_application(
            interview_date=self.today + timedelta(days=1),
            interview_day_reminder_sent=True,
            interview_one_day_reminder_sent=True,
        )
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('manage_interview', args=[application.id]),
            {
                'interview_date': (self.today + timedelta(days=3)).isoformat(),
                'interview_time': '09:30',
                'interview_mode': 'Online',
                'meeting_link': '',
            },
        )

        self.assertRedirects(response, reverse('interviews'))
        application.refresh_from_db()
        self.assertFalse(application.interview_day_reminder_sent)
        self.assertFalse(application.interview_one_day_reminder_sent)

    def test_changed_follow_up_date_rearms_follow_up_reminder(self):
        application = self.create_application(
            follow_up_date=self.today + timedelta(days=1),
            follow_up_reminder_sent=True,
        )
        self.client.force_login(self.user)

        response = self.client.post(
            reverse('edit_job', args=[application.id]),
            {
                'company_name': application.company_name,
                'job_role': application.job_role,
                'location': application.location,
                'applied_date': application.applied_date.isoformat(),
                'follow_up_date': (self.today + timedelta(days=3)).isoformat(),
                'source': application.source,
                'status': application.status,
                'description': application.description,
            },
        )

        self.assertRedirects(response, reverse('my_applications'))
        application.refresh_from_db()
        self.assertFalse(application.follow_up_reminder_sent)
