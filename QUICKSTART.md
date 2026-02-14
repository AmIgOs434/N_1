# 🚀 Быстрый старт - AI Clip Creator v2.0

Это переработанная версия с современным стеком технологий и улучшенным функционалом.

## ⚡ Установка за 3 минуты

### 1. Автоматическая установка

```bash
# Клонируйте или распакуйте проект
cd update_version

# Запустите установщик
python install.py
```

Установщик автоматически:
- ✅ Проверит Python и FFmpeg
- ✅ Создаст виртуальное окружение
- ✅ Установит все зависимости
- ✅ Создаст необходимые директории
- ✅ Настроит конфигурацию

### 2. Добавьте API ключ

Отредактируйте `.env`:
```env
OPENAI_API_KEY=sk-your-key-here
```

### 3. Запустите

**Windows:**
```cmd
start.bat
```

**Linux/Mac:**
```bash
./start.sh
```

**Или вручную:**
```bash
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

python app.py
```

Откройте: **http://localhost:9000**

---

## 🎯 Первое использование

### Создание первого клипа

1. **Откройте веб-интерфейс** - http://localhost:9000

2. **Загрузите видео:**
   - Вставьте YouTube URL, или
   - Загрузите локальный файл

3. **Выберите настройки:**
   - Режим контента (подкаст, стрим, динамичный)
   - Трекинг камеры (умный, лицо, статичный)
   - Количество клипов (1-10)

4. **Нажмите "Начать обработку"**

5. **Ждите результата** - система автоматически:
   - 🎤 Транскрибирует речь
   - 🤖 Выберет интересные моменты (AI)
   - 📹 Создаст вертикальные клипы
   - 📝 Добавит субтитры
   - ✅ Готово!

---

## 📋 Что нового в v2.0

### ✨ Улучшения

| Функция | v1.0 | v2.0 |
|---------|------|------|
| **UI** | Базовый | Современный с WebSocket |
| **Трекинг** | Простой | Умный с EMA сглаживанием |
| **AI анализ** | Ручной | Автоматический GPT-4 |
| **Субтитры** | Базовые | Анимированные, без обрезов |
| **Режимы** | 1 | 4 (подкаст, стрим, динамика) |
| **API** | Нет | REST API + WebSocket |

### 🆕 Новые возможности

1. **AI-выбор моментов** 🤖
   - GPT-4 анализирует транскрипцию
   - Выбирает самые вирусные моменты
   - Учитывает хуки, эмоции, юмор

2. **Умный трекинг** 📹
   - YOLO v8 для детекции людей
   - Haar Cascade для лиц
   - VAD для трекинга говорящего
   - Плавное движение камеры

3. **Режимы контента** 🎬
   - Подкаст (2 человека)
   - Стрим (игра + вебкамера)
   - Динамичный контент
   - Talking head

4. **Профессиональные субтитры** 📝
   - Умная разбивка без обрезов
   - Анимация подсветки слова
   - Настраиваемый дизайн

5. **Современный интерфейс** 💻
   - Реал-тайм прогресс
   - Библиотека видео
   - Встроенный предпросмотр

---

## 🎨 Примеры использования

### Подкаст

```python
config = ProcessingConfig(
    input_path='podcast.mp4',
    mode=VideoMode.PODCAST,
    tracking_mode=TrackingMode.SPEAKER,
    max_segments=8
)
```

**Результат:** 8 вертикальных клипов с трекингом говорящего

### Стрим

```python
config = ProcessingConfig(
    input_path='stream.mp4',
    mode=VideoMode.STREAM,
    tracking_mode=TrackingMode.PERSON,
    min_segment_duration=20.0
)
```

**Результат:** Клипы с захватом игры + вебкамеры

### Видеоблог

```python
config = ProcessingConfig(
    input_path='vlog.mp4',
    mode=VideoMode.DYNAMIC,
    tracking_mode=TrackingMode.FACE,
    max_segments=5
)
```

**Результат:** 5 динамичных клипов с трекингом лица

---

## 🔧 Настройка

### Базовые параметры

