import os
import sys

python_exe = sys.executable
# 检测模型变化，生成迁移文件
os.system(f'"{python_exe}" manage.py makemigrations')
# 把迁移真正应用到数据库建表
os.system(f'"{python_exe}" manage.py migrate')
print("The backend is running!")
# 启动服务
os.system(f'"{python_exe}" manage.py runserver 127.0.0.1:8000')