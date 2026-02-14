@echo off
echo ================================================
echo    AI Clip Creator v2.0 - Starting Server
echo ================================================
echo.

REM Проверка Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found!
    echo Please install Python 3.10+ from https://www.python.org/
    pause
    exit /b 1
)

REM Проверка FFmpeg
ffmpeg -version >nul 2>&1
if errorlevel 1 (
    echo WARNING: FFmpeg not found!
    echo Please install FFmpeg from https://ffmpeg.org/download.html
    echo.
)

REM Активация виртуального окружения
if exist venv\Scripts\activate.bat (
    echo Activating virtual environment...
    call venv\Scripts\activate.bat
) else (
    echo Virtual environment not found. Creating...
    python -m venv venv
    call venv\Scripts\activate.bat
    echo Installing dependencies...
    pip install -r requirements.txt
)

REM Проверка .env файла
if not exist .env (
    echo Creating .env file from template...
    copy .env.example .env
    echo.
    echo IMPORTANT: Please edit .env and add your OpenAI API key!
    echo.
    pause
)

REM Запуск сервера
echo.
echo Starting server...
echo Open http://localhost:9000 in your browser
echo Press Ctrl+C to stop
echo.

python app.py

pause
