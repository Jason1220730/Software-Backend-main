import os

python_exe = os.path.join('.venv', 'Scripts', 'python.exe')
# 检测模型变化，生成迁移文件
os.system(f'"{python_exe}" manage.py makemigrations')
# 把迁移真正应用到数据库建表
os.system(f'"{python_exe}" manage.py migrate')
# 启动服务
os.system(f'"{python_exe}" manage.py runserver 0.0.0.0:8000')
print("The backend is running!")