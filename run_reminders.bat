@echo off

cd /d "C:\Users\USER\Desktop\JobTrack"

call "C:\Users\USER\Desktop\JobTrack\venv\Scripts\activate.bat"

python manage.py send_reminders

