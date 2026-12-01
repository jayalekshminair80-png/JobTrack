from datetime import timedelta

from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from jobs.models import JobApplication


class Command(BaseCommand):
    help = 'Send automatic interview and follow-up reminders'

    def handle(self, *args, **kwargs):
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        reminders_sent = 0

        tomorrow_interviews = JobApplication.objects.filter(
            interview_date=tomorrow,
            interview_one_day_reminder_sent=False,
        ).exclude(user__email='').select_related('user')

        for job in tomorrow_interviews:
            sent = send_mail(
                subject='Interview Reminder - JobTrack',
                message=(
                    f"Hello {job.user.first_name or job.user.username},\n\n"
                    "This is a reminder that you have an interview tomorrow.\n\n"
                    f"Company: {job.company_name}\n"
                    f"Job Role: {job.job_role}\n"
                    f"Date: {job.interview_date}\n"
                    f"Time: {job.interview_time or 'Not specified'}\n"
                    f"Mode: {job.interview_mode or 'Not specified'}\n\n"
                    "Best wishes!\nJobTrack"
                ),
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False,
            )
            if sent:
                job.interview_one_day_reminder_sent = True
                job.save(update_fields=['interview_one_day_reminder_sent'])
                reminders_sent += 1

        today_interviews = JobApplication.objects.filter(
            interview_date=today,
            interview_day_reminder_sent=False,
        ).exclude(user__email='').select_related('user')

        for job in today_interviews:
            sent = send_mail(
                subject='Your Interview Is Today - JobTrack',
                message=(
                    f"Hello {job.user.first_name or job.user.username},\n\n"
                    "Your interview is scheduled for today!\n\n"
                    f"Company: {job.company_name}\n"
                    f"Job Role: {job.job_role}\n"
                    f"Time: {job.interview_time or 'Not specified'}\n"
                    f"Mode: {job.interview_mode or 'Not specified'}\n\n"
                    "Good luck!\nJobTrack"
                ),
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False,
            )
            if sent:
                job.interview_day_reminder_sent = True
                job.save(update_fields=['interview_day_reminder_sent'])
                reminders_sent += 1

        follow_ups = JobApplication.objects.filter(
            follow_up_date__lte=today,
            follow_up_reminder_sent=False,
        ).exclude(user__email='').select_related('user')

        for job in follow_ups:
            if job.follow_up_date == today:
                reminder_timing = 'Today is your scheduled follow-up date.'
            else:
                reminder_timing = (
                    f"Your scheduled follow-up date was {job.follow_up_date}."
                )

            sent = send_mail(
                subject='Job Application Follow-up Reminder - JobTrack',
                message=(
                    f"Hello {job.user.first_name or job.user.username},\n\n"
                    f"{reminder_timing}\n\n"
                    f"Company: {job.company_name}\n"
                    f"Job Role: {job.job_role}\n\n"
                    "Remember to contact the employer regarding your application.\n\n"
                    "JobTrack"
                ),
                from_email=None,
                recipient_list=[job.user.email],
                fail_silently=False,
            )
            if sent:
                job.follow_up_reminder_sent = True
                job.save(update_fields=['follow_up_reminder_sent'])
                reminders_sent += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Reminder check completed. {reminders_sent} reminder(s) sent.'
            )
        )
