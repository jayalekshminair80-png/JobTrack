from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from datetime import timedelta
from jobs.models import JobApplication


class Command(BaseCommand):

    help = 'Send automatic interview and follow-up reminders'

    def handle(self, *args, **kwargs):

        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)

        # Interview reminders for tomorrow
        tomorrow_interviews = JobApplication.objects.filter(
            interview_date=tomorrow,
            interview_one_day_reminder_sent=False
        ).select_related('user')

        for job in tomorrow_interviews:

            send_mail(
                subject='Interview Reminder - JobTrack',
                message=f"""
Hello {job.user.first_name},

This is a reminder that you have an interview tomorrow.

Company: {job.company_name}
Job Role: {job.job_role}
Date: {job.interview_date}
Time: {job.interview_time or 'Not specified'}
Mode: {job.interview_mode or 'Not specified'}

Best wishes!
JobTrack
""",
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False
            )

            job.interview_one_day_reminder_sent = True
            job.save(update_fields=['interview_one_day_reminder_sent'])

        # Interview reminders for today
        today_interviews = JobApplication.objects.filter(
            interview_date=today,
            interview_day_reminder_sent=False
        ).select_related('user')

        for job in today_interviews:

            send_mail(
                subject='Your Interview Is Today - JobTrack',
                message=f"""
Hello {job.user.first_name},

Your interview is scheduled for today!

Company: {job.company_name}
Job Role: {job.job_role}
Time: {job.interview_time or 'Not specified'}
Mode: {job.interview_mode or 'Not specified'}

Good luck!
JobTrack
""",
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False
            )

            job.interview_day_reminder_sent = True
            job.save(update_fields=['interview_day_reminder_sent'])

        # Follow-up reminders for today
        follow_ups = JobApplication.objects.filter(
            follow_up_date=today,
            follow_up_reminder_sent=False
        ).select_related('user')

        for job in follow_ups:

            send_mail(
                subject='Job Application Follow-up Reminder - JobTrack',
                message=f"""
Hello {job.user.first_name},

Today is your scheduled follow-up date.

Company: {job.company_name}
Job Role: {job.job_role}

Remember to contact the employer regarding your application.

JobTrack
""",
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False
            )

            job.follow_up_reminder_sent = True
            job.save(update_fields=['follow_up_reminder_sent'])

        self.stdout.write(
            self.style.SUCCESS('Reminder checking completed!')
        )