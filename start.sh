#!/bin/bash

echo "================================================"
echo "   AI Clip Creator v2.0 - Starting Server"
echo "================================================"
echo ""

# Проверка Python
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python not found!"
    echo "Please install Python 3.10+ from https://www.python.org/"
    exit 1
fi

# Проверка FFmpeg
if ! command -v ffmpeg &> /dev/null; then
    echo "WARNING: FFmpeg not found!"
    echo "Please install FFmpeg:"
    echo "  Ubuntu/Debian: sudo apt install ffmpeg"
    echo "  macOS: brew install ffmpeg"
    echo ""
fi

# Активация виртуального окружения
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
else
    echo "Virtual environment not found. Creating..."
    python3 -m venv venv
    source venv/bin/activate
    echo "Installing dependencies..."
    pip install -r requirements.txt
fi

# Проверка .env файла
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo ""
    echo "IMPORTANT: Please edit .env and add your OpenAI API key!"
    echo ""
    read -p "Press Enter to continue..."
fi

# Запуск сервера
echo ""
echo "Starting server..."
echo "Open http://localhost:9000 in your browser"
echo "Press Ctrl+C to stop"
echo ""

python app.py
