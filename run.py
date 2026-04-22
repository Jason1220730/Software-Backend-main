import os

python_exe = os.path.join('.venv', 'Scripts', 'python.exe')
os.system(f'"{python_exe}" manage.py makemigrations')
os.system(f'"{python_exe}" manage.py migrate')
os.system(f'"{python_exe}" manage.py runserver 0.0.0.0:8000')
print("The backend is running!")