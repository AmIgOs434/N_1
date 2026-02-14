"""
Модуль обработки видео с использованием FFmpeg и современных алгоритмов
Поддержка: автоматический трекинг, детекция лиц, умные субтитры
"""

import os
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import logging

import numpy as np
import cv2

logger = logging.getLogger(__name__)


class TrackingMode(Enum):
    """Режимы трекинга камеры"""
    PERSON = "person"  # Трекинг человека (YOLO)
    FACE = "face"  # Трекинг лица (Haar Cascade)
    SPEAKER = "speaker"  # Трекинг говорящего (лицо + VAD)
    STATIC_CENTER = "static_center"  # Статичная камера по центру
    STATIC_WEBCAM = "static_webcam"  # Ручное выделение вебкамеры
    HORIZONTAL = "horizontal"  # Горизонтальное видео с letterbox


class VideoMode(Enum):
    """Типы контента"""
    PODCAST = "podcast"  # Подкаст (2 человека)
    STREAM = "stream"  # Стрим (игра + вебкамера)
    DYNAMIC = "dynamic"  # Динамичный контент
    TALKING_HEAD = "talking_head"  # Говорящая голова


@dataclass
class VideoSegment:
    """Сегмент видео"""
    start: float
    end: float
    title: str
    score: float  # Оценка интересности
    tags: List[str]  # Теги для описания
    
    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class ProcessingConfig:
    """Конфигурация обработки видео"""
    
    # Основные параметры
    input_path: str
    output_dir: str
    mode: VideoMode = VideoMode.DYNAMIC
    tracking_mode: TrackingMode = TrackingMode.PERSON
    
    # Параметры вывода
    output_width: int = 1080
    output_height: int = 1920
    fps: int = 30
    
    # Трекинг
    detect_every_n_frames: int = 10
    max_speed_px_per_sec: float = 260.0
    target_ema_alpha: float = 0.35
    
    # Субтитры
    whisper_model: str = "base"
    whisper_language: str = "ru"
    subtitle_font_size: int = 56
    subtitle_position: float = 0.82  # От верха (0.0-1.0)
    
    # Нарезка
    min_segment_duration: float = 15.0
    max_segment_duration: float = 60.0
    max_segments: int = 10
    
    # AI анализ
    use_ai_analysis: bool = True
    openai_api_key: Optional[str] = None
    openai_base_url: str = "https://api.proxyapi.ru/openai/v1"
    openai_model: str = "gpt-4"


class VideoInfo:
    """Информация о видео файле"""
    
    def __init__(self, path: str):
        self.path = Path(path)
        self._info = None
        self._load_info()
    
    def _load_info(self):
        """Загрузка информации через ffprobe"""
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            str(self.path)
        ]
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            self._info = json.loads(result.stdout)
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to get video info: {e}")
            raise
    
    @property
    def duration(self) -> float:
        """Длительность в секундах"""
        return float(self._info['format']['duration'])
    
    @property
    def width(self) -> int:
        """Ширина видео"""
        for stream in self._info['streams']:
            if stream['codec_type'] == 'video':
                return int(stream['width'])
        return 0
    
    @property
    def height(self) -> int:
        """Высота видео"""
        for stream in self._info['streams']:
            if stream['codec_type'] == 'video':
                return int(stream['height'])
        return 0
    
    @property
    def fps(self) -> float:
        """FPS видео"""
        for stream in self._info['streams']:
            if stream['codec_type'] == 'video':
                fps_str = stream['r_frame_rate']
                num, den = map(int, fps_str.split('/'))
                return num / den if den != 0 else 30.0
        return 30.0
    
    @property
    def has_audio(self) -> bool:
        """Есть ли аудио дорожка"""
        for stream in self._info['streams']:
            if stream['codec_type'] == 'audio':
                return True
        return False


