@echo off
echo Запуск AisBooks...
echo.
call venv\Scripts\activate
python manage.py runserver
pause