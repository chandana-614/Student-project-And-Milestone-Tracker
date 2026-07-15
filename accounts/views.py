import random
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.core.mail import send_mail

from .forms import RegistrationForm, CustomAuthForm
from .models import User, PasswordResetOTP

def login_view(request):
    if request.user.is_authenticated:
        return redirect('projects:dashboard')
        
    if request.method == 'POST':
        form = CustomAuthForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect('projects:dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = CustomAuthForm()
    
    return render(request, 'accounts/login.html', {'form': form})

def register_view(request):
    if request.user.is_authenticated:
        return redirect('projects:dashboard')
        
    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Registration successful!")
            return redirect('projects:dashboard')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = RegistrationForm()
        
    return render(request, 'accounts/register.html', {'form': form})

@login_required
def logout_view(request):
    logout(request)
    messages.info(request, "You have successfully logged out.")
    return redirect('accounts:login')

def forgot_password_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        try:
            user = User.objects.get(username=username)
            # Prevent duplicate requests
            from accounts.models import PasswordResetRequest
            if PasswordResetRequest.objects.filter(user=user, status=PasswordResetRequest.Status.PENDING).exists():
                messages.warning(request, "You already have a pending password reset request.")
                return redirect('accounts:login')
                
            PasswordResetRequest.objects.create(user=user, status=PasswordResetRequest.Status.PENDING)
            
            messages.success(request, "Your password reset request has been sent to the Administrator. Please check back later or contact them directly.")
            return redirect('accounts:login')
        except User.DoesNotExist:
            messages.error(request, "User not found.")
            
    return render(request, 'accounts/forgot_password.html')

def verify_otp_view(request):
    if 'reset_username' not in request.session:
        return redirect('accounts:forgot_password')
        
    if request.method == 'POST':
        otp_input = request.POST.get('otp')
        username = request.session['reset_username']
        
        try:
            user = User.objects.get(username=username)
            otp_record = PasswordResetOTP.objects.filter(user=user).latest('created_at')
            
            if otp_record.otp == otp_input and otp_record.expires_at > timezone.now():
                request.session['otp_verified'] = True
                return redirect('accounts:reset_password')
            else:
                messages.error(request, "Invalid or expired OTP.")
        except (User.DoesNotExist, PasswordResetOTP.DoesNotExist):
            messages.error(request, "Error verifying OTP.")
            
    return render(request, 'accounts/verify_otp.html')

def reset_password_view(request):
    if not request.session.get('otp_verified') or 'reset_username' not in request.session:
        return redirect('accounts:forgot_password')
        
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password and new_password == confirm_password:
            username = request.session['reset_username']
            user = User.objects.get(username=username)
            user.set_password(new_password)
            user.save()
            
            # Cleanup session and OTPs
            PasswordResetOTP.objects.filter(user=user).delete()
            if 'reset_username' in request.session:
                del request.session['reset_username']
            if 'otp_verified' in request.session:
                del request.session['otp_verified']
            
            messages.success(request, "Password has been reset successfully. You can now login.")
            return redirect('accounts:login')
        else:
            messages.error(request, "Passwords do not match.")
            
    return render(request, 'accounts/reset_password.html')

@login_required
def change_password_view(request):
    if request.method == 'POST':
        old_password = request.POST.get('old_password')
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if not request.user.check_password(old_password):
            messages.error(request, "Incorrect current password.")
        elif new_password != confirm_password:
            messages.error(request, "New passwords do not match.")
        elif len(new_password) < 6:
            messages.error(request, "Password must be at least 6 characters long.")
        else:
            request.user.set_password(new_password)
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Your password was successfully updated!")
            return redirect('projects:dashboard')
            
    return render(request, 'accounts/change_password.html')

@login_required
def update_profile(request):
    if request.method == 'POST':
        user = request.user
        user.first_name = request.POST.get('first_name', user.first_name)
        user.last_name = request.POST.get('last_name', user.last_name)
        user.email = request.POST.get('email', user.email)
        
        if 'profile_picture' in request.FILES:
            user.profile_picture = request.FILES['profile_picture']
            
        user.save()
        
        phone_number = request.POST.get('phone_number')
        if phone_number is not None:
            if user.role == 'STUDENT' and hasattr(user, 'student_profile'):
                user.student_profile.phone_number = phone_number
                user.student_profile.save()
            elif user.role == 'GUIDE' and hasattr(user, 'guide_profile'):
                user.guide_profile.phone_number = phone_number
                user.guide_profile.save()
            elif user.role == 'COORDINATOR' and hasattr(user, 'coordinator_profile'):
                user.coordinator_profile.phone_number = phone_number
                user.coordinator_profile.save()
                
        messages.success(request, "Profile updated successfully.")
        
    return redirect('projects:dashboard')

@login_required
def remove_profile_photo(request):
    if request.user.profile_picture:
        request.user.profile_picture.delete(save=True)
        messages.success(request, "Profile photo removed.")
    return redirect('projects:dashboard')
