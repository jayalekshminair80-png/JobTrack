from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from .forms import RegisterForm, JobApplicationForm,InterviewForm,ApplicationNotesForm,ApplicationDocumentForm
from .models import JobApplication
from django.contrib.auth.models import User



import random
from datetime import timedelta

from django.utils import timezone
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password, check_password

from .models import PendingRegistration
from .forms import VerifyOTPForm


def home(request):
    return render(request, 'jobs/home.html')


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)

        if form.is_valid():

            # Generate a 6-digit OTP
            otp = str(random.randint(100000, 999999))

            # Remove previous pending registrations
            PendingRegistration.objects.filter(
                email=form.cleaned_data['email']
            ).delete()

            PendingRegistration.objects.filter(
                username=form.cleaned_data['username']
            ).delete()

            # Store registration details temporarily
            pending = PendingRegistration.objects.create(
                first_name=form.cleaned_data['first_name'],
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                password_hash=make_password(form.cleaned_data['password']),
                otp_hash=make_password(otp),
                expires_at=timezone.now() + timedelta(minutes=5)
            )

            # Send OTP to email
            try:
                send_mail(
                    'JobTrack Email Verification',
                    f'Your JobTrack verification OTP is {otp}. '
                    'It is valid for 5 minutes.',
                    None,
                    [pending.email],
                    fail_silently=False,
                )

                request.session['pending_registration_id'] = pending.id

                return redirect('verify_otp')

            except Exception:
                pending.delete()
                form.add_error(
                    None,
                    'Unable to send OTP. Please check your email settings.'
                )

    else:
        form = RegisterForm()

    return render(request, 'jobs/register.html', {'form': form})


def verify_otp(request):
    pending_id = request.session.get('pending_registration_id')

    if not pending_id:
        return redirect('register')

    try:
        pending = PendingRegistration.objects.get(id=pending_id)
    except PendingRegistration.DoesNotExist:
        return redirect('register')

    if timezone.now() > pending.expires_at:
        pending.delete()
        request.session.pop('pending_registration_id', None)
        messages.error(request, 'OTP expired. Please register again.')
        return redirect('register')

    if request.method == 'POST':
        form = VerifyOTPForm(request.POST)

        if form.is_valid():
            if pending.attempts >= 5:
                pending.delete()
                request.session.pop('pending_registration_id', None)
                messages.error(request, 'Too many incorrect attempts. Please register again.')
                return redirect('register')

            pending.attempts += 1
            pending.save()

            if check_password(form.cleaned_data['otp'], pending.otp_hash):

                user = User.objects.create(
                    first_name=pending.first_name,
                    username=pending.username,
                    email=pending.email,
                    password=pending.password_hash
                )

                pending.delete()
                request.session.pop('pending_registration_id', None)

                messages.success(request, 'Email verified! You can now log in.')
                return redirect('login')

            else:
                form.add_error('otp', 'Incorrect OTP. Please try again.')

    else:
        form = VerifyOTPForm()

    return render(request, 'jobs/verify_otp.html', {'form': form})



def user_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)

        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard')

    else:
        form = AuthenticationForm()

    return render(request, 'jobs/login.html', {'form': form})


@require_POST
def user_logout(request):
    logout(request)
    return redirect('home')


@login_required
def dashboard(request):
    applications = JobApplication.objects.filter(user=request.user)

    context = {
        'total': applications.count(),
        'applied': applications.filter(status='Applied').count(),
        'interview': applications.filter(status='Interview').count(),
        'selected': applications.filter(status='Selected').count(),
        'rejected': applications.filter(status='Rejected').count(),
    }

    return render(request, 'jobs/dashboard.html', context)


@login_required
def add_job(request):
    if request.method == 'POST':
        form = JobApplicationForm(request.POST)

        if form.is_valid():
            job = form.save(commit=False)
            job.user = request.user
            job.save()
            messages.success(request, 'Job application added successfully!')
            return redirect('my_applications')

    else:
        form = JobApplicationForm()

    return render(request, 'jobs/add_job.html', {'form': form})


@login_required
def my_applications(request):
    applications = JobApplication.objects.filter(user=request.user)

    search = request.GET.get('search')

    if search:
        applications = applications.filter(company_name__icontains=search)

    return render(
        request,
        'jobs/my_applications.html',
        {'applications': applications}
    )


@login_required
def edit_job(request, id):
    job = get_object_or_404(JobApplication, id=id, user=request.user)

    if request.method == 'POST':
        form = JobApplicationForm(request.POST, instance=job)

        if form.is_valid():
            if 'interview_date' in form.changed_data:
                job.interview_day_reminder_sent = False
                job.interview_one_day_reminder_sent = False
            if 'follow_up_date' in form.changed_data:
                job.follow_up_reminder_sent = False
            form.save()
            messages.success(request, 'Application updated successfully!')
            return redirect('my_applications')

    else:
        form = JobApplicationForm(instance=job)

    return render(request, 'jobs/edit_job.html', {'form': form})


@login_required
def delete_job(request, id):
    job = get_object_or_404(JobApplication, id=id, user=request.user)

    if request.method == 'POST':
        job.delete()
        messages.success(request, 'Application deleted successfully!')
        return redirect('my_applications')

    return render(request, 'jobs/delete_job.html', {'job': job})



@login_required
def interviews(request):
    interview_list = JobApplication.objects.filter(
        user=request.user,
        interview_date__isnull=False
    ).order_by('interview_date')

    return render(
        request,
        'jobs/interviews.html',
        {'interviews': interview_list}
    )


@login_required
def manage_interview(request, id):
    job = get_object_or_404(
        JobApplication,
        id=id,
        user=request.user
    )

    if request.method == 'POST':
        form = InterviewForm(request.POST, instance=job)

        if form.is_valid():
            if 'interview_date' in form.changed_data:
                job.interview_day_reminder_sent = False
                job.interview_one_day_reminder_sent = False
            form.save()
            messages.success(
                request,
                'Interview details saved successfully!'
            )
            return redirect('interviews')

    else:
        form = InterviewForm(instance=job)

    return render(
        request,
        'jobs/manage_interview.html',
        {'form': form, 'job': job}
    )


@login_required
def application_notes(request, id):

    job = get_object_or_404(
        JobApplication,
        id=id,
        user=request.user
    )

    if request.method == 'POST':

        if request.POST.get('action') == 'save_notes':

            form = ApplicationNotesForm(
                request.POST,
                instance=job
            )

            if form.is_valid():
                form.save()
                messages.success(request, 'Notes saved successfully!')

        elif request.POST.get('action') == 'upload_document':

            document_form = ApplicationDocumentForm(
                request.POST,
                request.FILES
            )

            if document_form.is_valid():
                document = document_form.save(commit=False)
                document.application = job
                document.save()

                messages.success(
                    request,
                    'PDF uploaded successfully!'
                )

        return redirect('application_notes', id=job.id)

    else:
        form = ApplicationNotesForm(instance=job)
        document_form = ApplicationDocumentForm()

    return render(
        request,
        'jobs/application_notes.html',
        {
            'form': form,
            'document_form': document_form,
            'job': job
        }
    )