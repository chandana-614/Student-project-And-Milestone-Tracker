import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'project_tracker.settings')
django.setup()

from django.contrib.auth import get_user_model
User = get_user_model()

user, created = User.objects.get_or_create(username='admin')
user.set_password('admin123')
user.is_staff = True
user.is_superuser = True
user.role = 'ADMIN'
user.save()

if created:
    print('Admin user created successfully!')
else:
    print('Existing admin user updated to superuser successfully!')
print('Username: admin')
print('Password: admin123')
