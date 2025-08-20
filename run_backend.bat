@echo off
echo Starting BDC Backend Server...
cd backend
call venv\Scripts\activate
python start.py
pause
