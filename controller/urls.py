from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Authentication
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', views.logout_view, name='logout'),

    # Gesture Control
    path('', views.index, name='index'),
    path('start/', views.start_detection, name='start'),
    path('stop/', views.stop_detection, name='stop'),

    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),
]