class VideoProcessor:
    """Основной класс обработки видео"""
    
    def __init__(self, config: ProcessingConfig):
        self.config = config
        self.video_info = VideoInfo(config.input_path)
        
        # Инициализация детекторов
        self._init_detectors()
        
        logger.info(f"Video processor initialized: {self.video_info.width}x{self.video_info.height}, "
                   f"{self.video_info.duration:.2f}s, {self.video_info.fps:.2f}fps")
    
    def _init_detectors(self):
        """Инициализация детекторов"""
        # Детектор лиц (быстрый Haar Cascade)
        cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        
        # YOLO будет загружен при необходимости (lazy loading)
        self.yolo_model = None
    
    def _load_yolo(self):
        """Ленивая загрузка YOLO"""
        if self.yolo_model is None:
            try:
                from ultralytics import YOLO
                self.yolo_model = YOLO('yolov8n.pt')  # Nano модель для скорости
                logger.info("YOLO model loaded")
            except Exception as e:
                logger.error(f"Failed to load YOLO: {e}")
                raise
    
    async def process(self, progress_callback=None) -> List[str]:
        """
        Основной метод обработки видео
        
        Returns:
            List[str]: Пути к созданным видео файлам
        """
        try:
            # 1. Анализ видео и выбор интересных моментов
            if progress_callback:
                await progress_callback("Анализ видео...", 0, 100)
            
            segments = await self._analyze_and_segment()
            
            # 2. Обработка каждого сегмента
            output_files = []
            total_segments = len(segments)
            
            for i, segment in enumerate(segments):
                if progress_callback:
                    progress = int((i / total_segments) * 100)
                    await progress_callback(
                        f"Обработка сегмента {i+1}/{total_segments}: {segment.title}",
                        progress,
                        100
                    )
                
                output_file = await self._process_segment(segment, i)
                output_files.append(output_file)
            
            if progress_callback:
                await progress_callback("Готово!", 100, 100)
            
            return output_files
            
        except Exception as e:
            logger.error(f"Processing error: {e}")
            raise
    
    async def _analyze_and_segment(self) -> List[VideoSegment]:
        """
        Анализ видео и выбор интересных моментов
        
        Использует:
        - VAD (Voice Activity Detection) для определения речи
        - Scene detection для определения смены сцен
        - AI анализ транскрипции для выбора лучших моментов
        """
        logger.info("Analyzing video for interesting moments...")
        
        # 1. Транскрипция аудио
        transcript = await self._transcribe_audio()
        
        # 2. Детекция сцен
        scene_changes = await self._detect_scenes()
        
        # 3. AI анализ для выбора лучших моментов
        if self.config.use_ai_analysis and self.config.openai_api_key:
            segments = await self._ai_segment_selection(transcript, scene_changes)
        else:
            # Простая нарезка по времени
            segments = self._simple_segmentation()
        
        return segments
    
    async def _transcribe_audio(self) -> Dict[str, Any]:
        """Транскрипция аудио с временными метками"""
        logger.info("Transcribing audio...")
        
        try:
            import stable_whisper
            
            model = stable_whisper.load_model(
                self.config.whisper_model,
                device='cpu'
            )
            
            result = model.transcribe(
                str(self.config.input_path),
                language=self.config.whisper_language,
                word_timestamps=True,
                verbose=False
            )
            
            # Нормализация результата
            words = []
            for segment in result.segments:
                for word in segment.words:
                    words.append({
                        'word': word.word.strip(),
                        'start': float(word.start),
                        'end': float(word.end),
                        'confidence': float(getattr(word, 'confidence', 1.0))
                    })
            
            return {
                'text': result.text,
                'words': words,
                'language': result.language
            }
            
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return {'text': '', 'words': [], 'language': 'ru'}
    
    async def _detect_scenes(self) -> List[float]:
        """Детекция смены сцен"""
        logger.info("Detecting scene changes...")
        
        try:
            from scenedetect import detect, ContentDetector
            
            scene_list = detect(
                str(self.config.input_path),
                ContentDetector(threshold=27.0)
            )
            
            # Возвращаем только временные метки
            timestamps = [scene[0].get_seconds() for scene in scene_list]
            
            logger.info(f"Detected {len(timestamps)} scene changes")
            return timestamps
            
        except Exception as e:
            logger.error(f"Scene detection error: {e}")
            return []
    
    async def _ai_segment_selection(self, transcript: Dict, scene_changes: List[float]) -> List[VideoSegment]:
        """AI-выбор лучших моментов на основе транскрипции"""
        logger.info("Using AI for segment selection...")
        
        from openai import OpenAI
        
        client = OpenAI(
            api_key=self.config.openai_api_key,
            base_url=self.config.openai_base_url
        )
        
        prompt = f"""
Ты - профессиональный монтажер коротких вирусных видео для TikTok/YouTube Shorts.

Проанализируй транскрипцию видео и выбери {self.config.max_segments} самых интересных моментов.

КРИТЕРИИ:
1. Первые 2-3 секунды должны ЦЕПЛЯТЬ (хук)
2. Избегай пустых моментов и водянистых подводок
3. Ищи конфликты, эмоции, юмор, неожиданные повороты
4. Каждый момент должен быть понятен без контекста
5. Длительность: {self.config.min_segment_duration}-{self.config.max_segment_duration} секунд

ТРАНСКРИПЦИЯ:
{transcript['text'][:4000]}  # Ограничиваем для токенов

Верни JSON:
{{
  "segments": [
    {{
      "start": 10.5,
      "end": 45.2,
      "title": "Короткое описание момента",
      "score": 0.95,
      "tags": ["эмоции", "юмор"]
    }}
  ]
}}
"""
        
        try:
            response = client.chat.completions.create(
                model=self.config.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            
            # Парсинг JSON из ответа
            import re
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                
                segments = []
                for seg_data in data.get('segments', []):
                    segments.append(VideoSegment(
                        start=float(seg_data['start']),
                        end=float(seg_data['end']),
                        title=seg_data.get('title', 'Segment'),
                        score=float(seg_data.get('score', 0.8)),
                        tags=seg_data.get('tags', [])
                    ))
                
                return segments
            
        except Exception as e:
            logger.error(f"AI segment selection error: {e}")
        
        # Fallback к простой нарезке
        return self._simple_segmentation()
    
    def _simple_segmentation(self) -> List[VideoSegment]:
        """Простая нарезка видео на сегменты"""
        segments = []
        current_time = 0.0
        segment_idx = 0
        
        while current_time < self.video_info.duration and segment_idx < self.config.max_segments:
            end_time = min(
                current_time + self.config.max_segment_duration,
                self.video_info.duration
            )
            
            if (end_time - current_time) >= self.config.min_segment_duration:
                segments.append(VideoSegment(
                    start=current_time,
                    end=end_time,
                    title=f"Segment {segment_idx + 1}",
                    score=0.5,
                    tags=[]
                ))
                segment_idx += 1
            
            current_time = end_time
        
        return segments
    
    async def _process_segment(self, segment: VideoSegment, index: int) -> str:
        """Обработка одного сегмента"""
        logger.info(f"Processing segment {index}: {segment.title} ({segment.duration:.1f}s)")
        
        # Генерация имени выходного файла
        safe_title = "".join(c for c in segment.title if c.isalnum() or c in (' ', '-', '_'))[:50]
        output_filename = f"{index+1:02d}_{safe_title}_{int(segment.start)}-{int(segment.end)}.mp4"
        output_path = Path(self.config.output_dir) / output_filename
        
        # Вырезка сегмента
        temp_segment = await self._extract_segment(segment)
        
        # Создание вертикального видео с трекингом
        vertical_video = await self._create_vertical_video(temp_segment, segment)
        
        # Добавление субтитров
        final_video = await self._add_subtitles(vertical_video, segment)
        
        # Перемещение в выходную директорию
        final_video.rename(output_path)
        
        logger.info(f"Segment processed: {output_path}")
        return str(output_path)
    
    async def _extract_segment(self, segment: VideoSegment) -> Path:
        """Вырезка сегмента из исходного видео"""
        temp_file = Path(tempfile.mktemp(suffix='.mp4'))
        
        cmd = [
            'ffmpeg',
            '-y',
            '-ss', str(segment.start),
            '-t', str(segment.duration),
            '-i', str(self.config.input_path),
            '-c', 'copy',  # Копирование без перекодирования (быстро)
            '-avoid_negative_ts', 'make_zero',
            str(temp_file)
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
        return temp_file
    
    async def _create_vertical_video(self, input_path: Path, segment: VideoSegment) -> Path:
        """Создание вертикального видео с трекингом"""
        output_path = Path(tempfile.mktemp(suffix='_vertical.mp4'))
        
        # В зависимости от режима трекинга используем разные подходы
        if self.config.tracking_mode == TrackingMode.STATIC_CENTER:
            # Простой центральный кроп
            await self._crop_center(input_path, output_path)
        
        elif self.config.tracking_mode == TrackingMode.HORIZONTAL:
            # Letterbox - горизонтальное в вертикальном
            await self._letterbox(input_path, output_path)
        
        else:
            # Умный трекинг (person/face/speaker)
            await self._smart_tracking(input_path, output_path, segment)
        
        return output_path
    
    async def _crop_center(self, input_path: Path, output_path: Path):
        """Простой центральный кроп в 9:16"""
        cmd = [
            'ffmpeg',
            '-y',
            '-i', str(input_path),
            '-vf', f'crop={self.config.output_width}:{self.config.output_height}',
            '-c:a', 'copy',
            str(output_path)
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
    
    async def _letterbox(self, input_path: Path, output_path: Path):
        """Letterbox - помещаем горизонтальное видео в вертикальный формат"""
        cmd = [
            'ffmpeg',
            '-y',
            '-i', str(input_path),
            '-vf', (
                f'scale={self.config.output_width}:-1,'
                f'pad={self.config.output_width}:{self.config.output_height}:'
                f'0:(oh-ih)/2:black'
            ),
            '-c:a', 'copy',
            str(output_path)
        ]
        
        subprocess.run(cmd, check=True, capture_output=True)
    
    async def _smart_tracking(self, input_path: Path, output_path: Path, segment: VideoSegment):
        """Умный трекинг объектов с плавным движением камеры"""
        from tracking import SmoothTracker, create_detector, TrackerType
        
        # Загрузка YOLO если нужно
        if self.config.tracking_mode == TrackingMode.PERSON:
            self._load_yolo()
        
        # Открываем видео
        cap = cv2.VideoCapture(str(input_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        frame_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        frame_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Создаем трекер
        tracker = SmoothTracker(
            frame_width=frame_width,
            frame_height=frame_height,
            target_width=self.config.output_width,
            target_height=self.config.output_height,
            max_speed=self.config.max_speed_px_per_sec,
            ema_alpha=self.config.target_ema_alpha
        )
        
        # Создаем детектор
        if self.config.tracking_mode == TrackingMode.PERSON:
            detector = self.yolo_model
            detect_fn = lambda f: self._yolo_detect(f)
        else:
            detect_fn = lambda f: self._face_detect(f)
        
        # Временный файл для видео без аудио
        temp_video = str(output_path) + '.temp.mp4'
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(
            temp_video,
            fourcc,
            fps,
            (self.config.output_width, self.config.output_height)
        )
        
        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Детекция каждые N кадров
            detection = None
            if frame_idx % self.config.detect_every_n_frames == 0:
                detection = detect_fn(frame)
            
            # Обновляем позицию трекера
            center_x, center_y = tracker.update(detection, fps)
            
            # Кропаем кадр
            x1, y1, x2, y2 = tracker.get_crop_bbox()
            cropped = frame[y1:y2, x1:x2]
            
            # Ресайз до нужного размера
            if cropped.shape[:2] != (self.config.output_height, self.config.output_width):
                cropped = cv2.resize(cropped, (self.config.output_width, self.config.output_height))
            
            out.write(cropped)
            frame_idx += 1
        
        cap.release()
        out.release()
        
        # Добавляем аудио обратно
        cmd = [
            'ffmpeg', '-y',
            '-i', temp_video,
            '-i', str(input_path),
            '-c:v', 'copy',
            '-c:a', 'aac',
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-shortest',
            str(output_path)
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        
        # Удаляем временный файл
        Path(temp_video).unlink()
    
    def _yolo_detect(self, frame):
        """YOLO детекция людей"""
        from tracking import TrackingResult
        results = self.yolo_model(frame, verbose=False, classes=[0])
        
        if len(results) == 0 or len(results[0].boxes) == 0:
            return None
        
        boxes = results[0].boxes
        best_result = None
        best_score = 0
        
        for box in boxes:
            conf = float(box.conf[0])
            x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
            width = x2 - x1
            height = y2 - y1
            area = width * height
            score = conf * np.sqrt(area)
            
            if score > best_score:
                best_score = score
                best_result = TrackingResult(
                    bbox=(int(x1), int(y1), int(width), int(height)),
                    confidence=conf,
                    center=(int((x1 + x2) / 2), int((y1 + y2) / 2)),
                    area=area
                )
        
        return best_result
    
    def _face_detect(self, frame):
        """Детекция лиц"""
        from tracking import TrackingResult
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(gray, 1.1, 5, minSize=(50, 50))
        
        if len(faces) == 0:
            return None
        
        largest = max(faces, key=lambda f: f[2] * f[3])
        x, y, w, h = largest
        
        return TrackingResult(
            bbox=(int(x), int(y), int(w), int(h)),
            confidence=1.0,
            center=(int(x + w/2), int(y + h/2)),
            area=float(w * h)
        )
    
    async def _add_subtitles(self, input_path: Path, segment: VideoSegment) -> Path:
        """Добавление субтитров к видео"""
        from subtitle_engine import SubtitleEngine, Word
        
        output_path = Path(tempfile.mktemp(suffix='_subs.mp4'))
        
        # Получаем транскрипцию сегмента
        transcript = await self._transcribe_audio(str(input_path))
        words = [
            Word(
                text=w['word'],
                start=w['start'],
                end=w['end'],
                confidence=w.get('confidence', 1.0)
            )
            for w in transcript['words']
        ]
        
        if not words:
            # Нет субтитров - просто копируем
            import shutil
            shutil.copy2(input_path, output_path)
            return output_path
        
        # Создаем движок субтитров
        engine = SubtitleEngine(
            font_size=self.config.subtitle_font_size,
            position_y=self.config.subtitle_position
        )
        
        # Создаем группы субтитров
        groups = engine.create_groups(words)
        
        # Обрабатываем видео с субтитрами
        cap = cv2.VideoCapture(str(input_path))
        fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        temp_video = str(output_path) + '.temp.mp4'
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_video, fourcc, fps, (width, height))
        
        frame_idx = 0
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            time_sec = frame_idx / fps
            frame_with_subs = engine.render_subtitle(frame, groups, time_sec)
            out.write(frame_with_subs)
            frame_idx += 1
        
        cap.release()
        out.release()
        
        # Добавляем аудио
        cmd = [
            'ffmpeg', '-y',
            '-i', temp_video,
            '-i', str(input_path),
            '-c:v', 'libx264',
            '-c:a', 'aac',
            '-map', '0:v:0',
            '-map', '1:a:0',
            '-shortest',
            str(output_path)
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        
        Path(temp_video).unlink()
        return output_path


def test_processor():
    """Тест обработчика"""
    config = ProcessingConfig(
        input_path="test_video.mp4",
        output_dir="./output",
        mode=VideoMode.DYNAMIC,
        tracking_mode=TrackingMode.PERSON
    )
    
    processor = VideoProcessor(config)
    print(f"Video info: {processor.video_info.width}x{processor.video_info.height}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    test_processor()
