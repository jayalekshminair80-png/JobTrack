from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('add-job/', views.add_job, name='add_job'),
    path('applications/', views.my_applications, name='my_applications'),
    path('edit-job/<int:id>/', views.edit_job, name='edit_job'),
    path('delete-job/<int:id>/', views.delete_job, name='delete_job'),
    path('verify_otp',views.verify_otp,name='verify_otp'),
    path('interviews/', views.interviews, name='interviews'),
    path('manage-interview/<int:id>/', views.manage_interview, name='manage_interview'),
    path('application-notes/<int:id>/',views.application_notes,name='application_notes')
]