@echo off
echo Making migrations...
python manage.py makemigrations
if %ERRORLEVEL% NEQ 0 goto :error

echo Migrating database...
python manage.py migrate
if %ERRORLEVEL% NEQ 0 goto :error

echo Populating benchmarks...
python manage.py populate_benchmarks
if %ERRORLEVEL% NEQ 0 goto :error

echo Setup completed successfully!
exit /b 0

:error
echo Setup failed with error code %ERRORLEVEL%.
exit /b %ERRORLEVEL%
