#!/usr/bin/env python3
"""
Скрипт быстрой установки AI Clip Creator v2.0
Автоматическая настройка окружения и проверка зависимостей
"""

import os
import sys
import subprocess
import platform
from pathlib import Path


def print_header(text):
    """Красивый заголовок"""
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60 + "\n")


def check_python_version():
    """Проверка версии Python"""
    print("🐍 Проверка версии Python...")
    
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"❌ Требуется Python 3.10+, у вас: {version.major}.{version.minor}")
        print("   Скачайте с https://www.python.org/")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_ffmpeg():
    """Проверка FFmpeg"""
    print("🎬 Проверка FFmpeg...")
    
    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            timeout=5
        )
        
        if result.returncode == 0:
            version_line = result.stdout.decode().split('\n')[0]
            print(f"✅ {version_line}")
            return True
    except (FileNotFoundError, subprocess.TimeoutExpired):
        pass
    
    print("❌ FFmpeg не найден")
    print("\n   Установка:")
    
    system = platform.system()
    if system == "Windows":
        print("   1. Скачайте: https://ffmpeg.org/download.html")
        print("   2. Распакуйте и добавьте в PATH")
    elif system == "Darwin":  # macOS
        print("   brew install ffmpeg")
    else:  # Linux
        print("   sudo apt-get install ffmpeg  # Debian/Ubuntu")
        print("   sudo yum install ffmpeg      # CentOS/RHEL")
    
    return False


def create_venv():
    """Создание виртуального окружения"""
    print("📦 Создание виртуального окружения...")
    
    venv_path = Path("venv")
    if venv_path.exists():
        print("✅ Виртуальное окружение уже существует")
        return True
    
    try:
        subprocess.run([sys.executable, "-m", "venv", "venv"], check=True)
        print("✅ Виртуальное окружение создано")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка создания venv: {e}")
        return False


def install_dependencies():
    """Установка зависимостей"""
    print("📚 Установка зависимостей...")
    
    # Определяем путь к pip в venv
    system = platform.system()
    if system == "Windows":
        pip_path = Path("venv/Scripts/pip.exe")
    else:
        pip_path = Path("venv/bin/pip")
    
    if not pip_path.exists():
        print(f"❌ pip не найден: {pip_path}")
        return False
    
    try:
        # Обновляем pip
        print("   Обновление pip...")
        subprocess.run(
            [str(pip_path), "install", "--upgrade", "pip"],
            check=True,
            stdout=subprocess.DEVNULL
        )
        
        # Устанавливаем зависимости
        print("   Установка пакетов (это может занять несколько минут)...")
        subprocess.run(
            [str(pip_path), "install", "-r", "requirements.txt"],
            check=True
        )
        
        print("✅ Все зависимости установлены")
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ Ошибка установки: {e}")
        return False


def create_env_file():
    """Создание .env файла"""
    print("⚙️  Настройка конфигурации...")
    
    env_path = Path(".env")
    if env_path.exists():
        print("✅ Файл .env уже существует")
        return True
    
    example_path = Path(".env.example")
    if not example_path.exists():
        print("❌ .env.example не найден")
        return False
    
    # Копируем example
    env_path.write_text(example_path.read_text())
    print("✅ Создан .env из шаблона")
    print("\n⚠️  ВАЖНО: Отредактируйте .env и добавьте ваш OpenAI API ключ!")
    
    return True


def create_directories():
    """Создание необходимых директорий"""
    print("📁 Создание директорий...")
    
    dirs = [
        "work",
        "work/download",
        "work/segments",
        "work/uploads",
        "work/oauth/clients",
        "work/oauth/tokens",
        "out",
        "preview",
        "assets/overlays",
        "assets/music",
    ]
    
    for dir_path in dirs:
        Path(dir_path).mkdir(parents=True, exist_ok=True)
    
    print(f"✅ Создано {len(dirs)} директорий")
    return True


def print_next_steps():
    """Вывод следующих шагов"""
    print_header("🎉 Установка завершена!")
    
    print("Следующие шаги:\n")
    print("1. Отредактируйте .env и добавьте OpenAI API ключ:")
    print("   OPENAI_API_KEY=sk-your-key-here\n")
    
    print("2. Запустите сервер:\n")
    
    system = platform.system()
    if system == "Windows":
        print("   start.bat\n")
    else:
        print("   ./start.sh\n")
    
    print("3. Откройте в браузере:")
    print("   http://localhost:9000\n")
    
    print("📖 Документация: README.md")
    print("🐛 Проблемы: https://github.com/your-repo/issues")
    print("\n" + "="*60 + "\n")


def main():
    """Основная функция"""
    print_header("AI Clip Creator v2.0 - Установка")
    
    # Проверки
    if not check_python_version():
        return 1
    
    if not check_ffmpeg():
        print("\n⚠️  FFmpeg нужен для работы. Установите его и запустите скрипт снова.")
        return 1
    
    # Установка
    if not create_venv():
        return 1
    
    if not install_dependencies():
        return 1
    
    if not create_env_file():
        return 1
    
    if not create_directories():
        return 1
    
    # Готово
    print_next_steps()
    return 0


if __name__ == "__main__":
    sys.exit(main())
