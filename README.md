# 🎬 AI Clip Creator v2.0

Автоматическое создание профессиональных вертикальных видео (YouTube Shorts / TikTok / Reels) с использованием AI для анализа контента, умного трекинга камеры и автоматической генерации субтитров.

## ✨ Ключевые возможности

### 🤖 AI-Анализ контента
- **Умный выбор моментов**: GPT-4 анализирует транскрипцию и выбирает самые вирусные моменты
- **Детекция сцен**: Автоматическое определение смены сцен для точной нарезки
- **Voice Activity Detection**: Анализ речевой активности для оптимального трекинга

### 📹 Умная обработка видео
- **Автоматический трекинг**:
  - Трекинг человека (YOLO v8)
  - Трекинг лица (Haar Cascade + DNN)
  - Трекинг говорящего (лицо + VAD)
  - Статичный режим
  - Letterbox режим

- **Режимы контента**:
  - 🎙️ Подкаст (2 человека)
  - 🎮 Стрим (игра + вебкамера)
  - ⚡ Динамичный контент
  - 💬 Говорящая голова

### 📝 Профессиональные субтитры
- **Whisper AI** для точной транскрипции
- Умная разбивка на строки без обрезания слов
- Анимация подсветки текущего слова
- Настраиваемый дизайн (шрифт, цвет, позиция)

### 🎨 Современный интерфейс
- Интуитивный веб-интерфейс
- Реал-тайм прогресс обработки через WebSocket
- Библиотека готовых видео
- Встроенный редактор (в разработке)

## 🚀 Быстрый старт

### Требования
- Python 3.10+
- FFmpeg
- CUDA (опционально, для GPU ускорения)

### Установка

1. **Клонируйте репозиторий**
```bash
cd update_version
```

2. **Создайте виртуальное окружение**
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

3. **Установите зависимости**
```bash
pip install -r requirements.txt
```

4. **Установите FFmpeg**

**Windows:**
```bash
# Скачайте с https://ffmpeg.org/download.html
# Добавьте в PATH
```

**Linux:**
```bash
sudo apt update
sudo apt install ffmpeg
```

**Mac:**
```bash
brew install ffmpeg
```

5. **Настройте API ключи**

Создайте файл `.env`:
```env
OPENAI_API_KEY=sk-your-key-here
OPENAI_BASE_URL=https://api.proxyapi.ru/openai/v1
```

### Запуск

```bash
python app.py
```

Откройте в браузере: http://localhost:9000

## 📖 Использование

### 1. Базовая обработка

**Через веб-интерфейс:**
1. Откройте http://localhost:9000
2. Вставьте YouTube URL или загрузите файл
3. Выберите режим контента и трекинга
4. Нажмите "Начать обработку"

**Через API:**
```python
import requests

response = requests.post('http://localhost:9000/api/process/auto', json={
    'input_path': 'path/to/video.mp4',
    'mode': 'dynamic',
    'tracking_mode': 'person',
    'max_segments': 5
})

job_id = response.json()['job_id']
```

### 2. Настройка параметров

**Режимы трекинга:**
- `person` - Умный трекинг человека (рекомендуется)
- `face` - Трекинг лица
- `speaker` - Трекинг говорящего (лучше для подкастов)
- `static_center` - Статичная камера по центру
- `horizontal` - Горизонтальное с letterbox

**Режимы контента:**
- `podcast` - Подкаст (оптимизация для 2 человек)
- `stream` - Стрим (детекция игровой области + вебкамера)
- `dynamic` - Динамичный контент (универсальный)
- `talking_head` - Говорящая голова (один человек)

### 3. Продвинутая конфигурация

```python
from video_processor import VideoProcessor, ProcessingConfig, VideoMode, TrackingMode

config = ProcessingConfig(
    input_path='video.mp4',
    output_dir='./output',
    mode=VideoMode.DYNAMIC,
    tracking_mode=TrackingMode.PERSON,
    
    # Параметры вывода
    output_width=1080,
    output_height=1920,
    fps=30,
    
    # Трекинг
    detect_every_n_frames=10,
    max_speed_px_per_sec=260.0,
    target_ema_alpha=0.35,
    
    # Субтитры
    whisper_model='base',
    whisper_language='ru',
    subtitle_font_size=56,
    
    # Нарезка
    min_segment_duration=15.0,
    max_segment_duration=60.0,
    max_segments=10,
    
    # AI
    use_ai_analysis=True,
    openai_api_key='sk-...'
)

processor = VideoProcessor(config)
output_files = await processor.process()
```

## 🎯 Лучшие практики

### Для подкастов
```python
config = ProcessingConfig(
    mode=VideoMode.PODCAST,
    tracking_mode=TrackingMode.SPEAKER,
    max_segment_duration=45.0
)
```

### Для стримов
```python
config = ProcessingConfig(
    mode=VideoMode.STREAM,
    tracking_mode=TrackingMode.PERSON,
    min_segment_duration=20.0
)
```

### Для динамичного контента
```python
config = ProcessingConfig(
    mode=VideoMode.DYNAMIC,
    tracking_mode=TrackingMode.PERSON,
    detect_every_n_frames=5,  # Чаще детектируем для быстрых движений
    max_speed_px_per_sec=350.0
)
```

## 🔧 Архитектура

```
update_version/
├── app.py                 # Главный сервер FastAPI
├── video_processor.py     # Ядро обработки видео
├── tracking.py           # Алгоритмы трекинга
├── subtitle_engine.py    # Генерация субтитров
├── scene_detector.py     # Детекция сцен
├── ai_analyzer.py        # AI анализ контента
├── static/
│   └── index.html        # Веб-интерфейс
├── work/                 # Рабочие файлы
├── out/                  # Готовые видео
└── requirements.txt      # Зависимости
```

## 📊 Производительность

**Типичное время обработки:**
- 10 минут видео → ~5-8 минут (CPU)
- 10 минут видео → ~2-3 минуты (GPU)

**Рекомендуемые характеристики:**
- CPU: 4+ ядра
- RAM: 8+ GB
- GPU: NVIDIA с 4+ GB VRAM (опционально)
- Диск: 10+ GB свободного места

## 🐛 Решение проблем

### FFmpeg не найден
```bash
# Убедитесь, что FFmpeg в PATH
ffmpeg -version

# Windows: добавьте в PATH
setx PATH "%PATH%;C:\path\to\ffmpeg\bin"
```

### CUDA ошибки
```bash
# Установите CPU версию PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### Ошибки Whisper
```bash
# Переустановите с зависимостями
pip uninstall stable-ts
pip install stable-ts --no-cache-dir
```

## 🚦 Roadmap

- [x] Базовая обработка видео
- [x] AI анализ контента
- [x] Умный трекинг
- [x] Автоматические субтитры
- [x] Веб-интерфейс
- [ ] Встроенный редактор
- [ ] Пакетная обработка
- [ ] Шаблоны стилей
- [ ] Публикация в соцсети
- [ ] GPU оптимизация
- [ ] Облачная версия

## 📝 Лицензия

MIT License - свободно используйте в коммерческих проектах

## 🤝 Поддержка

- 📧 Email: support@example.com
- 💬 Telegram: @aiclipssupport
- 🐛 Issues: GitHub Issues

## 🌟 Credits

- YOLOv8 by Ultralytics
- Whisper by OpenAI
- FastAPI by Sebastián Ramírez
- FFmpeg by FFmpeg team

---

**Создано с ❤️ для создателей контента**

*v2.0 - Полностью переработанная версия с фокусом на качество и автоматизацию*
