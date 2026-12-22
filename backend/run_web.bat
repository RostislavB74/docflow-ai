@echo off
cd /d D:\Projects\docflow-ai\backend
D:\Projects\docflow-ai\backend\venv\Scripts\python.exe -m waitress --host=0.0.0.0 --port=8003 --threads=8 settings.wsgi:application >> D:\Projects\docflow-ai\web.log 2>&1
