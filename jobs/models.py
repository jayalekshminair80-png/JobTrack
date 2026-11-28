from django.db import models
from django.contrib.auth.models import User


class JobApplication(models.Model):

    STATUS_CHOICES = [
        ('Applied', 'Applied'),
        ('Interview', 'Interview'),
        ('Selected', 'Selected'),
        ('Rejected', 'Rejected'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)

    company_name = models.CharField(max_length=100)
    job_role = models.CharField(max_length=100)
    location = models.CharField(max_length=100)

    applied_date = models.DateField()
    follow_up_date = models.DateField(
    null=True,
    blank=True
    )

    APPLICATION_SOURCES = [
        ('LinkedIn', 'LinkedIn'),
        ('Naukri', 'Naukri'),
        ('Indeed', 'Indeed'),
        ('Company Website', 'Company Website'),
        ('Referral', 'Referral'),
        ('Other', 'Other'),
    ]

    source = models.CharField(
        max_length=30,
        choices=APPLICATION_SOURCES,
        default='Other'
    )    
    interview_date = models.DateField(
    null=True,
    blank=True
    )

    interview_time = models.TimeField(
        null=True,
        blank=True
    )

    INTERVIEW_MODES = [
        ('Online', 'Online'),
        ('Offline', 'Offline'),
        ('Phone', 'Phone'),
    ]

    interview_mode = models.CharField(
        max_length=20,
        choices=INTERVIEW_MODES,
        blank=True,
        null=True
    )

    notes=models.TextField(blank=True,null=True)


    meeting_link = models.URLField(
        blank=True,
        null=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Applied'
    )

    description = models.TextField(blank=True)

    interview_day_reminder_sent = models.BooleanField(default=False)

    interview_one_day_reminder_sent = models.BooleanField(default=False)

    follow_up_reminder_sent = models.BooleanField(default=False)

    def _str_(self):
        return self.company_name + " - " + self.job_role


class PendingRegistration(models.Model):
    first_name = models.CharField(max_length=100)
    username = models.CharField(max_length=100)
    email = models.EmailField()
    password_hash = models.CharField(max_length=128)
    otp_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        return self.email


class ApplicationDocument(models.Model):

    application = models.ForeignKey(
        JobApplication,
        on_delete=models.CASCADE,
        related_name='documents'
    )

    document = models.FileField(
        upload_to='application_documents/'
    )

    uploaded_at = models.DateTimeField(auto_now_add=True)

    def _str_(self):
        return self.document.name