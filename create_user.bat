@echo off
cd /d "C:\Users\kalpa\OneDrive\Desktop\FSD"
"C:\Users\kalpa\AppData\Local\Programs\Python\Python312\python.exe" manage.py shell << EOF
from django.contrib.auth.models import User
if not User.objects.filter(username='admin').exists():
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
EOF
