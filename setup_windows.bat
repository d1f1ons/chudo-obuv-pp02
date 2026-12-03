@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo === Установка Чудо Обувь ===
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
if exist .env goto run_setup
set /p db_password=Введите пароль пользователя postgres: 
(echo CHUDO_DB_PASSWORD=%db_password%) > .env
:run_setup
.venv\Scripts\python.exe src\setup_db.py
pause
