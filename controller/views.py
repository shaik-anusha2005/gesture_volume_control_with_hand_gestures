from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
import subprocess
import os

# Keep reference to the running gesture process
gesture_process = None


# =======================
# Authentication Views
# =======================
def register(request):
    """User registration view."""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '✅ Account created successfully! Please log in.')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'register.html', {'form': form})


@login_required(login_url='login')
def logout_view(request):
    """Logout and redirect to login page."""
    logout(request)
    return redirect('login')


# =======================
# Gesture Control Views
# =======================
@login_required(login_url='login')
def index(request):
    """Home page – visible only to logged-in users."""
    return render(request, 'index.html')


@login_required(login_url='login')
def start_detection(request):
    """Start gesture volume detection by running gesture.py."""
    global gesture_process
    if gesture_process is None:
        script_path = os.path.join(os.path.dirname(__file__), 'gesture.py')
        try:
            gesture_process = subprocess.Popen(['python', script_path])
            return JsonResponse({'status': 'Gesture detection started'})
        except Exception as e:
            return JsonResponse({'status': f'Error: {e}'})
    else:
        return JsonResponse({'status': 'Already running'})


@login_required(login_url='login')
def stop_detection(request):
    """Stop the running gesture detection process."""
    global gesture_process
    if gesture_process:
        gesture_process.terminate()
        gesture_process = None
        return JsonResponse({'status': 'Gesture detection stopped'})
    else:
        return JsonResponse({'status': 'Not running'})


# =======================
# Dashboard View
# =======================
@login_required(login_url='login')
def dashboard(request):
    """Static dashboard page showing CSS-only charts."""
    return render(request, 'dashboard.html')
