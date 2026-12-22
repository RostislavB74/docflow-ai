@echo off
cd /d D:\Projects\docflow-ai\backend
D:\Projects\docflow-ai\backend\venv\Scripts\python.exe -m celery -A settings worker --pool=solo -B -l info >> D:\Projects\docflow-ai\celery.log 2>&1