Отредактируйте `.env`:

```env
# Качество вывода
OUTPUT_WIDTH=1080
OUTPUT_HEIGHT=1920
OUTPUT_FPS=30

# Whisper
WHISPER_MODEL=base  # tiny, base, small, medium, large
WHISPER_LANGUAGE=ru

# Субтитры
SUBTITLE_FONT_SIZE=56
SUBTITLE_POSITION=0.82
SUBTITLE_HIGHLIGHT_COLOR=#FFD700

# Трекинг
DETECT_EVERY_N_FRAMES=10
MAX_SPEED_PX_PER_SEC=260.0
```

### Расширенная конфигурация

Для программного доступа используйте `ProcessingConfig`:

```python
from video_processor import ProcessingConfig, VideoMode, TrackingMode

config = ProcessingConfig(
    # Основное
    input_path='video.mp4',
    output_dir='./output',
    mode=VideoMode.DYNAMIC,
    tracking_mode=TrackingMode.PERSON,
    
    # Детали трекинга
    detect_every_n_frames=10,  # Чем меньше - точнее, но медленнее
    max_speed_px_per_sec=260.0,  # Макс скорость камеры
    target_ema_alpha=0.35,  # Сглаживание (0-1, больше = быстрее)
    
    # Субтитры
    subtitle_font_size=56,
    subtitle_position=0.82,  # 82% от верха
    
    # Сегментация
    min_segment_duration=15.0,
    max_segment_duration=60.0,
    max_segments=10,
    
    # AI
    use_ai_analysis=True,
    openai_api_key='sk-...'
)
```

---

## 📊 Производительность

### Время обработки

| Видео | CPU (i5) | GPU (GTX 1060) |
|-------|----------|----------------|
| 5 мин | ~3 мин | ~1 мин |
| 10 мин | ~6 мин | ~2 мин |
| 30 мин | ~18 мин | ~6 мин |
| 60 мин | ~35 мин | ~12 мин |

### Оптимизация

**Для ускорения:**
- Используйте `whisper_model=tiny` (быстрее, но менее точно)
- Увеличьте `detect_every_n_frames` (меньше детекций)
- Используйте GPU (в 3-4 раза быстрее)

**Для качества:**
- Используйте `whisper_model=medium` или `large`
- Уменьшите `detect_every_n_frames` (точнее трекинг)
- Используйте `tracking_mode=PERSON` (точнее чем FACE)

---

## 🐛 Решение проблем

### FFmpeg не найден

```bash
# Windows: Скачайте и добавьте в PATH
https://ffmpeg.org/download.html

# Linux
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg
```

### CUDA ошибки (GPU)

```bash
# Установите CPU версию PyTorch
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
```

### Ошибки импорта

```bash
# Переустановите зависимости
pip install -r requirements.txt --force-reinstall
```

### Проблемы с памятью

Уменьшите параметры:
```env
WHISPER_MODEL=tiny
MAX_SEGMENTS=5
```

---

## 📚 Дополнительно

### API использование

```python
import requests

# Запуск обработки
response = requests.post('http://localhost:9000/api/process/auto', json={
    'input_path': 'video.mp4',
    'mode': 'dynamic',
    'tracking_mode': 'person'
})

job_id = response.json()['job_id']

# Проверка статуса
status = requests.get(f'http://localhost:9000/api/jobs/{job_id}')
print(status.json())
```

### WebSocket для реал-тайм обновлений

```javascript
const ws = new WebSocket('ws://localhost:9000/ws');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    if (data.type === 'progress') {
        console.log(`Progress: ${data.current}/${data.total}`);
    }
};
```

---

## 🤝 Поддержка

- 📖 **Полная документация:** [README.md](README.md)
- 🐛 **Проблемы:** [GitHub Issues](https://github.com/your-repo/issues)
- 💬 **Обсуждения:** [GitHub Discussions](https://github.com/your-repo/discussions)

---

**Создано с ❤️ для создателей контента**

*Версия 2.0 - Полностью переработанная с фокусом на автоматизацию*
