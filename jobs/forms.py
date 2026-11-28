from django import forms
from django.contrib.auth.models import User
from .models import JobApplication


from django import forms
from django.contrib.auth.models import User
from .models import JobApplication,ApplicationDocument
import re


class RegisterForm(forms.ModelForm):

    password = forms.CharField(
        widget=forms.PasswordInput
    )

    confirm_password = forms.CharField(
        widget=forms.PasswordInput
    )

    class Meta:
        model = User
        fields = ['first_name', 'username', 'email']

    def clean_first_name(self):
        first_name = self.cleaned_data['first_name']

        if not re.fullmatch(r'[A-Za-z ]+', first_name):
            raise forms.ValidationError(
                "Enter a valid name using letters only."
            )

        return first_name

    def clean_username(self):
        username = self.cleaned_data['username']

        if len(username) < 4:
            raise forms.ValidationError(
                "Username must contain at least 4 characters."
            )

        if not re.fullmatch(r'[A-Za-z0-9_]+', username):
            raise forms.ValidationError(
                "Use only letters, numbers and underscores."
            )

        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "This username is already taken."
            )

        return username

    def clean_email(self):
        email = self.cleaned_data['email']

        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(
                "This email is already registered."
            )

        return email

    def clean_password(self):
        password = self.cleaned_data['password']

        if len(password) < 8:
            raise forms.ValidationError(
                "Password must contain at least 8 characters."
            )

        if not re.search(r'[A-Z]', password):
            raise forms.ValidationError(
                "Include at least one uppercase letter."
            )

        if not re.search(r'[a-z]', password):
            raise forms.ValidationError(
                "Include at least one lowercase letter."
            )

        if not re.search(r'[0-9]', password):
            raise forms.ValidationError(
                "Include at least one number."
            )

        if not re.search(r'[^A-Za-z0-9]', password):
            raise forms.ValidationError(
                "Include at least one special character."
            )

        return password

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password and password != confirm_password:
            self.add_error(
                'confirm_password',
                "Passwords do not match."
            )

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password'])

        if commit:
            user.save()

        return user


class JobApplicationForm(forms.ModelForm):

    class Meta:
        model = JobApplication
        fields = [
            'company_name',
            'job_role',
            'location',
            'applied_date',
            'status',
            'description',
        ]

        widgets = {
            'applied_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'description': forms.Textarea(
                attrs={'rows': 4}
            ),
        }

class JobApplicationForm(forms.ModelForm):

    class Meta:
        model = JobApplication

        fields = [
            'company_name',
            'job_role',
            'location',
            'applied_date',
            'follow_up_date',
            'source',
            'status',
            'description',
        ]

        widgets = {
            'applied_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'follow_up_date': forms.DateInput(
                attrs={'type': 'date'}
            ),
            'description': forms.Textarea(
                attrs={'rows': 4}
            ),
        }




class VerifyOTPForm(forms.Form):
    otp = forms.CharField(
        max_length=6,
        min_length=6,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter 6-digit OTP',
            'maxlength': '6'
        }),
        label='Email OTP'
    )

    def clean_otp(self):
        otp = self.cleaned_data['otp']

        if not otp.isdigit():
            raise forms.ValidationError("OTP must contain only numbers.")

        return otp



class InterviewForm(forms.ModelForm):

    class Meta:
        model = JobApplication

        fields = [
            'interview_date',
            'interview_time',
            'interview_mode',
            'meeting_link',
        ]

        widgets = {
            'interview_date': forms.DateInput(
                attrs={'type': 'date'}
            ),

            'interview_time': forms.TimeInput(
                attrs={'type': 'time'}
            ),

            'meeting_link': forms.URLInput(
                attrs={'placeholder': 'Enter meeting link'}
            ),
        }


class ApplicationNotesForm(forms.ModelForm):

    class Meta:
        model = JobApplication
        fields = ['notes']

        widgets = {
            'notes': forms.Textarea(attrs={
                'rows': 6,
                'placeholder': 'Write your interview feedback, HR discussions, or other important notes...'
            })
        }


class ApplicationDocumentForm(forms.ModelForm):

    class Meta:
        model = ApplicationDocument
        fields = ['document']

        widgets = {
            'document': forms.ClearableFileInput(attrs={
                'accept': '.pdf'
            })
        }

    def clean_document(self):
        document = self.cleaned_data.get('document')

        if document:
            if not document.name.lower().endswith('.pdf'):
                raise forms.ValidationError(
                    'Only PDF files are allowed.'
                )

            if document.size > 5 * 1024 * 1024:
                raise forms.ValidationError(
                    'PDF file size must be less than 5 MB.'
                )

        return document