# import os
# os.environ["DEEPFACE_HOME"] = "E:/"
# os.environ["TEMP"] = "E:/Temp"
# os.environ["TMP"] = "E:/Temp"

# # Только после этого импортировать deepface!
# from deepface import DeepFace

# import uuid
# import cv2
# import numpy as np
# import psycopg2
# from flask import Flask, request, jsonify
# from flasgger import Swagger, swag_from
# from ultralytics import YOLO
# import wave
# import hashlib
# import base64
# from gtts import gTTS
# import re
# from datetime import datetime, timedelta
# import threading
# import time
# from pydub import AudioSegment
# from langdetect import detect, LangDetectException
# import json as json_lib

# from zoneinfo import ZoneInfo
# TIMEZONE = ZoneInfo("Asia/Almaty")


# def hash_password(password):
#     """SHA-256 хеш пароля с солью"""
#     salt = "blind_assistant_salt_2026"
#     return hashlib.sha256(f"{salt}{password}".encode()).hexdigest()


# DB_NAME = "blind_app"
# DB_USER = "postgres"
# DB_PASSWORD = "12345"
# DB_HOST = os.environ.get("DB_HOST", "localhost")

# app = Flask(__name__)

# swagger_config = {
#     "headers": [],
#     "specs": [{"endpoint": "apispec", "route": "/apispec.json",
#                "rule_filter": lambda rule: True, "model_filter": lambda tag: True}],
#     "static_url_path": "/flasgger_static",
#     "swagger_ui": True,
#     "specs_route": "/docs/",
# }

# swagger_template = {
#     "swagger": "2.0",
#     "info": {
#         "title": "Blind Assistant API",
#         "description": "Backend для помощника незрячих и слабослышащих людей.",
#         "version": "20.0.0",
#     },
#     "basePath": "/",
#     "schemes": ["http"],
#     "consumes": ["multipart/form-data", "application/json"],
#     "produces": ["application/json"],
#     "tags": [
#         {"name": "General"},
#         {"name": "Auth"},
#         {"name": "Detection"},
#         {"name": "Commands"},
#         {"name": "Notes"},
#         {"name": "Time"},
#         {"name": "Sound"},
#         {"name": "Faces"},
#     ],
# }

# swagger = Swagger(app, config=swagger_config, template=swagger_template)


# @app.after_request
# def after_request(response):
#     response.headers.add('Access-Control-Allow-Origin', '*')
#     response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
#     response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
#     return response


# def get_db_connection():
#     return psycopg2.connect(
#         dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
#     )


# def get_user_id_by_username(username):
#     """
#     Ищет user_id сначала в таблице users (голосовые), затем в text_users (текстовые).
#     Для текстовых добавляет +1_000_000 чтобы не путать с голосовыми в общих таблицах.
#     """
#     try:
#         conn = get_db_connection()
#         cur = conn.cursor()

#         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
#         result = cur.fetchone()
#         if result:
#             cur.close()
#             conn.close()
#             return result[0]

#         # Текстовые пользователи — сдвиг ID на +1 000 000
#         cur.execute("SELECT id FROM text_users WHERE username = %s", (username,))
#         result = cur.fetchone()
#         cur.close()
#         conn.close()
#         if result:
#             return result[0] + 1_000_000

#         return None
#     except Exception as e:
#         print(f"Ошибка получения user_id: {e}")
#         return None


# def save_obstacles_to_db(obstacles, username=None):
#     if not obstacles:
#         return False
#     try:
#         conn = get_db_connection()
#         cur = conn.cursor()
#         user_id = None
#         if username:
#             user_id = get_user_id_by_username(username)
#         saved_count = 0
#         for obs in obstacles:
#             label = obs.get('label', 'unknown')
#             confidence = obs.get('confidence', 0.0)
#             bbox = str(obs.get('bbox', []))
#             distance = obs.get('distance_m')
#             cur.execute(
#                 """INSERT INTO obstacles (label, confidence, bbox, distance, user_id, detected_at)
#                    VALUES (%s, %s, %s, %s, %s, NOW())""",
#                 (label, confidence, bbox, distance, user_id)
#             )
#             saved_count += 1
#         conn.commit()
#         cur.close()
#         conn.close()
#         print(f"✅ Сохранено {saved_count} препятствий в БД")
#         return True
#     except Exception as e:
#         print(f"❌ Ошибка сохранения препятствий: {e}")
#         return False


# # ═══════════════════════════════════════════════════════════════════════
# # ВРЕМЯ
# # ═══════════════════════════════════════════════════════════════════════
# class TimeService:
#     def get_current_time(self):
#         now = datetime.now(TIMEZONE)
#         hours = now.hour
#         minutes = now.minute

#         if minutes == 0:
#             min_word = ""
#         elif minutes == 1:
#             min_word = "минута"
#         elif 2 <= minutes <= 4:
#             min_word = "минуты"
#         else:
#             min_word = "минут"

#         if hours == 1 or hours == 21:
#             hour_word = "час"
#         elif 2 <= hours <= 4 or 22 <= hours <= 24:
#             hour_word = "часа"
#         else:
#             hour_word = "часов"

#         if minutes == 0:
#             time_str = f"Сейчас ровно {hours} {hour_word}"
#         else:
#             time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"

#         return {'time': time_str, 'hour': hours, 'minute': minutes}


# time_service = TimeService()


# # ═══════════════════════════════════════════════════════════════════════
# # ПАРСЕР ВРЕМЕНИ ДЛЯ ЗАМЕТОК
# # ═══════════════════════════════════════════════════════════════════════
# class NaturalTimeParser:
#     WORD_TO_NUM = {
#         'один': 1, 'одного': 1, 'одну': 1,
#         'два': 2, 'двух': 2, 'двенадцать': 12,
#         'три': 3, 'трёх': 3, 'трех': 3,
#         'четыре': 4, 'четырёх': 4, 'четырех': 4,
#         'пять': 5, 'пяти': 5,
#         'шесть': 6, 'шести': 6,
#         'семь': 7, 'семи': 7,
#         'восемь': 8, 'восьми': 8,
#         'девять': 9, 'девяти': 9,
#         'десять': 10, 'десяти': 10,
#         'одиннадцать': 11, 'одиннадцати': 11,
#         'полдень': 12, 'полночь': 0,
#         'тринадцать': 13, 'четырнадцать': 14,
#         'пятнадцать': 15, 'шестнадцать': 16,
#         'семнадцать': 17, 'восемнадцать': 18,
#         'девятнадцать': 19, 'двадцать': 20,
#         'двадцати': 20,
#     }

#     DAYS_OF_WEEK = {
#         'понедельник': 0, 'вторник': 1, 'среду': 2, 'среда': 2,
#         'четверг': 3, 'пятницу': 4, 'пятница': 4,
#         'субботу': 5, 'суббота': 5, 'воскресенье': 6,
#     }

#     def parse(self, text):
#         if not text:
#             return None

#         text = text.lower().strip()
#         now = datetime.now(TIMEZONE)
#         result_date = now.date()
#         result_hour = None
#         result_minute = 0

#         m = re.search(r'через\s+(\d+)\s*(минут|час)', text)
#         if m:
#             amount = int(m.group(1))
#             unit = m.group(2)
#             if 'час' in unit:
#                 return now + timedelta(hours=amount)
#             else:
#                 return now + timedelta(minutes=amount)

#         m = re.search(r'через\s+(час|минуту|полчаса)', text)
#         if m:
#             unit = m.group(1)
#             if unit == 'час':
#                 return now + timedelta(hours=1)
#             elif unit == 'полчаса':
#                 return now + timedelta(minutes=30)
#             else:
#                 return now + timedelta(minutes=1)

#         if 'послезавтра' in text:
#             result_date = (now + timedelta(days=2)).date()
#         elif 'завтра' in text:
#             result_date = (now + timedelta(days=1)).date()

#         for day_name, day_num in self.DAYS_OF_WEEK.items():
#             if day_name in text:
#                 days_ahead = (day_num - now.weekday()) % 7
#                 if days_ahead == 0:
#                     days_ahead = 7
#                 result_date = (now + timedelta(days=days_ahead)).date()
#                 break

#         m = re.search(r'\b(\d{1,2})[:\s\.](\d{2})\b', text)
#         if m:
#             result_hour = int(m.group(1))
#             result_minute = int(m.group(2))

#         if result_hour is None:
#             m = re.search(r'\bв\s+(\d{1,2})\b', text)
#             if m:
#                 result_hour = int(m.group(1))

#         if result_hour is None:
#             for word, num in self.WORD_TO_NUM.items():
#                 pattern = r'\b' + word + r'\b'
#                 if re.search(pattern, text):
#                     result_hour = num
#                     break

#         if result_hour is not None:
#             if result_hour < 12:
#                 if any(w in text for w in ['вечер', 'ночи', 'ночь']):
#                     if result_hour < 8:
#                         result_hour += 12
#                 elif any(w in text for w in ['дня', 'после обеда', 'полудня']):
#                     if result_hour < 12:
#                         result_hour += 12

#         if result_hour is None:
#             return None

#         try:
#             result_dt = datetime(
#                 result_date.year, result_date.month, result_date.day,
#                 result_hour, result_minute, 0,
#                 tzinfo=TIMEZONE
#             )
#             if result_dt <= now and result_date == now.date():
#                 result_dt += timedelta(days=1)
#             return result_dt
#         except ValueError:
#             return None


# natural_time_parser = NaturalTimeParser()


# # --- АНАЛИЗ ЦВЕТОВ ---
# class ColorAnalyzer:
#     def __init__(self):
#         # HSV диапазоны: [H_min, S_min, V_min], [H_max, S_max, V_max]
#         # H: 0-179 (OpenCV), S: 0-255, V: 0-255
#         # Цветные имеют ПРИОРИТЕТ — проверяются с S>=50
#         self.color_ranges_hsv = {
#             'красный_1':  ([0,   60, 50], [10,  255, 255]),
#             'красный_2':  ([170, 60, 50], [179, 255, 255]),
#             'оранжевый':  ([10,  60, 80], [22,  255, 255]),
#             'желтый':     ([22,  60, 80], [35,  255, 255]),
#             'зеленый':    ([35,  40, 30], [85,  255, 255]),
#             'голубой':    ([85,  40, 80], [100, 255, 255]),
#             'синий':      ([100, 50, 30], [130, 255, 255]),
#             'фиолетовый': ([130, 40, 30], [160, 255, 255]),
#             'розовый':    ([160, 50, 100],[175, 200, 255]),
#         }
#         # Ахроматические (только если нет цветных)
#         self.achromatic_ranges = {
#             'белый':  ([0, 0, 200], [179, 40, 255]),
#             'серый':  ([0, 0, 70],  [179, 30, 200]),
#             'черный': ([0, 0, 0],   [179, 255, 60]),
#         }
#         # Объединение красного_1 и красного_2 при выводе
#         self.merge_red = True

#     def analyze_colors(self, frame):
#         try:
#             hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
#             total_px = hsv.shape[0] * hsv.shape[1]

#             color_percents = {}

#             # Сначала проверяем хроматические (цветные)
#             for color_name, (lower, upper) in self.color_ranges_hsv.items():
#                 mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
#                 percentage = (np.sum(mask > 0) / total_px) * 100
#                 color_percents[color_name] = percentage

#             # Объединяем два диапазона красного
#             if self.merge_red:
#                 color_percents['красный'] = (
#                     color_percents.pop('красный_1', 0) +
#                     color_percents.pop('красный_2', 0)
#                 )

#             # Теперь ахроматические
#             for color_name, (lower, upper) in self.achromatic_ranges.items():
#                 mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
#                 percentage = (np.sum(mask > 0) / total_px) * 100
#                 color_percents[color_name] = percentage

#             # Берём только те цвета, где >= 8%
#             chromatic_names = ['красный', 'оранжевый', 'желтый', 'зеленый',
#                                'голубой', 'синий', 'фиолетовый', 'розовый']
#             achromatic_names = ['белый', 'серый', 'черный']

#             chromatic = [(n, color_percents[n]) for n in chromatic_names
#                          if color_percents.get(n, 0) >= 8]
#             achromatic = [(n, color_percents[n]) for n in achromatic_names
#                           if color_percents.get(n, 0) >= 15]  # для серых выше порог

#             chromatic.sort(key=lambda x: x[1], reverse=True)
#             achromatic.sort(key=lambda x: x[1], reverse=True)

#             # ВАЖНО: цветные имеют приоритет над серыми
#             # Если есть хоть один цветной >= 12% — он главный
#             result = []
#             top_chromatic = chromatic[0] if chromatic else None
#             top_achromatic = achromatic[0] if achromatic else None

#             if top_chromatic and top_chromatic[1] >= 12:
#                 # Доминирует цвет
#                 result = chromatic[:2] + achromatic[:1]
#             elif top_chromatic and top_chromatic[1] >= 8:
#                 # Цвет есть, но слабый — комбо с серым
#                 if top_achromatic and top_achromatic[1] > top_chromatic[1] * 2:
#                     result = achromatic[:1] + chromatic[:2]
#                 else:
#                     result = chromatic[:2] + achromatic[:1]
#             else:
#                 # Цветных почти нет — выводим ахроматические
#                 result = achromatic[:2]

#             detected_colors = [
#                 {'color': name, 'percentage': round(pct, 1)}
#                 for name, pct in result if pct > 0
#             ]

#             print(f"🎨 Распределение цветов:")
#             for name in chromatic_names + achromatic_names:
#                 v = color_percents.get(name, 0)
#                 if v > 3:
#                     print(f"     {name}: {v:.1f}%")
#             print(f"   Выбрано: {[c['color'] for c in detected_colors[:3]]}")

#             return detected_colors[:3]
#         except Exception as e:
#             print(f"❌ Ошибка анализа цвета: {e}")
#             return []

#     def get_brightness_level(self, frame):
#         try:
#             gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
#             avg_brightness = np.mean(gray)
#             if avg_brightness < 50:
#                 return "очень темно"
#             elif avg_brightness < 100:
#                 return "темно"
#             elif avg_brightness < 150:
#                 return "нормальное освещение"
#             elif avg_brightness < 200:
#                 return "светло"
#             else:
#                 return "очень светло"
#         except:
#             return "не определено"


# color_analyzer = ColorAnalyzer()


# class ObjectVisualizer:
#     def __init__(self):
#         self.font = cv2.FONT_HERSHEY_SIMPLEX

#     def draw_detections(self, frame, detections):
#         try:
#             annotated_frame = frame.copy()
#             for det in detections:
#                 bbox = det['bbox']
#                 label_en = det['label']
# label_ru = translate_label(label_en)
#                 distance = det.get('distance_m')
#                 priority = det.get('priority', False)
#                 color = (0, 255, 0)
#                 thickness = 3 if priority else 2
#                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
#                 text = f"{label_ru} - {distance:.1f}м" if distance else f"{label_ru}"
#                 (text_width, text_height), _ = cv2.getTextSize(text, self.font, 0.7, 2)
#                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - text_height - 10),
#                               (bbox[0] + text_width + 10, bbox[1]), color, -1)
#                 cv2.putText(annotated_frame, text, (bbox[0] + 5, bbox[1] - 5),
#                             self.font, 0.7, (0, 0, 0), 2)
#             return annotated_frame
#         except:
#             return frame


# object_visualizer = ObjectVisualizer()


# class MultilingualTTS:
#     def __init__(self):
#         self.cache_dir = "audio_cache"
#         if not os.path.exists(self.cache_dir):
#             os.makedirs(self.cache_dir)

#     def detect_language(self, text):
#         try:
#             text_clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
#             if len(text_clean) < 3:
#                 return 'ru'
#             cyrillic_count = len(re.findall(r'[а-яА-ЯЁё]', text_clean))
#             latin_count = len(re.findall(r'[a-zA-Z]', text_clean))
#             if cyrillic_count > latin_count:
#                 return 'ru'
#             elif latin_count > cyrillic_count:
#                 return 'en'
#             lang = detect(text_clean)
#             return 'en' if lang == 'en' else 'ru'
#         except:
#             return 'ru'

#     def text_to_speech(self, text, lang=None):
#         try:
#             if lang is None:
#                 lang = self.detect_language(text)
#             text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
#             audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
#             if os.path.exists(audio_path):
#                 return audio_path
#             tts = gTTS(text=text, lang=lang, slow=False)
#             tts.save(audio_path)
#             return audio_path
#         except Exception as e:
#             print(f"Ошибка озвучки: {e}")
#             return None


# tts_engine = MultilingualTTS()


# class SimpleVoiceBiometrics:
#     def extract_mfcc_features(self, audio_path):
#         try:
#             with wave.open(audio_path, 'rb') as wav_file:
#                 sample_width = wav_file.getsampwidth()
#                 frame_rate = wav_file.getframerate()
#                 n_frames = wav_file.getnframes()
#                 frames = wav_file.readframes(n_frames)
#                 if sample_width == 2:
#                     audio_data = np.frombuffer(frames, dtype=np.int16)
#                 else:
#                     audio_data = np.frombuffer(frames, dtype=np.uint8)
#                     audio_data = audio_data.astype(np.float32) - 128
#                 audio_data = audio_data.astype(np.float32) / 32768.0
#                 features = self._simple_audio_features(audio_data, frame_rate)
#                 features_bytes = features.astype(np.float32).tobytes()
#                 features_b64 = base64.b64encode(features_bytes).decode('utf-8')
#                 return features_b64
#         except Exception as e:
#             print(f"Ошибка извлечения характеристик: {e}")
#             return None

#     def _simple_audio_features(self, audio_data, sample_rate):
#         features = []
#         features.append(np.mean(audio_data ** 2))
#         features.append(np.std(audio_data))
#         features.append(np.max(np.abs(audio_data)))
#         fft = np.fft.fft(audio_data)
#         fft_magnitude = np.abs(fft[:len(fft) // 2])
#         bands = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]
#         freqs = np.fft.fftfreq(len(audio_data), 1 / sample_rate)[:len(audio_data) // 2]
#         for low, high in bands:
#             mask = (freqs >= low) & (freqs < high)
#             if np.any(mask):
#                 features.append(np.mean(fft_magnitude[mask]))
#             else:
#                 features.append(0.0)
#         return np.array(features)

#     def compare_voice_features(self, features1_b64, features2_b64):
#         try:
#             features1_bytes = base64.b64decode(features1_b64)
#             features2_bytes = base64.b64decode(features2_b64)
#             features1 = np.frombuffer(features1_bytes, dtype=np.float32)
#             features2 = np.frombuffer(features2_bytes, dtype=np.float32)
#             min_len = min(len(features1), len(features2))
#             features1 = features1[:min_len]
#             features2 = features2[:min_len]
#             distance = np.linalg.norm(features1 - features2)
#             max_distance = np.linalg.norm(features1) + np.linalg.norm(features2)
#             similarity = 1.0 - (distance / (max_distance + 1e-8))
#             return float(max(0.0, min(1.0, similarity)))
#         except:
#             return 0.0


# voice_biometrics = SimpleVoiceBiometrics()


# class VoiceCommandRecognizer:
#     def __init__(self):
#         self.commands = {
#             'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
#             'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу', 'что впереди', 'анализ', 'scan',
#                             'посмотри', 'смотри', 'камера'],
#             'время': ['время', 'который час', 'сколько времени', 'time', 'скажи время', 'какое время'],
#             'заметка': ['заметка', 'заметки', 'записать', 'запись', 'напоминание', 'note',
#                         'напомни', 'записки', 'мои записи'],
#             'субтитры': ['субтитры', 'включи субтитры', 'subtitles', 'caption'],
#             'лица': ['лица', 'распознай', 'кто это', 'кто передо мной', 'face'],
#             'навигация': ['навигация', 'куда идти', 'направление', 'путь'],
#             'цвет': ['цвет', 'цвет одежды', 'какого цвета'],
#             'sos': ['помощь', 'sos', 'тревога', 'спасите', 'экстренно'],
#         }

#     def recognize_command(self, text):
#         if not text:
#             return None
#         text = text.lower().strip()
#         noise = ['слушаю', 'команду', 'команда', 'пожалуйста', 'привет', 'ассистент']
#         for n in noise:
#             text = text.replace(n, '')
#         text = ' '.join(text.split())
#         print(f"🎤 Анализ: '{text}'")
#         for cmd_type, keywords in self.commands.items():
#             for keyword in keywords:
#                 if keyword in text or text in keyword:
#                     print(f"✅ Команда: {cmd_type}")
#                     return cmd_type
#         print(f"❌ Не распознано: '{text}'")
#         return None

#     def extract_note_time(self, text):
#         parsed_dt = natural_time_parser.parse(text)

#         time_patterns = [
#             r'\bзавтра\b', r'\bпослезавтра\b',
#             r'\bчерез\s+\d+\s*(минут|час\w*)\b',
#             r'\bчерез\s+(час|полчаса|минуту)\b',
#             r'\bв\s+\d{1,2}[:\s\.]\d{2}\b',
#             r'\bв\s+\d{1,2}\s*(утра|дня|вечера|ночи)?\b',
#             r'\b(понедельник|вторник|среду?|четверг|пятницу?|субботу?|воскресенье)\b',
#             r'\b(утра|утром|вечера|вечером|дня|ночью|ночи)\b',
#             r'\bнапомни\b', r'\bнапоминание\b',
#         ]
#         clean_text = text
#         for pattern in time_patterns:
#             clean_text = re.sub(pattern, '', clean_text, flags=re.IGNORECASE)
#         clean_text = ' '.join(clean_text.split()).strip()
#         if not clean_text:
#             clean_text = text

#         return clean_text, parsed_dt


# voice_command_recognizer = VoiceCommandRecognizer()


# class AudioConverter:
#     def convert_aac_to_wav(self, aac_path):
#         try:
#             audio = AudioSegment.from_file(aac_path, format="aac")
#             wav_path = aac_path.replace('.aac', '.wav')
#             audio.export(wav_path, format="wav")
#             return wav_path
#         except Exception as e:
#             print(f"Ошибка конвертации: {e}")
#             return None


# audio_converter = AudioConverter()


# # --- YOLO ---
# # Реальная высота объектов в МЕТРАХ.
# # Берётся именно ВЫСОТА в типичной ориентации (как мы её видим на фото).
# OBJECT_HEIGHTS = {
#     # Люди и животные
#     'person': 1.70, 'man': 1.75, 'woman': 1.65, 'boy': 1.40, 'girl': 1.40,
#     'human face': 0.22, 'human head': 0.22, 'human hand': 0.18,
#     'human foot': 0.25, 'human ear': 0.06, 'human nose': 0.05,
#     'human mouth': 0.05, 'human eye': 0.03,
#     'dog': 0.50, 'cat': 0.30, 'horse': 1.60, 'cow': 1.50, 'sheep': 0.90,
#     'bird': 0.20, 'rabbit': 0.25, 'mouse': 0.05, 'fish': 0.30,
#     'butterfly': 0.05, 'bee': 0.02, 'spider': 0.03, 'chicken': 0.40,

#     # Транспорт
#     'car': 1.50, 'bicycle': 1.05, 'motorcycle': 1.20, 'bus': 3.20,
#     'truck': 3.00, 'van': 2.20, 'taxi': 1.50, 'ambulance': 2.30,
#     'fire truck': 3.20, 'police car': 1.50, 'airplane': 4.00,
#     'helicopter': 3.50, 'boat': 1.50, 'ship': 10.0, 'train': 4.0,

#     # Дорожные объекты
#     'traffic light': 3.50, 'stop sign': 1.90, 'parking meter': 1.20,
#     'street light': 4.50, 'traffic sign': 2.00, 'fire hydrant': 0.75,
#     'wheel': 0.65, 'tire': 0.65,

#     # Мебель (это про КОТОРЫЕ ЧАЩЕ ВСЕГО ОШИБКА)
#     'chair': 0.90, 'table': 0.75, 'dining table': 0.75,
#     'kitchen & dining room table': 0.75, 'coffee table': 0.45,
#     'desk': 0.75, 'couch': 0.85, 'sofa': 0.85, 'sofa bed': 0.85,
#     'bed': 0.55, 'infant bed': 0.90, 'bench': 0.85,
#     'cabinet': 1.80, 'cabinetry': 1.80, 'shelf': 1.80,
#     'bookcase': 1.80, 'closet': 2.00, 'cupboard': 1.80,
#     'wardrobe': 2.00, 'chest of drawers': 1.10, 'drawer': 0.20,
#     'nightstand': 0.55, 'stool': 0.70, 'pillow': 0.30,
#     'door': 2.05, 'window': 1.20, 'stairs': 1.50, 'ladder': 1.80,

#     # Кухня и посуда (НЕБОЛЬШИЕ предметы — без них ошибки в 5 раз)
#     'bottle': 0.25, 'cup': 0.10, 'coffee cup': 0.10,
#     'mug': 0.11, 'wine glass': 0.20, 'glass': 0.12,
#     'bowl': 0.07, 'plate': 0.025, 'fork': 0.20, 'knife': 0.22,
#     'spoon': 0.18, 'pitcher': 0.25, 'jug': 0.25,
#     'teapot': 0.18, 'kettle': 0.25, 'frying pan': 0.05,
#     'wok': 0.10, 'saucer': 0.02, 'serving tray': 0.03,
#     'microwave': 0.30, 'microwave oven': 0.30,
#     'oven': 0.85, 'gas stove': 0.20, 'toaster': 0.20,
#     'sink': 0.25, 'refrigerator': 1.80, 'dishwasher': 0.85,
#     'blender': 0.40, 'coffeemaker': 0.40, 'mixer': 0.40,
#     'food processor': 0.40, 'slow cooker': 0.30,

#     # Еда (маленькие — высота в нормальном положении)
#     'apple': 0.08, 'banana': 0.18, 'orange': 0.08, 'lemon': 0.07,
#     'strawberry': 0.04, 'grape': 0.02, 'watermelon': 0.25, 'pear': 0.10,
#     'pineapple': 0.30, 'carrot': 0.20, 'tomato': 0.08, 'potato': 0.08,
#     'bread': 0.10, 'sandwich': 0.06, 'pizza': 0.04, 'hot dog': 0.05,
#     'hamburger': 0.08, 'cake': 0.10, 'cookie': 0.02, 'donut': 0.04,
#     'ice cream': 0.10, 'pasta': 0.05, 'rice': 0.05,
#     'pretzel': 0.10, 'pancake': 0.02, 'waffle': 0.02,
#     'candy': 0.02, 'salad': 0.07,

#     # Электроника
#     'tv': 0.50, 'television': 0.50, 'laptop': 0.25, 'computer monitor': 0.40,
#     'computer keyboard': 0.03, 'computer mouse': 0.04, 'keyboard': 0.03,
#     'mouse': 0.04, 'remote control': 0.18, 'remote': 0.18,
#     'cell phone': 0.15, 'telephone': 0.20, 'mobile phone': 0.15,
#     'clock': 0.25, 'alarm clock': 0.10, 'wall clock': 0.30,
#     'camera': 0.12, 'video camera': 0.12,
#     'microphone': 0.15, 'headphones': 0.18,
#     'printer': 0.30, 'scanner': 0.08, 'tablet computer': 0.25,
#     'speaker': 0.25, 'loudspeaker': 0.35,

#     # Сумки и одежда
#     'backpack': 0.45, 'handbag': 0.30, 'briefcase': 0.30,
#     'suitcase': 0.55, 'luggage and bags': 0.55,
#     'umbrella': 0.90, 'tie': 0.50, 'necktie': 0.50,
#     'hat': 0.18, 'cap': 0.15, 'cowboy hat': 0.20, 'fedora': 0.20,
#     'sun hat': 0.18, 'glasses': 0.05, 'sunglasses': 0.05,
#     'shoe': 0.12, 'high heels': 0.12, 'boot': 0.30, 'sandal': 0.10,
#     'belt': 0.04, 'jacket': 0.70, 'coat': 0.90, 'shirt': 0.70,
#     'jeans': 1.00, 'dress': 1.00, 'skirt': 0.55, 'shorts': 0.40,
#     'glove': 0.25, 'mitten': 0.25, 'sock': 0.20, 'scarf': 0.30,
#     'sports uniform': 0.70, 'swimwear': 0.35,

#     # Спорт
#     'ball': 0.20, 'football': 0.22, 'basketball': 0.24, 'volleyball': 0.21,
#     'tennis ball': 0.07, 'cricket ball': 0.07, 'rugby ball': 0.28,
#     'tennis racket': 0.68, 'baseball bat': 0.85,
#     'baseball glove': 0.30, 'skateboard': 0.20, 'surfboard': 1.80,
#     'ski': 1.70, 'snowboard': 1.50,
#     'racket': 0.68, 'golf ball': 0.04, 'golf cart': 1.20,

#     # Растения и природа
#     'tree': 5.0, 'palm tree': 8.0, 'christmas tree': 2.0, 'maple': 5.0,
#     'flower': 0.30, 'plant': 0.40, 'houseplant': 0.50, 'grass': 0.20,
#     'rose': 0.30, 'mushroom': 0.10, 'fountain': 1.20,
#     'flowerpot': 0.25,

#     # Здания
#     'building': 10.0, 'house': 7.0, 'skyscraper': 50.0,
#     'tower': 20.0, 'bridge': 8.0, 'castle': 15.0,
#     'lighthouse': 20.0,

#     # Канцелярия и мелочи
#     'book': 0.22, 'pen': 0.14, 'pencil': 0.16, 'pencil case': 0.20,
#     'pencil sharpener': 0.04, 'eraser': 0.02, 'ruler': 0.30,
#     'scissors': 0.18, 'stapler': 0.06, 'paper towel': 0.25,
#     'envelope': 0.16, 'calculator': 0.15,

#     # Инструменты
#     'key': 0.05, 'lock': 0.07, 'hammer': 0.30, 'screwdriver': 0.20,
#     'wrench': 0.20, 'toolbox': 0.30, 'tool': 0.20, 'axe': 0.70,
#     'chainsaw': 0.40, 'drill': 0.25,

#     # Контейнеры
#     'trash can': 0.55, 'waste container': 0.55, 'bin': 0.55,
#     'box': 0.30, 'bag': 0.40, 'basket': 0.30, 'picnic basket': 0.25,
#     'storage box': 0.30, 'tin can': 0.12, 'food storage container': 0.15,

#     # Декор интерьера
#     'blanket': 0.05, 'towel': 0.60, 'candle': 0.20, 'lamp': 0.45,
#     'lantern': 0.30, 'lighting': 0.40, 'chandelier': 0.50,
#     'light bulb': 0.10, 'mirror': 0.80, 'picture frame': 0.30,
#     'poster': 0.60, 'vase': 0.30, 'curtain': 1.80, 'rug': 0.02,
#     'carpet': 0.02, 'ceiling fan': 0.30, 'fireplace': 1.20,

#     # Игрушки и развлечения
#     'toy': 0.20, 'kite': 0.50, 'fireworks': 0.30, 'balloon': 0.30,
#     'doll': 0.30, 'teddy bear': 0.25, 'flying disc': 0.03,

#     # Прочее
#     'fan': 0.35, 'heater': 0.50, 'piano': 1.00, 'guitar': 1.00,
#     'violin': 0.60, 'drum': 0.50, 'saxophone': 0.70,
#     'syringe': 0.10, 'first aid': 0.20, 'bandage': 0.05,
#     'plumbing fixture': 0.50, 'tap': 0.20, 'toilet': 0.40,
#     'bathtub': 0.55, 'shower': 1.90, 'jacuzzi': 0.60,
# }

# OBJECT_TRANSLATIONS = {
#     'person': 'человек', 'man': 'мужчина', 'woman': 'женщина', 'boy': 'мальчик', 'girl': 'девочка',
#     'human face': 'лицо человека', 'human hand': 'рука', 'human foot': 'нога', 'human ear': 'ухо',
#     'human nose': 'нос', 'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
#     'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл', 'bus': 'автобус',
#     'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси', 'ambulance': 'скорая помощь',
#     'fire truck': 'пожарная машина', 'police car': 'полицейская машина',
#     'airplane': 'самолет', 'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
#     'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина', 'vehicle registration plate': 'номерной знак',
#     'traffic light': 'светофор', 'stop sign': 'знак стоп', 'parking meter': 'парковочный счетчик',
#     'street light': 'уличный фонарь', 'traffic sign': 'дорожный знак',
#     'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь', 'cow': 'корова',
#     'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь', 'zebra': 'зебра', 'giraffe': 'жираф',
#     'rabbit': 'кролик', 'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
#     'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук', 'fish': 'рыба', 'chicken': 'курица',
#     'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин', 'lemon': 'лимон',
#     'strawberry': 'клубника', 'grape': 'виноград', 'watermelon': 'арбуз', 'pear': 'груша',
#     'pineapple': 'ананас', 'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
#     'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца', 'hot dog': 'хот-дог',
#     'hamburger': 'гамбургер', 'cake': 'торт', 'cookie': 'печенье', 'donut': 'пончик',
#     'ice cream': 'мороженое', 'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино',
#     'beer': 'пиво', 'juice': 'сок', 'milk': 'молоко', 'bottle': 'бутылка',
#     'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка', 'fork': 'вилка',
#     'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан', 'wine glass': 'бокал',
#     'mug': 'кружка', 'pitcher': 'кувшин', 'microwave': 'микроволновка',
#     'oven': 'духовка', 'toaster': 'тостер', 'sink': 'раковина', 'refrigerator': 'холодильник',
#     'blender': 'блендер', 'kettle': 'чайник',
#     'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
#     'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
#     'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
#     'tv': 'телевизор', 'laptop': 'ноутбук', 'computer': 'компьютер',
#     'keyboard': 'клавиатура', 'remote': 'пульт',
#     'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
#     'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
#     'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
#     'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
#     'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
#     'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
#     'ball': 'мяч', 'football': 'футбольный мяч', 'basketball': 'баскетбольный мяч',
#     'tennis racket': 'теннисная ракетка', 'baseball bat': 'бейсбольная бита',
#     'baseball glove': 'бейсбольная перчатка', 'skateboard': 'скейтборд',
#     'surfboard': 'доска для серфинга', 'ski': 'лыжи', 'snowboard': 'сноуборд',
#     'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение', 'grass': 'трава',
#     'rose': 'роза', 'mushroom': 'гриб', 'fountain': 'фонтан',
#     'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
#     'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',
#     'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
#     'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток', 'screwdriver': 'отвертка',
#     'wrench': 'гаечный ключ', 'toolbox': 'ящик для инструментов',
#     'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
#     'basket': 'корзина', 'pillow': 'подушка', 'blanket': 'одеяло',
#     'towel': 'полотенце', 'candle': 'свеча', 'lamp': 'лампа',
#     'light': 'свет', 'mirror': 'зеркало', 'picture frame': 'рамка для фото',
#     'vase': 'ваза', 'curtain': 'штора', 'rug': 'ковер', 'carpet': 'ковер',
#     'ceiling': 'потолок', 'floor': 'пол', 'wall': 'стена',
#     'flag': 'флаг', 'balloon': 'воздушный шар', 'toy': 'игрушка',
#     'kite': 'воздушный змей', 'fireworks': 'фейерверк'
# }
# # Дополнения для YOLO Open Images v7 — без них объекты «выпадают» на английском
# _EXTRA_TRANSLATIONS = {
#     # Самые «выпадавшие»
#     'dining table': 'обеденный стол',
#     'kitchen & dining room table': 'обеденный стол',
#     'coffee table': 'журнальный стол',
#     'infant bed': 'детская кроватка',
#     'sofa bed': 'диван-кровать',
#     'cabinetry': 'шкафы',
#     'closet': 'шкаф',
#     'cupboard': 'буфет',
#     'wardrobe': 'гардероб',
#     'chest of drawers': 'комод',
#     'drawer': 'ящик',
#     'nightstand': 'тумбочка',
#     'stool': 'табурет',
#     'bookcase': 'книжный шкаф',
#     'fire hydrant': 'пожарный гидрант',

#     # Электроника
#     'television': 'телевизор',
#     'computer monitor': 'монитор',
#     'computer keyboard': 'клавиатура',
#     'computer mouse': 'мышь',
#     'remote control': 'пульт',
#     'mobile phone': 'мобильный телефон',
#     'wall clock': 'настенные часы',
#     'video camera': 'видеокамера',
#     'tablet computer': 'планшет',
#     'loudspeaker': 'громкоговоритель',
#     'printer': 'принтер',
#     'scanner': 'сканер',

#     # Кухня
#     'coffee cup': 'кофейная чашка',
#     'jug': 'кувшин',
#     'teapot': 'чайник для заварки',
#     'frying pan': 'сковорода',
#     'wok': 'вок',
#     'saucer': 'блюдце',
#     'serving tray': 'поднос',
#     'microwave oven': 'микроволновка',
#     'gas stove': 'газовая плита',
#     'dishwasher': 'посудомойка',
#     'coffeemaker': 'кофеварка',
#     'mixer': 'миксер',
#     'food processor': 'кухонный комбайн',
#     'slow cooker': 'мультиварка',
#     'tin can': 'банка',
#     'food storage container': 'контейнер для еды',

#     # Транспорт и улица
#     'land vehicle': 'транспорт',
#     'auto part': 'деталь авто',
#     'vehicle': 'транспорт',
#     'wheel': 'колесо',
#     'tire': 'шина',
#     'segway': 'сегвей',

#     # Растения
#     'palm tree': 'пальма',
#     'christmas tree': 'ёлка',
#     'houseplant': 'комнатное растение',
#     'maple': 'клён',
#     'flowerpot': 'цветочный горшок',

#     # Еда
#     'pasta': 'паста',
#     'rice': 'рис',
#     'pretzel': 'крендель',
#     'pancake': 'блин',
#     'waffle': 'вафля',
#     'candy': 'конфета',
#     'salad': 'салат',
#     'guacamole': 'гуакамоле',
#     'taco': 'тако',
#     'burrito': 'буррито',
#     'french fries': 'картофель фри',
#     'baked goods': 'выпечка',
#     'dessert': 'десерт',
#     'fast food': 'фастфуд',

#     # Одежда
#     'high heels': 'туфли на каблуке',
#     'cowboy hat': 'ковбойская шляпа',
#     'fedora': 'фетровая шляпа',
#     'sun hat': 'летняя шляпа',
#     'sandal': 'сандалия',
#     'shirt': 'рубашка',
#     'jeans': 'джинсы',
#     'dress': 'платье',
#     'skirt': 'юбка',
#     'shorts': 'шорты',
#     'glove': 'перчатка',
#     'mitten': 'варежка',
#     'sock': 'носок',
#     'scarf': 'шарф',
#     'necktie': 'галстук',
#     'swimwear': 'купальник',
#     'sports uniform': 'спортивная форма',
#     'sports equipment': 'спортивный инвентарь',

#     # Спорт
#     'volleyball': 'волейбольный мяч',
#     'tennis ball': 'теннисный мяч',
#     'cricket ball': 'мяч для крикета',
#     'rugby ball': 'мяч для регби',
#     'golf ball': 'мяч для гольфа',
#     'racket': 'ракетка',
#     'golf cart': 'гольф-кар',

#     # Контейнеры и мелочи
#     'luggage and bags': 'багаж',
#     'briefcase': 'портфель',
#     'waste container': 'мусорный контейнер',
#     'bin': 'бак',
#     'picnic basket': 'корзина для пикника',
#     'storage box': 'коробка',

#     # Декор и быт
#     'lantern': 'фонарь',
#     'lighting': 'освещение',
#     'chandelier': 'люстра',
#     'light bulb': 'лампочка',
#     'ceiling fan': 'потолочный вентилятор',
#     'fireplace': 'камин',
#     'poster': 'плакат',

#     # Игрушки
#     'doll': 'кукла',
#     'teddy bear': 'плюшевый мишка',
#     'flying disc': 'летающий диск',

#     # Канцелярия
#     'pencil case': 'пенал',
#     'pencil sharpener': 'точилка',
#     'eraser': 'ластик',
#     'ruler': 'линейка',
#     'stapler': 'степлер',
#     'paper towel': 'бумажное полотенце',
#     'envelope': 'конверт',
#     'calculator': 'калькулятор',

#     # Инструменты
#     'tool': 'инструмент',
#     'axe': 'топор',
#     'chainsaw': 'бензопила',
#     'drill': 'дрель',

#     # Музыкальные инструменты
#     'piano': 'пианино',
#     'guitar': 'гитара',
#     'violin': 'скрипка',
#     'drum': 'барабан',
#     'saxophone': 'саксофон',
#     'musical instrument': 'музыкальный инструмент',
#     'organ': 'орган',
#     'trumpet': 'труба',
#     'flute': 'флейта',
#     'cello': 'виолончель',
#     'harp': 'арфа',

#     # Сантехника
#     'plumbing fixture': 'сантехника',
#     'tap': 'кран',
#     'toilet': 'унитаз',
#     'bathtub': 'ванна',
#     'shower': 'душ',
#     'jacuzzi': 'джакузи',
#     'sink': 'раковина',
#     'soap': 'мыло',
#     'toothbrush': 'зубная щётка',
#     'hair dryer': 'фен',

#     # Медицина
#     'syringe': 'шприц',
#     'first aid': 'аптечка',
#     'bandage': 'бинт',
#     'stethoscope': 'стетоскоп',

#     # Прочее — обобщённые категории Open Images
#     'animal': 'животное',
#     'mammal': 'животное',
#     'invertebrate': 'насекомое',
#     'tree': 'дерево',
#     'food': 'еда',
#     'drink': 'напиток',
#     'fruit': 'фрукт',
#     'vegetable': 'овощ',
#     'clothing': 'одежда',
#     'footwear': 'обувь',
#     'home appliance': 'бытовая техника',
#     'kitchen appliance': 'кухонная техника',
#     'kitchenware': 'кухонная утварь',
#     'furniture': 'мебель',
#     'toy': 'игрушка',
#     'weapon': 'оружие',
#     'tableware': 'посуда',
#     'office supplies': 'канцелярия',
#     'personal care': 'личная гигиена',
# }
# OBJECT_TRANSLATIONS.update(_EXTRA_TRANSLATIONS)

# # Универсальная функция перевода — пробует в разных регистрах
# def translate_label(label):
#     if not label:
#         return label
#     label_lower = label.lower().strip()
#     if label_lower in OBJECT_TRANSLATIONS:
#         return OBJECT_TRANSLATIONS[label_lower]
#     if label in OBJECT_TRANSLATIONS:
#         return OBJECT_TRANSLATIONS[label]
#     # Попробовать единственное число
#     if label_lower.endswith('s') and label_lower[:-1] in OBJECT_TRANSLATIONS:
#         return OBJECT_TRANSLATIONS[label_lower[:-1]]
#     return label
# PRIORITY_OBJECTS = {
#     'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck',
#     'traffic light', 'stop sign', 'dog', 'cat'
# }


# # Калиброванное фокусное расстояние камеры в пикселях.
# # Для большинства Android-смартфонов с разрешением кадра ~720-1080p
# # и стандартным углом обзора ~70° это значение около 1200-1500.
# # Если ваш телефон даёт другой угол — подстройте: больше число = ближе расстояния.
# FOCAL_LENGTH_PIXELS = 1300

# def estimate_distance(bbox, frame_height, frame_width, object_label):
#     """
#     Оценивает расстояние до объекта в метрах.
#     Формула pinhole: distance = (real_height * focal) / pixel_height
#     Корректируется по высоте кадра — модель приводит bbox к координатам исходного кадра.
#     """
#     bbox_height_pixels = bbox[3] - bbox[1]
#     bbox_width_pixels = bbox[2] - bbox[0]
#     if bbox_height_pixels <= 0 or bbox_width_pixels <= 0:
#         return None

#     label_lower = object_label.lower()
#     real_height = OBJECT_HEIGHTS.get(label_lower)

#     # Если объекта нет в словаре — оцениваем по доле кадра
#     if real_height is None:
#         # Чем больше объект занимает кадра, тем ближе
#         area_ratio = (bbox_height_pixels * bbox_width_pixels) / (frame_height * frame_width)
#         if area_ratio > 0.40:
#             return 0.3   # очень близко
#         elif area_ratio > 0.20:
#             return 0.6
#         elif area_ratio > 0.08:
#             return 1.2
#         elif area_ratio > 0.03:
#             return 2.5
#         else:
#             return 4.0

#     # Корректировка под реальное разрешение кадра.
#     # FOCAL_LENGTH_PIXELS откалибровано для кадра высотой 1080.
#     # Если кадр другой — масштабируем.
#     focal_corrected = FOCAL_LENGTH_PIXELS * (frame_height / 1080.0)

#     distance = (real_height * focal_corrected) / bbox_height_pixels

#     # Защитные ограничения
#     if distance < 0.1:
#         distance = 0.1
#     elif distance > 50.0:
#         distance = 50.0

#     return round(distance, 2)


# print("🔄 Загрузка YOLO...")
# model = YOLO('yolov5x-oiv7-fixed.pt')
# print("✅ YOLO готов")


# def detect_objects(frame):
#     try:
#         img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#         results = model.predict(img_rgb, conf=0.25, iou=0.45, verbose=False, imgsz=640, max_det=100)[0]
#         detections = []
#         frame_height, frame_width = frame.shape[:2]
#         for r in results.boxes:
#             bbox = r.xyxy[0].cpu().numpy()
#             conf = float(r.conf[0])
#             cls_id = int(r.cls[0])
#             label = model.names[cls_id]
# distance = estimate_distance(bbox, frame_height, frame_width, label)
#             x_center = (bbox[0] + bbox[2]) / 2
#             y_center = (bbox[1] + bbox[3]) / 2
#             detections.append({
#                 "label": label,
#                 "confidence": conf,
#                 "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
#                 "distance_m": float(distance) if distance else None,
#                 "priority": label in PRIORITY_OBJECTS,
#                 "x_center": float(x_center),
#                 "y_center": float(y_center)
#             })
#         detections.sort(key=lambda x: (not x['priority'], x['distance_m'] if x['distance_m'] else 999))
#         print(f"🔍 Обнаружено: {len(detections)} объектов")
#         save_obstacles_to_db(detections)
#         return detections
#     except Exception as e:
#         print(f"❌ Ошибка YOLO: {e}")
#         return []


# def generate_obstacle_description(obstacles, colors=None, brightness=None):
#     descriptions = []
#     if brightness:
#         descriptions.append(f"{brightness}")
#     if colors and len(colors) > 0:
#         color_desc = " и ".join([c['color'] for c in colors[:2]])
#         descriptions.append(f"Основные цвета: {color_desc}")
#     if obstacles:
#         descriptions.append(f"Объектов: {len(obstacles)}")
#         for obs in obstacles[:10]:
#             label_en = obs['label']
# label_ru = translate_label(label_en)
#             distance = obs.get('distance_m')
#            if distance:
#     if distance < 0.3:
#         dist_text = "вплотную, в нескольких сантиметрах"
#     elif distance < 0.6:
#         dist_text = f"очень близко, около {int(distance * 100)} сантиметров"
#     elif distance < 1.0:
#         dist_text = f"близко, около {int(distance * 100)} сантиметров"
#     elif distance < 1.5:
#         dist_text = "в полуметре"
#     elif distance < 2.5:
#         dist_text = f"около {distance:.1f} метра".replace('.', ',')
#     elif distance < 10:
#         # Правильные склонения метров
#         meters = int(distance)
#         if meters == 1:
#             metr_word = "метр"
#         elif 2 <= meters <= 4:
#             metr_word = "метра"
#         else:
#             metr_word = "метров"
#         dist_text = f"в {meters} {metr_word}"
#     else:
#         dist_text = "далеко"
# else:
#     dist_text = "расстояние неизвестно"
#             else:
#                 dist_text = "расстояние неизвестно"
#             priority = "Внимание! " if obs.get('priority') else ""
#             descriptions.append(f"{priority}{label_ru}, {dist_text}")
#         if len(obstacles) > 10:
#             descriptions.append(f"и еще {len(obstacles) - 10} объектов")
#     else:
#         descriptions.append("Препятствий не обнаружено")
#     return ". ".join(descriptions)


# # ═══════════════════════════════════════════════════════════════════════
# #  ЭНДПОИНТЫ
# # ═══════════════════════════════════════════════════════════════════════

# @app.route('/')
# def index():
#     """
#     Главная страница
#     ---
#     tags:
#       - General
#     """
#     return jsonify({
#         "status": "Blind Assistant Server v20",
#         "features": [
#             "YOLO детекция 600+ объектов",
#             "Голосовые команды",
#             "Анализ цветов и яркости",
#             "Голосовые заметки и напоминания",
#             "Распознавание лиц (Facenet)",
#             "YAMNet звуковые алерты (521 класс)",
#             "Текстовая регистрация (отдельная таблица)",
#         ]
#     })


# @app.route('/test_connection', methods=['GET'])
# def test_connection():
#     """
#     Проверка подключения
#     ---
#     tags:
#       - General
#     """
#     return jsonify({"status": "ok", "message": "Сервер работает"})


# # ─── VOICE AUTH (для слабовидящих) ────────────────────────────────────

# @app.route('/register_voice', methods=['POST'])
# def register_voice():
#     """
#     Регистрация голосового профиля
#     ---
#     tags:
#       - Auth
#     """
#     temp_audio = temp_wav = None
#     try:
#         if 'audio' not in request.files or 'username' not in request.form:
#             return jsonify({"error": "Необходимо аудио и имя"}), 400
#         username = request.form['username'].strip()
#         audio_file = request.files['audio']
#         temp_audio = f"temp_register_{uuid.uuid4()}.aac"
#         audio_file.save(temp_audio)
#         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
#         if not temp_wav:
#             return jsonify({"error": "Ошибка конвертации"}), 400
#         voice_features = voice_biometrics.extract_mfcc_features(temp_wav)
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
#         existing = cur.fetchone()
#         if existing:
#             cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s", (voice_features, username))
#             message = "Профиль обновлен"
#         else:
#             cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)", (username, voice_features))
#             message = "Профиль создан"
#         conn.commit()
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "message": message, "username": username})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500
#     finally:
#         for f in [temp_audio, temp_wav]:
#             if f and os.path.exists(f):
#                 try:
#                     os.remove(f)
#                 except:
#                     pass


# @app.route('/login_voice', methods=['POST'])
# def login_voice():
#     """
#     Вход по голосу
#     ---
#     tags:
#       - Auth
#     """
#     temp_audio = temp_wav = None
#     try:
#         username = request.form['username'].strip()
#         audio_file = request.files['audio']
#         temp_audio = f"temp_login_{uuid.uuid4()}.aac"
#         audio_file.save(temp_audio)
#         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
#         current_features = voice_biometrics.extract_mfcc_features(temp_wav)
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
#         result = cur.fetchone()
#         if not result:
#             return jsonify({"error": "Пользователь не найден"}), 404
#         similarity = voice_biometrics.compare_voice_features(result[0], current_features)
#         cur.close()
#         conn.close()
#         if similarity > 0.7:
#             return jsonify({
#                 "status": "success",
#                 "message": "Вход выполнен",
#                 "username": username,
#                 "similarity": float(similarity),
#                 "welcome_text": f"Добро пожаловать, {username}! Камера готова.",
#                 "skippable": True
#             })
#         else:
#             return jsonify({"status": "fail", "message": "Голос не распознан"})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500
#     finally:
#         for f in [temp_audio, temp_wav]:
#             if f and os.path.exists(f):
#                 try:
#                     os.remove(f)
#                 except:
#                     pass


# # ─── TEXT AUTH (отдельная таблица text_users) ─────────────────────────

# @app.route('/register_text', methods=['POST'])
# def register_text():
#     """
#     Текстовая регистрация (логин + пароль)
#     ---
#     tags:
#       - Auth
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         password = request.form.get('password', '').strip()
#         profile_type = request.form.get('profile_type', 'hearing')

#         if not username or not password:
#             return jsonify({"error": "Необходимо указать логин и пароль"}), 400

#         if len(username) < 3:
#             return jsonify({"error": "Логин минимум 3 символа"}), 400

#         if len(password) < 4:
#             return jsonify({"error": "Пароль минимум 4 символа"}), 400

#         if not re.match(r'^[a-zA-Z0-9_]+$', username):
#             return jsonify({"error": "Логин: только латиница, цифры, подчёркивание"}), 400

#         conn = get_db_connection()
#         cur = conn.cursor()

#         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
#         if cur.fetchone():
#             cur.close()
#             conn.close()
#             return jsonify({"error": "Это имя уже занято голосовым пользователем"}), 400

#         cur.execute("SELECT id FROM text_users WHERE username = %s", (username,))
#         if cur.fetchone():
#             cur.close()
#             conn.close()
#             return jsonify({"error": "Пользователь с таким логином уже существует"}), 400

#         pwd_hash = hash_password(password)
#         cur.execute(
#             "INSERT INTO text_users (username, password_hash, profile_type) VALUES (%s, %s, %s)",
#             (username, pwd_hash, profile_type)
#         )
#         conn.commit()
#         cur.close()
#         conn.close()

#         print(f"✅ Текстовая регистрация: {username} (профиль: {profile_type})")

#         return jsonify({
#             "status": "success",
#             "message": "Регистрация успешна",
#             "username": username,
#             "profile_type": profile_type,
#         })
#     except Exception as e:
#         print(f"❌ Ошибка register_text: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/login_text', methods=['POST'])
# def login_text():
#     """
#     Текстовый вход (логин + пароль)
#     ---
#     tags:
#       - Auth
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         password = request.form.get('password', '').strip()

#         if not username or not password:
#             return jsonify({"error": "Необходимо указать логин и пароль"}), 400

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             "SELECT id, password_hash, profile_type FROM text_users WHERE username = %s",
#             (username,)
#         )
#         row = cur.fetchone()
#         cur.close()
#         conn.close()

#         if not row:
#             return jsonify({"error": "Пользователь не найден"}), 404

#         if hash_password(password) != row[1]:
#             return jsonify({"error": "Неверный пароль"}), 401

#         profile_type = row[2] or 'hearing'

#         print(f"✅ Текстовый вход: {username} (профиль: {profile_type})")

#         return jsonify({
#             "status": "success",
#             "message": "Вход выполнен",
#             "username": username,
#             "profile_type": profile_type,
#             "welcome_text": f"Добро пожаловать, {username}!",
#         })
#     except Exception as e:
#         print(f"❌ Ошибка login_text: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/get_user_features', methods=['GET'])
# def get_user_features():
#     """
#     Получить список включённых функций (для текстового пользователя)
#     ---
#     tags:
#       - Auth
#     """
#     try:
#         username = request.args.get('username', '').strip()
#         if not username:
#             return jsonify({"error": "Необходим username"}), 400

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("SELECT enabled_features FROM text_users WHERE username = %s", (username,))
#         row = cur.fetchone()
#         cur.close()
#         conn.close()

#         if not row or not row[0]:
#             return jsonify({"status": "success", "features": None})

#         try:
#             features = json_lib.loads(row[0])
#         except:
#             features = None

#         return jsonify({"status": "success", "features": features})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/update_user_features', methods=['POST'])
# def update_user_features():
#     """
#     Сохранить список включённых функций (для текстового пользователя)
#     ---
#     tags:
#       - Auth
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         features = request.form.get('features', '')

#         if not username:
#             return jsonify({"error": "Необходим username"}), 400

#         try:
#             features_list = json_lib.loads(features) if features else []
#             if not isinstance(features_list, list):
#                 return jsonify({"error": "features должен быть JSON-массивом"}), 400
#         except:
#             return jsonify({"error": "Неверный формат features"}), 400

#         features_str = json_lib.dumps(features_list)

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("UPDATE text_users SET enabled_features = %s WHERE username = %s",
#                     (features_str, username))
#         conn.commit()
#         cur.close()
#         conn.close()

#         return jsonify({"status": "success", "features": features_list})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─── DETECTION ────────────────────────────────────────────────────────

# @app.route('/process_frame', methods=['POST'])
# def process_frame():
#     """
#     Обработка кадра с камеры
#     ---
#     tags:
#       - Detection
#     """
#     try:
#         if 'frame' not in request.files:
#             return jsonify({"error": "Кадр не предоставлен"}), 400
#         frame_bytes = request.files['frame'].read()
#         nparr = np.frombuffer(frame_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
#         if frame is None:
#             return jsonify({"error": "Неверное изображение"}), 400
#         obstacles = detect_objects(frame)
#         colors = color_analyzer.analyze_colors(frame)
#         brightness = color_analyzer.get_brightness_level(frame)
#         annotated_frame = object_visualizer.draw_detections(frame, obstacles)
#         description = generate_obstacle_description(obstacles, colors, brightness)
#         audio_path = tts_engine.text_to_speech(description, lang='ru')
#         annotated_path = f"annotated_{uuid.uuid4()}.jpg"
#         cv2.imwrite(annotated_path, annotated_frame)
#         with open(annotated_path, 'rb') as f:
#             annotated_base64 = base64.b64encode(f.read()).decode('utf-8')
#         os.remove(annotated_path)
#         return jsonify({
#             "obstacles": obstacles,
#             "colors": colors,
#             "brightness": brightness,
#             "description": description,
#             "count": len(obstacles),
#             "audio_available": audio_path is not None,
#             "annotated_frame": annotated_base64,
#             "message": "Кадр обработан"
#         })
#     except Exception as e:
#         print(f"❌ Ошибка: {e}")
#         return jsonify({"error": str(e)}), 500


# # ─── COMMANDS ─────────────────────────────────────────────────────────

# @app.route('/voice_command', methods=['POST'])
# def voice_command():
#     """
#     Распознавание голосовой команды
#     ---
#     tags:
#       - Commands
#     """
#     try:
#         text = request.form.get('text', '').lower().strip()
#         username = request.form.get('username', '')
#         print(f"🎤 Голосовая команда: '{text}'")
#         if not text:
#             return jsonify({"error": "Текст не распознан"}), 400

#         command = voice_command_recognizer.recognize_command(text)

#         if command == 'время':
#             time_data = time_service.get_current_time()
#             return jsonify({"status": "success", "command": "время", "data": time_data})

#         elif command == 'заметка':
#             clean_text, remind_dt = voice_command_recognizer.extract_note_time(text)
#             result = {
#                 "status": "success",
#                 "command": "заметка",
#                 "message": "Режим заметок активирован",
#                 "available_actions": ["добавить заметку", "показать заметки", "удалить заметку"]
#             }
#             if remind_dt:
#                 remind_str = remind_dt.strftime("%Y-%m-%d %H:%M:%S")
#                 result["detected_time"] = remind_str
#                 result["detected_text"] = clean_text
#                 result["message"] = f"Напоминание распознано: {remind_str}"
#             return jsonify(result)

#         elif command in ['сканировать', 'выйти', 'субтитры', 'лица', 'навигация', 'цвет', 'sos']:
#             return jsonify({"status": "success", "command": command})
#         else:
#             return jsonify({
#                 "status": "unknown",
#                 "message": "Команда не распознана",
#                 "received_text": text,
#                 "available_commands": ["сканировать", "время", "заметка", "выйти", "лица", "навигация", "цвет", "sos"]
#             })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─── TIME ─────────────────────────────────────────────────────────────

# @app.route('/get_time', methods=['GET'])
# def get_time():
#     """
#     Получить текущее время
#     ---
#     tags:
#       - Time
#     """
#     try:
#         time_data = time_service.get_current_time()
#         return jsonify(time_data)
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─── NOTES ────────────────────────────────────────────────────────────

# @app.route('/add_note', methods=['POST'])
# def add_note():
#     """
#     Добавить заметку
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         username = request.form.get('username')
#         note_text = request.form.get('note_text')
#         remind_at_str = request.form.get('remind_at')
#         remind_text = request.form.get('remind_text')

#         if not username or not note_text:
#             return jsonify({"error": "Необходимо имя пользователя и текст заметки"}), 400

#         user_id = get_user_id_by_username(username)
#         if not user_id:
#             return jsonify({"error": "Пользователь не найден"}), 404

#         remind_at = None

#         if remind_at_str:
#             try:
#                 remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
#             except ValueError:
#                 return jsonify({"error": "Неверный формат времени. Используйте YYYY-MM-DD HH:MM:SS"}), 400
#         elif remind_text:
#             remind_at = natural_time_parser.parse(remind_text)
#             if remind_at is None:
#                 return jsonify({
#                     "error": "Не удалось распознать время из текста",
#                     "tip": "Скажите например: 'завтра в 9 утра', 'через час', 'в пятницу в 15:30'"
#                 }), 400
#         elif note_text:
#             _, auto_dt = voice_command_recognizer.extract_note_time(note_text)
#             if auto_dt:
#                 remind_at = auto_dt

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             """INSERT INTO voice_notes (user_id, note_text, remind_at, created_at)
#                VALUES (%s, %s, %s, NOW()) RETURNING id""",
#             (user_id, note_text, remind_at)
#         )
#         note_id = cur.fetchone()[0]
#         conn.commit()
#         cur.close()
#         conn.close()

#         remind_str = remind_at.strftime("%Y-%m-%d %H:%M:%S") if remind_at else None
#         print(f"✅ Заметка #{note_id} создана для {username}, напоминание: {remind_str}")

#         return jsonify({
#             "status": "success",
#             "message": "Заметка создана",
#             "note_id": note_id,
#             "note_text": note_text,
#             "remind_at": remind_str
#         })
#     except Exception as e:
#         print(f"❌ Ошибка создания заметки: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/get_notes', methods=['GET'])
# def get_notes():
#     """
#     Получить заметки пользователя
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         username = request.args.get('username')
#         if not username:
#             return jsonify({"error": "Необходимо имя пользователя"}), 400
#         user_id = get_user_id_by_username(username)
#         if not user_id:
#             return jsonify({"error": "Пользователь не найден"}), 404
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             """SELECT id, note_text, remind_at, created_at, is_completed
#                FROM voice_notes
#                WHERE user_id = %s AND is_completed = FALSE
#                ORDER BY created_at DESC""",
#             (user_id,)
#         )
#         notes = []
#         for row in cur.fetchall():
#             notes.append({
#                 "id": row[0],
#                 "note_text": row[1],
#                 "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S") if row[2] else None,
#                 "created_at": row[3].strftime("%Y-%m-%d %H:%M:%S"),
#                 "is_completed": row[4]
#             })
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "notes": notes, "count": len(notes)})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/update_note', methods=['POST'])
# def update_note():
#     """
#     Обновить заметку
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         note_id = request.form.get('note_id')
#         note_text = request.form.get('note_text')
#         remind_at_str = request.form.get('remind_at')
#         remind_text = request.form.get('remind_text')

#         if not note_id:
#             return jsonify({"error": "Необходим ID заметки"}), 400

#         conn = get_db_connection()
#         cur = conn.cursor()

#         if note_text:
#             cur.execute("UPDATE voice_notes SET note_text = %s WHERE id = %s", (note_text, note_id))

#         if remind_at_str:
#             try:
#                 remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
#                 cur.execute("UPDATE voice_notes SET remind_at = %s WHERE id = %s", (remind_at, note_id))
#             except ValueError:
#                 return jsonify({"error": "Неверный формат времени"}), 400
#         elif remind_text:
#             remind_at = natural_time_parser.parse(remind_text)
#             if remind_at:
#                 cur.execute("UPDATE voice_notes SET remind_at = %s WHERE id = %s", (remind_at, note_id))

#         conn.commit()
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "message": "Заметка обновлена"})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/delete_note', methods=['POST'])
# def delete_note():
#     """
#     Удалить заметку
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         note_id = request.form.get('note_id')
#         if not note_id:
#             return jsonify({"error": "Необходим ID заметки"}), 400
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("DELETE FROM voice_notes WHERE id = %s", (note_id,))
#         conn.commit()
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "message": "Заметка удалена"})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/complete_note', methods=['POST'])
# def complete_note():
#     """
#     Отметить заметку как выполненную
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         note_id = request.form.get('note_id')
#         if not note_id:
#             return jsonify({"error": "Необходим ID заметки"}), 400
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("UPDATE voice_notes SET is_completed = TRUE WHERE id = %s", (note_id,))
#         conn.commit()
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "message": "Заметка отмечена как выполненная"})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/check_reminders', methods=['GET'])
# def check_reminders():
#     """
#     Проверка активных напоминаний
#     ---
#     tags:
#       - Notes
#     """
#     try:
#         username = request.args.get('username')
#         if not username:
#             return jsonify({"error": "Необходимо имя пользователя"}), 400
#         user_id = get_user_id_by_username(username)
#         if not user_id:
#             return jsonify({"error": "Пользователь не найден"}), 404
#         conn = get_db_connection()
#         cur = conn.cursor()
#         now = datetime.now(TIMEZONE)
#         one_minute_later = now + timedelta(minutes=1)
#         cur.execute(
#             """SELECT id, note_text, remind_at
#                FROM voice_notes
#                WHERE user_id = %s
#                AND remind_at IS NOT NULL
#                AND remind_at <= %s
#                AND is_completed = FALSE
#                ORDER BY remind_at ASC""",
#             (user_id, one_minute_later)
#         )
#         reminders = []
#         for row in cur.fetchall():
#             reminders.append({
#                 "id": row[0],
#                 "note_text": row[1],
#                 "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S")
#             })
#         cur.close()
#         conn.close()
#         return jsonify({"status": "success", "reminders": reminders, "count": len(reminders)})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/parse_time', methods=['POST'])
# def parse_time():
#     """
#     Парсер естественного времени для заметок
#     ---
#     tags:
#       - Time
#     """
#     try:
#         text = request.form.get('text', '').strip()
#         if not text:
#             return jsonify({"error": "Текст не передан"}), 400

#         parsed = natural_time_parser.parse(text)
#         if parsed:
#             return jsonify({
#                 "status": "success",
#                 "datetime": parsed.strftime("%Y-%m-%d %H:%M:%S"),
#                 "readable": parsed.strftime("%d.%m.%Y в %H:%M")
#             })
#         else:
#             return jsonify({
#                 "status": "not_found",
#                 "message": "Не удалось распознать время",
#                 "tip": "Попробуйте: 'завтра в 9', 'через час', 'в пятницу в 15:30'"
#             })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ═══════════════════════════════════════════════════════════════════════
# # WHISPER — СУБТИТРЫ
# # ═══════════════════════════════════════════════════════════════════════
# import torch
# import torchaudio
# import torchaudio.transforms as T
# from faster_whisper import WhisperModel

# print("🔄 Загрузка Whisper...")
# whisper_model = WhisperModel("base", device="cpu", compute_type="int8", num_workers=2, cpu_threads=4)
# print("✅ Whisper готов")


# @app.route('/transcribe', methods=['POST'])
# def transcribe():
#     """
#     Транскрибация аудио в текст
#     ---
#     tags:
#       - Sound
#     """
#     temp_audio = temp_wav = None
#     try:
#         if 'audio' not in request.files:
#             return jsonify({"error": "Аудио не передано"}), 400

#         audio_file = request.files['audio']
#         lang = request.form.get('lang', None)

#         temp_audio = f"temp_transcribe_{uuid.uuid4()}.aac"
#         audio_file.save(temp_audio)

#         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
#         if not temp_wav:
#             return jsonify({"error": "Ошибка конвертации аудио"}), 400

#         segments, info = whisper_model.transcribe(
#             temp_wav,
#             language=lang if lang else "ru",
#             beam_size=1,
#             best_of=1,
#             vad_filter=True,
#             vad_parameters=dict(min_silence_duration_ms=400),
#             without_timestamps=True,
#             condition_on_previous_text=False,
#         )

#         text = " ".join([s.text.strip() for s in segments]).strip()
#         detected_lang = info.language
#         confidence = round(info.language_probability, 2)

#         print(f"📝 Транскрибировано [{detected_lang}]: '{text}'")

#         return jsonify({
#             "status": "success",
#             "text": text,
#             "language": detected_lang,
#             "confidence": confidence,
#             "empty": len(text) == 0
#         })

#     except Exception as e:
#         print(f"❌ Ошибка транскрибации: {e}")
#         return jsonify({"error": str(e)}), 500
#     finally:
#         for f in [temp_audio, temp_wav]:
#             if f and os.path.exists(f):
#                 try:
#                     os.remove(f)
#                 except:
#                     pass


# # ═══════════════════════════════════════════════════════════════════════
# # YAMNet — ЗВУКОВЫЕ АЛЕРТЫ
# # ═══════════════════════════════════════════════════════════════════════
# print("🔄 Загрузка YAMNet...")

# import tensorflow as tf
# import tensorflow_hub as hub
# import csv

# yamnet_model = hub.load("https://tfhub.dev/google/yamnet/1")

# class_map_path = yamnet_model.class_map_path().numpy().decode('utf-8')
# yamnet_classes = []
# with open(class_map_path, 'r', encoding='utf-8') as f:
#     reader = csv.DictReader(f)
#     for row in reader:
#         yamnet_classes.append(row['display_name'])

# print(f"✅ YAMNet готов ({len(yamnet_classes)} классов)")


# SOUND_ALERTS = {
#     "Siren":                              ("Сирена",              "danger"),
#     "Civil defense siren":                ("Аварийная сирена",    "danger"),
#     "Smoke detector":                     ("Пожарная тревога",    "danger"),
#     "Fire alarm":                         ("Пожарная тревога",    "danger"),
#     "Smoke alarm":                        ("Пожарная тревога",    "danger"),
#     "Ambulance (siren)":                  ("Скорая помощь",       "danger"),
#     "Police car (siren)":                 ("Полиция",             "danger"),
#     "Fire engine, fire truck (siren)":    ("Пожарная машина",     "danger"),
#     "Car alarm":                          ("Сигнализация авто",   "danger"),
#     "Air horn, truck horn":               ("Гудок",               "danger"),
#     "Vehicle horn, car horn, honking":    ("Автогудок",           "danger"),
#     "Explosion":                          ("Взрыв",               "danger"),
#     "Gunshot, gunfire":                   ("Выстрел",             "danger"),
#     "Glass":                              ("Звон стекла",         "danger"),
#     "Shatter":                            ("Бьющееся стекло",     "danger"),
#     "Doorbell":                           ("Дверной звонок",      "warning"),
#     "Ding-dong":                          ("Звонок",              "warning"),
#     "Telephone bell ringing":             ("Телефонный звонок",   "warning"),
#     "Ringtone":                           ("Рингтон",             "warning"),
#     "Alarm clock":                        ("Будильник",           "warning"),
#     "Beep, bleep":                        ("Сигнал",              "warning"),
#     "Buzzer":                             ("Зуммер",              "warning"),
#     "Microwave oven":                     ("Микроволновка",       "warning"),
#     "Crying, sobbing":                    ("Плач",                "warning"),
#     "Baby cry, infant cry":               ("Плач ребёнка",        "warning"),
#     "Screaming":                          ("Крик",                "warning"),
#     "Shout":                              ("Крик",                "warning"),
#     "Yell":                               ("Окрик",               "warning"),
#     "Bark":                               ("Лай собаки",          "warning"),
#     "Dog":                                ("Собака",              "warning"),
#     "Knock":                              ("Стук в дверь",        "info"),
#     "Door":                               ("Звук двери",          "info"),
#     "Slam":                               ("Хлопок двери",        "info"),
#     "Applause":                           ("Аплодисменты",        "info"),
#     "Cheering":                           ("Радостные крики",     "info"),
#     "Laughter":                           ("Смех",                "info"),
#     "Whistle":                            ("Свист",               "info"),
#     "Cat":                                ("Кошка",               "info"),
#     "Meow":                               ("Мяуканье",            "info"),
#     "Water":                              ("Звук воды",           "info"),
#     "Music":                              ("Музыка",              "info"),
# }


# def classify_audio_yamnet(wav_path):
#     try:
#         waveform, sample_rate = torchaudio.load(wav_path)

#         if waveform.shape[0] > 1:
#             waveform = waveform.mean(dim=0, keepdim=True)
#         if sample_rate != 16000:
#             resampler = T.Resample(orig_freq=sample_rate, new_freq=16000)
#             waveform = resampler(waveform)

#         audio_np = waveform.squeeze().numpy().astype(np.float32)

#         if len(audio_np) < 16000 * 0.5:
#             print(f"⚠️ Аудио слишком короткое: {len(audio_np)/16000:.2f}с")
#             return []

#         energy = float(np.sqrt(np.mean(audio_np ** 2)))
#         if energy < 0.005:
#             print(f"⚠️ Аудио слишком тихое (energy={energy:.4f}), пропуск")
#             return []

#         scores, embeddings, spectrogram = yamnet_model(audio_np)
#         scores_np = scores.numpy()
#         mean_scores = scores_np.mean(axis=0)

#         top_indices = np.argsort(mean_scores)[::-1][:10]

#         print(f"🔊 Энергия: {energy:.4f}")
#         print(f"   Топ классов YAMNet:")
#         for idx in top_indices[:5]:
#             class_name = yamnet_classes[idx]
#             score = mean_scores[idx]
#             print(f"     {class_name}: {score:.3f}")

#         alerts = []
#         seen_alerts = set()

#         for idx in top_indices:
#             class_name = yamnet_classes[idx]
#             score = float(mean_scores[idx])

#             if score < 0.15:
#                 continue

#             for key, (ru_name, level) in SOUND_ALERTS.items():
#                 if key.lower() in class_name.lower():
#                     if ru_name in seen_alerts:
#                         continue
#                     seen_alerts.add(ru_name)
#                     alerts.append({
#                         "name": ru_name,
#                         "level": level,
#                         "score": round(score, 3),
#                         "class": class_name,
#                     })
#                     break

#         level_order = {'danger': 0, 'warning': 1, 'info': 2}
#         alerts.sort(key=lambda a: level_order.get(a['level'], 3))

#         print(f"🔊 Алертов обнаружено: {len(alerts)}")
#         return alerts

#     except Exception as e:
#         print(f"❌ Ошибка классификатора: {e}")
#         import traceback
#         traceback.print_exc()
#         return []


# @app.route('/classify_sound', methods=['POST'])
# def classify_sound():
#     """
#     Классификация звуков (YAMNet)
#     ---
#     tags:
#       - Sound
#     """
#     temp_audio = temp_wav = None
#     try:
#         if 'audio' not in request.files:
#             return jsonify({"error": "Аудио не передано"}), 400

#         audio_file = request.files['audio']
#         temp_audio = f"temp_sound_{uuid.uuid4()}.aac"
#         audio_file.save(temp_audio)

#         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
#         if not temp_wav:
#             return jsonify({"error": "Ошибка конвертации"}), 400

#         alerts = classify_audio_yamnet(temp_wav)
#         has_danger = any(a['level'] == 'danger' for a in alerts)
#         has_alert = len(alerts) > 0

#         print(f"🔊 Звуков обнаружено: {len(alerts)}, опасных: {has_danger}")

#         return jsonify({
#             "status": "success",
#             "alerts": alerts,
#             "has_alert": has_alert,
#             "has_danger": has_danger,
#             "count": len(alerts),
#         })

#     except Exception as e:
#         print(f"❌ Ошибка classify_sound: {e}")
#         return jsonify({"error": str(e)}), 500
#     finally:
#         for f in [temp_audio, temp_wav]:
#             if f and os.path.exists(f):
#                 try:
#                     os.remove(f)
#                 except:
#                     pass


# # ═══════════════════════════════════════════════════════════════════════
# # OCR — EASYOCR
# # ═══════════════════════════════════════════════════════════════════════
# import easyocr

# print("🔄 Загрузка EasyOCR (русский + английский)...")
# ocr_reader = easyocr.Reader(['ru', 'en'], gpu=False)
# print("✅ EasyOCR готов")


# @app.route('/read_text', methods=['POST'])
# def read_text():
#     """
#     Распознавание текста на изображении (OCR)
#     ---
#     tags:
#       - Detection
#     """
#     try:
#         if 'frame' not in request.files:
#             return jsonify({"error": "Кадр не передан"}), 400

#         frame_bytes = request.files['frame'].read()
#         nparr = np.frombuffer(frame_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

#         if frame is None:
#             return jsonify({"error": "Неверное изображение"}), 400

#         results = ocr_reader.readtext(frame)

#         if not results:
#             return jsonify({
#                 "status": "success",
#                 "text": "",
#                 "empty": True,
#                 "message": "Текст не обнаружен"
#             })

#         confident = [(bbox, text, conf) for bbox, text, conf in results if conf > 0.3]

#         if not confident:
#             return jsonify({
#                 "status": "success",
#                 "text": "",
#                 "empty": True,
#                 "message": "Текст не обнаружен"
#             })

#         confident.sort(key=lambda x: x[0][0][1])
#         full_text = " ".join([text for _, text, _ in confident])

#         blocks = []
#         for bbox, text, conf in confident:
#             blocks.append({
#                 "text": text,
#                 "confidence": round(conf, 2)
#             })

#         print(f"📖 OCR результат: '{full_text}' ({len(blocks)} блоков)")

#         return jsonify({
#             "status": "success",
#             "text": full_text,
#             "blocks": blocks,
#             "count": len(blocks),
#             "empty": False
#         })

#     except Exception as e:
#         print(f"❌ Ошибка OCR: {e}")
#         return jsonify({"error": str(e)}), 500


# # ═══════════════════════════════════════════════════════════════════════
# # НАВИГАЦИЯ (улучшенная — по площади объекта на экране)
# # ═══════════════════════════════════════════════════════════════════════

# @app.route('/navigate', methods=['POST'])
# def navigate():
#     """
#     Навигационные подсказки
#     ---
#     tags:
#       - Detection
#     """
#     try:
#         if 'frame' not in request.files:
#             return jsonify({"error": "Кадр не передан"}), 400

#         frame_bytes = request.files['frame'].read()
#         nparr = np.frombuffer(frame_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
#         if frame is None:
#             return jsonify({"error": "Неверное изображение"}), 400

#         frame_height, frame_width = frame.shape[:2]
#         frame_area = frame_height * frame_width
#         obstacles = detect_objects(frame)

#         if not obstacles:
#             return jsonify({
#                 "status": "success",
#                 "hint": "Путь свободен",
#                 "direction": "clear",
#                 "obstacles_count": 0
#             })

#         IGNORE_LABELS = {
#             'bottle', 'cup', 'glass', 'wine glass', 'mug',
#             'bowl', 'plate', 'fork', 'knife', 'spoon',
#             'book', 'pen', 'pencil', 'cell phone', 'telephone',
#             'remote', 'mouse', 'keyboard', 'scissors',
#             'apple', 'banana', 'orange', 'lemon', 'sandwich',
#             'pizza', 'cake', 'cookie', 'donut',
#             'tie', 'hat', 'cap', 'glasses', 'sunglasses',
#             'clock', 'vase', 'picture frame', 'flag',
#             'toy', 'ball', 'kite',
#             'human face', 'human hand', 'human foot', 'human ear',
#             'human nose', 'human mouth', 'human eye', 'human head',
#         }

#         IMPORTANT_LABELS = {
#             'person', 'man', 'woman', 'boy', 'girl',
#             'car', 'bicycle', 'motorcycle', 'bus', 'truck', 'van',
#             'chair', 'table', 'desk', 'couch', 'sofa', 'bed',
#             'bench', 'cabinet', 'shelf', 'door', 'stairs', 'ladder',
#             'dog', 'cat', 'horse', 'cow',
#             'tree', 'pole', 'traffic light', 'stop sign',
#             'refrigerator', 'tv', 'fountain',
#         }

#         filtered = []
#         for o in obstacles:
#             label = o['label']
#             if label in IGNORE_LABELS:
#                 continue

#             bbox = o['bbox']
#             box_w = bbox[2] - bbox[0]
#             box_h = bbox[3] - bbox[1]
#             box_area = box_w * box_h
#             area_pct = (box_area / frame_area) * 100

#             o['area_pct'] = area_pct
#             o['is_important'] = label in IMPORTANT_LABELS

#             if area_pct > 3.0 or (o['is_important'] and area_pct > 1.5):
#                 filtered.append(o)

#         if not filtered:
#             return jsonify({
#                 "status": "success",
#                 "hint": "Путь свободен",
#                 "direction": "clear",
#                 "obstacles_count": 0
#             })

#         filtered.sort(key=lambda o: (not o['is_important'], -o['area_pct']))

#         main = filtered[0]
# label_ru = translate_label(label_en)
#         main_area = main['area_pct']
#         main_distance = main.get('distance_m')

#         if main_area > 25:
#             proximity = "очень близко"
#             is_critical = True
#         elif main_area > 10:
#             proximity = "близко"
#             is_critical = False
#         else:
#             if main_distance and main_distance < 3:
#                 proximity = f"в {int(main_distance)} метрах"
#             else:
#                 proximity = "впереди"
#             is_critical = False

#         x_center = main['x_center']
#         left_zone = frame_width * 0.40
#         right_zone = frame_width * 0.60

#         if is_critical:
#             hint = f"Стоп! {main_label_ru} {proximity}"
#             direction = "stop"
#         elif x_center < left_zone:
#             hint = f"{main_label_ru} слева, держитесь правее"
#             direction = "right"
#         elif x_center > right_zone:
#             hint = f"{main_label_ru} справа, держитесь левее"
#             direction = "left"
#         else:
#             left_count = sum(1 for o in filtered if o['x_center'] < frame_width / 2)
#             right_count = sum(1 for o in filtered if o['x_center'] >= frame_width / 2)
#             if left_count > right_count:
#                 hint = f"{main_label_ru} впереди, обходите справа"
#                 direction = "right"
#             else:
#                 hint = f"{main_label_ru} впереди, обходите слева"
#                 direction = "left"

#         if len(filtered) > 1:
#             second = filtered[1]
#             if second['area_pct'] > 8:
# label_ru = translate_label(label_en)
#                 hint += f". Также {second_label_ru} рядом"

#         print(f"🧭 Навигация: {hint}")
#         print(f"   Главное: {main['label']} ({main_area:.1f}% кадра)")
#         print(f"   Всего препятствий после фильтра: {len(filtered)}")

#         return jsonify({
#             "status": "success",
#             "hint": hint,
#             "direction": direction,
#             "nearest_label": main_label_ru,
#             "nearest_distance": main_distance,
#             "main_area_pct": round(main_area, 1),
#             "obstacles_count": len(filtered)
#         })

#     except Exception as e:
#         print(f"❌ Ошибка навигации: {e}")
#         import traceback
#         traceback.print_exc()
#         return jsonify({"error": str(e)}), 500


# # ═══════════════════════════════════════════════════════════════════════
# # РАСПОЗНАВАНИЕ ЛИЦ (Facenet + cosine)
# # ═══════════════════════════════════════════════════════════════════════

# import shutil

# FACES_DIR = "registered_faces"
# os.makedirs(FACES_DIR, exist_ok=True)

# FACE_MODEL = "Facenet"
# FACE_METRIC = "cosine"
# FACE_THRESHOLD = 0.50
# FACE_DETECTOR = "mtcnn"


# def clear_face_cache(user_dir):
#     for f in os.listdir(user_dir):
#         if f.endswith('.pkl'):
#             try:
#                 os.remove(os.path.join(user_dir, f))
#                 print(f"🗑️ Удалён кэш: {f}")
#             except:
#                 pass


# @app.route('/register_face', methods=['POST'])
# def register_face():
#     """
#     Регистрация лица знакомого
#     ---
#     tags:
#       - Faces
#     """
#     temp_path = None
#     try:
#         if 'photo' not in request.files or 'name' not in request.form:
#             return jsonify({"error": "Необходимо фото и имя"}), 400

#         name = request.form['name'].strip().replace(' ', '_')
#         username = request.form.get('username', 'default')
#         if not re.match(r'^[a-zA-Z0-9_]+$', username):
#             username = 'default'
#         photo = request.files['photo']

#         if not re.match(r'^[a-zA-Z0-9_]+$', name):
#             return jsonify({
#                 "error": "Имя должно быть на английском. Используйте только латинские буквы (например: Mama, Alex, Brother)"
#             }), 400

#         user_dir = os.path.join(FACES_DIR, username)
#         os.makedirs(user_dir, exist_ok=True)

#         temp_path = f"temp_face_{uuid.uuid4()}.jpg"
#         photo.save(temp_path)

#         try:
#             faces = DeepFace.extract_faces(
#                 temp_path,
#                 detector_backend=FACE_DETECTOR,
#                 enforce_detection=True,
#                 align=True
#             )
#             print(f"✅ Найдено лиц на фото: {len(faces)}")
#         except Exception as e:
#             print(f"❌ Лицо не обнаружено: {e}")
#             return jsonify({"error": "Лицо не обнаружено на фото. Сделайте фото так, чтобы лицо было хорошо видно"}), 400

#         save_path = os.path.join(user_dir, f"{name}.jpg")
#         shutil.copy(temp_path, save_path)

#         clear_face_cache(user_dir)

#         print(f"✅ Лицо зарегистрировано: {name} для {username}")

#         return jsonify({
#             "status": "success",
#             "message": f"Лицо {name} зарегистрировано",
#             "name": name
#         })

#     except Exception as e:
#         print(f"❌ Ошибка регистрации лица: {e}")
#         return jsonify({"error": str(e)}), 500
#     finally:
#         if temp_path and os.path.exists(temp_path):
#             try: os.remove(temp_path)
#             except: pass


# @app.route('/recognize_face', methods=['POST'])
# def recognize_face():
#     """
#     Распознавание лица на кадре
#     ---
#     tags:
#       - Faces
#     """
#     temp_path = None
#     try:
#         if 'frame' not in request.files:
#             return jsonify({"error": "Кадр не передан"}), 400

#         username = request.form.get('username', 'default')
#         if not re.match(r'^[a-zA-Z0-9_]+$', username):
#             username = 'default'
#         frame_bytes = request.files['frame'].read()
#         nparr = np.frombuffer(frame_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

#         if frame is None:
#             return jsonify({"error": "Неверное изображение"}), 400

#         user_dir = os.path.join(FACES_DIR, username)
#         photos = [f for f in os.listdir(user_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))] if os.path.exists(user_dir) else []

#         if not photos:
#             return jsonify({
#                 "status": "success",
#                 "recognized": False,
#                 "message": "Нет зарегистрированных лиц"
#             })

#         print(f"🔎 Ищу среди {len(photos)} зарегистрированных лиц...")

#         temp_path = f"temp_recognize_{uuid.uuid4()}.jpg"
#         cv2.imwrite(temp_path, frame)

#         try:
#             try:
#                 detected_faces = DeepFace.extract_faces(
#                     img_path=temp_path,
#                     detector_backend=FACE_DETECTOR,
#                     enforce_detection=False,
#                     align=True
#                 )
#                 good_faces = [f for f in detected_faces if f.get('confidence', 0) > 0.9]
#                 print(f"👤 На кадре найдено лиц: {len(detected_faces)}, уверенных: {len(good_faces)}")
#             except Exception as e:
#                 print(f"⚠️ Не удалось проверить лица: {e}")
#                 good_faces = []

#             if not good_faces:
#                 print("❌ На кадре нет чёткого лица — отказ распознавания")
#                 return jsonify({
#                     "status": "success",
#                     "recognized": False,
#                     "name": None,
#                     "message": "Лицо не видно. Поверните камеру к лицу"
#                 })

#             results = DeepFace.find(
#                 img_path=temp_path,
#                 db_path=user_dir,
#                 model_name=FACE_MODEL,
#                 distance_metric=FACE_METRIC,
#                 enforce_detection=False,
#                 detector_backend=FACE_DETECTOR,
#                 silent=True,
#                 align=True
#             )

#             print(f"🔍 DeepFace вернул {len(results) if results else 0} наборов")

#             if results and len(results) > 0 and len(results[0]) > 0:
#                 df = results[0]
#                 print(f"   В таблице {len(df)} совпадений")

#                 best = df.iloc[0]
#                 identity_path = best['identity']
#                 name = os.path.splitext(os.path.basename(identity_path))[0].replace('_', ' ')

#                 distance = None
#                 for col in df.columns:
#                     if 'distance' in col.lower() or '_cosine' in col.lower() or '_euclidean' in col.lower():
#                         try:
#                             distance = float(best[col])
#                             print(f"   📏 Дистанция из '{col}' = {distance:.4f}")
#                             break
#                         except:
#                             continue

#                 if distance is None:
#                     distance = 1.0

#                 print(f"📊 Лучшее: {name}, distance={distance:.4f}, threshold={FACE_THRESHOLD}")

#                 if distance < FACE_THRESHOLD:
#                     confidence = round(max(0.0, 1.0 - distance), 2)
#                     print(f"✅ РАСПОЗНАН: {name} (уверенность: {confidence})")
#                     return jsonify({
#                         "status": "success",
#                         "recognized": True,
#                         "name": name,
#                         "distance": distance,
#                         "confidence": confidence,
#                         "message": f"Перед вами {name}"
#                     })
#                 else:
#                     print(f"❌ Дистанция {distance:.4f} > порога {FACE_THRESHOLD} — незнакомец")

#         except Exception as e:
#             print(f"⚠️ DeepFace ошибка: {e}")
#             import traceback
#             traceback.print_exc()

#         return jsonify({
#             "status": "success",
#             "recognized": False,
#             "name": None,
#             "message": "Незнакомый человек"
#         })

#     except Exception as e:
#         print(f"❌ Ошибка распознавания лица: {e}")
#         return jsonify({"error": str(e)}), 500
#     finally:
#         if temp_path and os.path.exists(temp_path):
#             try: os.remove(temp_path)
#             except: pass


# @app.route('/list_faces', methods=['GET'])
# def list_faces():
#     """
#     Список зарегистрированных лиц
#     ---
#     tags:
#       - Faces
#     """
#     try:
#         username = request.args.get('username', 'default')
#         user_dir = os.path.join(FACES_DIR, username)
#         if not os.path.exists(user_dir):
#             return jsonify({"status": "success", "faces": [], "count": 0})

#         faces = []
#         for f in os.listdir(user_dir):
#             if f.lower().endswith(('.jpg', '.jpeg', '.png')):
#                 name = os.path.splitext(f)[0].replace('_', ' ')
#                 faces.append(name)

#         return jsonify({"status": "success", "faces": faces, "count": len(faces)})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/delete_face', methods=['POST'])
# def delete_face():
#     """
#     Удалить лицо из базы
#     ---
#     tags:
#       - Faces
#     """
#     try:
#         name = request.form.get('name', '').strip().replace(' ', '_')
#         username = request.form.get('username', 'default')
#         if not re.match(r'^[a-zA-Z0-9_]+$', username):
#             username = 'default'
#         user_dir = os.path.join(FACES_DIR, username)
#         path = os.path.join(user_dir, f"{name}.jpg")
#         if os.path.exists(path):
#             os.remove(path)
#             clear_face_cache(user_dir)
#             return jsonify({"status": "success", "message": f"{name} удалён"})
#         return jsonify({"error": "Лицо не найдено"}), 404
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ─── TRUSTED CONTACTS ─────────────────────────────────────────────────

# @app.route('/get_contacts', methods=['GET'])
# def get_contacts():
#     """
#     Список доверенных контактов
#     ---
#     tags:
#       - General
#     """
#     try:
#         username = request.args.get('username')
#         user_id = get_user_id_by_username(username)
#         if not user_id:
#             return jsonify({"status": "success", "contacts": []})
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             "SELECT id, name, phone, relation, is_primary FROM trusted_contacts WHERE user_id = %s ORDER BY is_primary DESC",
#             (user_id,)
#         )
#         contacts = [{"id": r[0], "name": r[1], "phone": r[2], "relation": r[3], "is_primary": r[4]} for r in cur.fetchall()]
#         cur.close(); conn.close()
#         return jsonify({"status": "success", "contacts": contacts})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/add_contact', methods=['POST'])
# def add_contact():
#     """
#     Добавить контакт
#     ---
#     tags:
#       - General
#     """
#     try:
#         username = request.form.get('username')
#         name = request.form.get('name')
#         phone = request.form.get('phone')
#         relation = request.form.get('relation', '')
#         is_primary = request.form.get('is_primary', 'false').lower() == 'true'
#         user_id = get_user_id_by_username(username)
#         if not user_id:
#             return jsonify({"error": "Пользователь не найден"}), 404
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             "INSERT INTO trusted_contacts (user_id, name, phone, relation, is_primary) VALUES (%s, %s, %s, %s, %s) RETURNING id",
#             (user_id, name, phone, relation, is_primary)
#         )
#         contact_id = cur.fetchone()[0]
#         conn.commit(); cur.close(); conn.close()
#         return jsonify({"status": "success", "contact_id": contact_id})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# @app.route('/delete_contact', methods=['POST'])
# def delete_contact():
#     """
#     Удалить контакт
#     ---
#     tags:
#       - General
#     """
#     try:
#         contact_id = request.form.get('contact_id')
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute("DELETE FROM trusted_contacts WHERE id = %s", (contact_id,))
#         conn.commit(); cur.close(); conn.close()
#         return jsonify({"status": "success"})
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# # ═══════════════════════════════════════════════════════════════════════
# # ЦВЕТ ОДЕЖДЫ
# # ═══════════════════════════════════════════════════════════════════════

# @app.route('/detect_clothing_color', methods=['POST'])
# def detect_clothing_color():
#     """
#     Определение цвета одежды.
#     1. Ищет человека через YOLO.
#     2. Если нашёл — анализирует зону торса (от плеч до пояса).
#     3. Если нет — анализирует центральную зону кадра.
#     ---
#     tags:
#       - Detection
#     """
#     try:
#         if 'frame' not in request.files:
#             return jsonify({"error": "Кадр не передан"}), 400

#         frame_bytes = request.files['frame'].read()
#         nparr = np.frombuffer(frame_bytes, np.uint8)
#         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
#         if frame is None:
#             return jsonify({"error": "Неверное изображение"}), 400

#         h, w = frame.shape[:2]
#         clothing_region = None
#         zone_info = "default"

#         # ── ПОПЫТКА 1: найти человека через YOLO ──
#         try:
#             img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
#             yolo_results = model.predict(
#                 img_rgb, conf=0.30, iou=0.45, verbose=False,
#                 imgsz=640, max_det=10
#             )[0]

#             person_box = None
#             person_area = 0
#             for r in yolo_results.boxes:
#                 cls_id = int(r.cls[0])
#                 label = model.names[cls_id]
#                 if label in ('person', 'man', 'woman', 'boy', 'girl'):
#                     bbox = r.xyxy[0].cpu().numpy()
#                     area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
#                     if area > person_area:
#                         person_area = area
#                         person_box = bbox

#             if person_box is not None:
#                 px1, py1, px2, py2 = [int(v) for v in person_box]
#                 box_h = py2 - py1
#                 box_w = px2 - px1
#                 # Берём зону ТОРСА: от 20% до 60% высоты человека
#                 # Это плечи + грудь, без лица и ниже пояса
#                 torso_y1 = py1 + int(box_h * 0.20)
#                 torso_y2 = py1 + int(box_h * 0.60)
#                 # И зажимаем ширину — чуть уже плеч (избегаем фона по бокам)
#                 torso_x1 = px1 + int(box_w * 0.15)
#                 torso_x2 = px2 - int(box_w * 0.15)

#                 # Защита от выхода за границы
#                 torso_y1 = max(0, torso_y1)
#                 torso_y2 = min(h, torso_y2)
#                 torso_x1 = max(0, torso_x1)
#                 torso_x2 = min(w, torso_x2)

#                 if (torso_y2 - torso_y1) > 20 and (torso_x2 - torso_x1) > 20:
#                     clothing_region = frame[torso_y1:torso_y2, torso_x1:torso_x2]
#                     zone_info = f"торс человека ({torso_x2-torso_x1}x{torso_y2-torso_y1}px)"
#                     print(f"👤 Найден человек, анализирую торс: {zone_info}")
#         except Exception as e:
#             print(f"⚠️ YOLO для одежды не сработал: {e}")

#         # ── ПОПЫТКА 2: центральная зона ──
#         if clothing_region is None:
#             # Берём центральные 50% по ширине, 30-70% по высоте
#             y1, y2 = int(h * 0.30), int(h * 0.70)
#             x1, x2 = int(w * 0.25), int(w * 0.75)
#             clothing_region = frame[y1:y2, x1:x2]
#             zone_info = f"центр кадра ({x2-x1}x{y2-y1}px)"
#             print(f"📍 Человек не найден, анализирую {zone_info}")

#         # ── Удаляем пиксели кожи (HSV маска) ──
#         hsv = cv2.cvtColor(clothing_region, cv2.COLOR_BGR2HSV)
#         # Кожа: H 0-25 или 160-179, S 20-150, V 60-255
#         skin_mask1 = cv2.inRange(hsv,
#                                  np.array([0, 20, 60]),
#                                  np.array([25, 150, 255]))
#         skin_mask2 = cv2.inRange(hsv,
#                                  np.array([160, 20, 60]),
#                                  np.array([179, 150, 255]))
#         skin_mask = cv2.bitwise_or(skin_mask1, skin_mask2)
#         not_skin = cv2.bitwise_not(skin_mask)
#         # Считаем сколько пикселей НЕ кожи
#         non_skin_count = np.sum(not_skin > 0)
#         total_count = not_skin.size
#         skin_pct = (1 - non_skin_count / total_count) * 100
#         print(f"   Кожи в зоне: {skin_pct:.1f}%")

#         # Если в зоне > 40% кожи — анализируем как есть, иначе фильтруем
#         if skin_pct < 40 and non_skin_count > 100:
#             clothing_for_analysis = cv2.bitwise_and(
#                 clothing_region, clothing_region, mask=not_skin
#             )
#         else:
#             clothing_for_analysis = clothing_region

#         colors = color_analyzer.analyze_colors(clothing_for_analysis)
#         brightness = color_analyzer.get_brightness_level(clothing_region)

#         if not colors:
#             return jsonify({
#                 "status": "success",
#                 "colors": [],
#                 "message": "Цвет не определён. Подойдите ближе или улучшите освещение",
#                 "brightness": brightness,
#                 "zone": zone_info,
#             })

#         top_color = colors[0]['color']
#         if len(colors) >= 2:
#             message = f"Основной цвет: {top_color}, также {colors[1]['color']}"
#         else:
#             message = f"Цвет одежды: {top_color}"

#         print(f"👕 Результат: {message}")

#         return jsonify({
#             "status": "success",
#             "colors": colors,
#             "main_color": top_color,
#             "message": message,
#             "brightness": brightness,
#             "zone": zone_info,
#         })

#     except Exception as e:
#         print(f"❌ Ошибка определения цвета: {e}")
#         import traceback
#         traceback.print_exc()
#         return jsonify({"error": str(e)}), 500

# # ═══════════════════════════════════════════════════════════════════════
# # СОБСТВЕННАЯ НЕЙРОСЕТЬ — AUTOENCODER ДЛЯ ОБНАРУЖЕНИЯ АНОМАЛИЙ
# # Implicit Behavior Anomaly Detection
# # ═══════════════════════════════════════════════════════════════════════
# import torch
# import torch.nn as nn
# import torch.optim as optim
# import pickle

# # Список фич, которые отслеживаем
# TRACKED_FEATURES = [
#     'camera', 'navigation', 'face', 'clothing',
#     'subtitles', 'alerts', 'sos', 'notes',
# ]
# FEATURE_TO_INDEX = {f: i for i, f in enumerate(TRACKED_FEATURES)}
# N_FEATURES = len(TRACKED_FEATURES)

# # Размерность входного вектора: one-hot(feature) + hour(норм) + day_of_week(норм) + session(норм)
# INPUT_DIM = N_FEATURES + 3
# HIDDEN_DIM = 8
# BOTTLENECK_DIM = 3   # сжатие до 3 чисел — суть поведения
# MODELS_DIR = "anomaly_models"
# os.makedirs(MODELS_DIR, exist_ok=True)


# class BehaviorAutoencoder(nn.Module):
#     """
#     Автокодировщик для анализа поведения пользователя.
#     Учится восстанавливать "обычные" паттерны.
#     Если ошибка восстановления высокая → аномалия.
#     """
#     def __init__(self, input_dim=INPUT_DIM, hidden_dim=HIDDEN_DIM, bottleneck=BOTTLENECK_DIM):
#         super().__init__()
#         # Encoder сжимает поведение в маленький вектор
#         self.encoder = nn.Sequential(
#             nn.Linear(input_dim, hidden_dim),
#             nn.ReLU(),
#             nn.Linear(hidden_dim, bottleneck),
#             nn.ReLU(),
#         )
#         # Decoder восстанавливает обратно
#         self.decoder = nn.Sequential(
#             nn.Linear(bottleneck, hidden_dim),
#             nn.ReLU(),
#             nn.Linear(hidden_dim, input_dim),
#             nn.Sigmoid(),
#         )

#     def forward(self, x):
#         z = self.encoder(x)
#         return self.decoder(z)


# def action_to_vector(feature, hour, day_of_week, session_duration):
#     """Преобразует действие пользователя в вектор для нейросети"""
#     vec = np.zeros(INPUT_DIM, dtype=np.float32)
#     # One-hot для фичи
#     if feature in FEATURE_TO_INDEX:
#         vec[FEATURE_TO_INDEX[feature]] = 1.0
#     # Нормализованные временные признаки
#     vec[N_FEATURES] = hour / 23.0  # 0..1
#     vec[N_FEATURES + 1] = day_of_week / 6.0  # 0..1
#     vec[N_FEATURES + 2] = min(session_duration / 600.0, 1.0)  # до 10 мин
#     return vec


# def load_user_model(username):
#     """Загружает обученную модель и порог аномалии для пользователя"""
#     model_path = os.path.join(MODELS_DIR, f"{username}.pt")
#     meta_path = os.path.join(MODELS_DIR, f"{username}.meta")
#     if not os.path.exists(model_path) or not os.path.exists(meta_path):
#         return None, None
#     try:
#         model = BehaviorAutoencoder()
#         model.load_state_dict(torch.load(model_path))
#         model.eval()
#         with open(meta_path, 'rb') as f:
#             meta = pickle.load(f)
#         return model, meta
#     except Exception as e:
#         print(f"❌ Ошибка загрузки модели {username}: {e}")
#         return None, None


# def save_user_model(username, model, threshold, n_samples):
#     """Сохраняет модель и метаданные пользователя"""
#     model_path = os.path.join(MODELS_DIR, f"{username}.pt")
#     meta_path = os.path.join(MODELS_DIR, f"{username}.meta")
#     torch.save(model.state_dict(), model_path)
#     with open(meta_path, 'wb') as f:
#         pickle.dump({
#             'threshold': float(threshold),
#             'n_samples': int(n_samples),
#             'trained_at': datetime.now(TIMEZONE).isoformat(),
#         }, f)


# def get_user_actions(username, limit=500):
#     """Получить историю действий пользователя из БД"""
#     try:
#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             """SELECT feature, hour, day_of_week, session_duration
#                FROM user_actions
#                WHERE username = %s
#                ORDER BY created_at DESC
#                LIMIT %s""",
#             (username, limit)
#         )
#         rows = cur.fetchall()
#         cur.close()
#         conn.close()
#         return rows
#     except Exception as e:
#         print(f"❌ Ошибка получения действий: {e}")
#         return []


# def train_anomaly_model(username, epochs=50):
#     """
#     Обучает автокодировщик на действиях пользователя.
#     Возвращает (success, message, threshold).
#     """
#     actions = get_user_actions(username, limit=500)

#     if len(actions) < 10:
#         return False, f"Недостаточно данных: {len(actions)}/10", None

#     # Подготовка данных
#     X = np.array([action_to_vector(*a) for a in actions], dtype=np.float32)
#     X_tensor = torch.from_numpy(X)

#     # Создаём и обучаем модель
#     model = BehaviorAutoencoder()
#     optimizer = optim.Adam(model.parameters(), lr=0.01)
#     criterion = nn.MSELoss()

#     print(f"🧠 Обучение модели для {username} ({len(actions)} действий)...")
#     model.train()
#     for epoch in range(epochs):
#         optimizer.zero_grad()
#         output = model(X_tensor)
#         loss = criterion(output, X_tensor)
#         loss.backward()
#         optimizer.step()
#         if (epoch + 1) % 10 == 0:
#             print(f"   Epoch {epoch+1}/{epochs}, loss={loss.item():.4f}")

#     # Считаем ошибки восстановления для каждой записи
#     model.eval()
#     with torch.no_grad():
#         reconstructed = model(X_tensor)
#         errors = ((X_tensor - reconstructed) ** 2).mean(dim=1).numpy()

#     # Порог = среднее + 2*стандартное отклонение
#     threshold = float(errors.mean() + 2 * errors.std())

#     save_user_model(username, model, threshold, len(actions))
#     print(f"✅ Модель обучена. Threshold: {threshold:.4f}, samples: {len(actions)}")

#     return True, f"Модель обучена на {len(actions)} действиях", threshold


# # ─── ЭНДПОИНТЫ ────────────────────────────────────────────────────────

# @app.route('/log_action', methods=['POST'])
# def log_action():
#     """
#     Логирует действие пользователя для обучения нейросети
#     ---
#     tags:
#       - Anomaly
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         feature = request.form.get('feature', '').strip()
#         session_duration = int(request.form.get('session_duration', 0))

#         if not username or not feature:
#             return jsonify({"error": "Необходимо username и feature"}), 400

#         if feature not in TRACKED_FEATURES:
#             return jsonify({"error": f"Неизвестная фича: {feature}"}), 400

#         now = datetime.now(TIMEZONE)

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             """INSERT INTO user_actions 
#                (username, feature, hour, day_of_week, session_duration)
#                VALUES (%s, %s, %s, %s, %s)""",
#             (username, feature, now.hour, now.weekday(), session_duration)
#         )
#         conn.commit()
#         cur.close()
#         conn.close()

#         return jsonify({"status": "success"})
#     except Exception as e:
#         print(f"❌ Ошибка log_action: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/check_anomaly', methods=['POST'])
# def check_anomaly():
#     """
#     Проверяет, является ли действие аномальным.
#     Если да — сохраняет в anomaly_log.
#     ---
#     tags:
#       - Anomaly
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         feature = request.form.get('feature', '').strip()
#         session_duration = int(request.form.get('session_duration', 0))

#         if not username or not feature:
#             return jsonify({"error": "Необходимо username и feature"}), 400

#         model, meta = load_user_model(username)
#         if model is None:
#             return jsonify({
#                 "status": "no_model",
#                 "message": "Модель ещё не обучена. Накапливайте данные."
#             })

#         now = datetime.now(TIMEZONE)
#         vec = action_to_vector(feature, now.hour, now.weekday(), session_duration)
#         x = torch.from_numpy(vec).unsqueeze(0)

#         with torch.no_grad():
#             reconstructed = model(x)
#             error = ((x - reconstructed) ** 2).mean().item()

#         threshold = meta['threshold']
#         is_anomaly = error > threshold
#         anomaly_score = error / threshold if threshold > 0 else 0

#         # ── Сохраняем аномалию в БД ────────────────────────────────
#         if is_anomaly:
#             try:
#                 conn = get_db_connection()
#                 cur = conn.cursor()
#                 cur.execute(
#                     """INSERT INTO anomaly_log
#                        (username, feature, session_duration, error, threshold, anomaly_score)
#                        VALUES (%s, %s, %s, %s, %s, %s)""",
#                     (username, feature, session_duration,
#                      float(error), float(threshold), float(anomaly_score))
#                 )
#                 conn.commit()
#                 cur.close()
#                 conn.close()
#                 print(f"💾 Аномалия сохранена в БД: {username}/{feature}")
#             except Exception as e:
#                 print(f"⚠️ Не удалось сохранить аномалию: {e}")

#         print(f"🔍 Аномалия для {username}: error={error:.4f}, "
#               f"threshold={threshold:.4f}, anomaly={is_anomaly}")

#         return jsonify({
#             "status": "success",
#             "is_anomaly": bool(is_anomaly),
#             "error": float(error),
#             "threshold": float(threshold),
#             "anomaly_score": float(anomaly_score),
#             "n_samples": meta.get('n_samples', 0),
#             "message": "Аномальное поведение обнаружено" if is_anomaly 
#                        else "Поведение в норме",
#         })
#     except Exception as e:
#         print(f"❌ Ошибка check_anomaly: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/train_anomaly_model', methods=['POST'])
# def train_anomaly_model_endpoint():
#     """
#     Обучить/переобучить модель аномалий для пользователя
#     ---
#     tags:
#       - Anomaly
#     """
#     try:
#         username = request.form.get('username', '').strip()
#         if not username:
#             return jsonify({"error": "Необходимо username"}), 400

#         success, message, threshold = train_anomaly_model(username)
#         if not success:
#             return jsonify({"status": "fail", "message": message})

#         return jsonify({
#             "status": "success",
#             "message": message,
#             "threshold": threshold,
#         })
#     except Exception as e:
#         print(f"❌ Ошибка обучения: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/get_anomaly_history', methods=['GET'])
# def get_anomaly_history():
#     """
#     История обнаруженных аномалий поведения пользователя
#     ---
#     tags:
#       - Anomaly
#     """
#     try:
#         username = request.args.get('username', '').strip()
#         if not username:
#             return jsonify({"error": "Необходим username"}), 400

#         limit = int(request.args.get('limit', 50))

#         conn = get_db_connection()
#         cur = conn.cursor()
#         cur.execute(
#             """SELECT id, feature, session_duration, error, threshold,
#                       anomaly_score, detected_at
#                FROM anomaly_log
#                WHERE username = %s
#                ORDER BY detected_at DESC
#                LIMIT %s""",
#             (username, limit)
#         )

#         anomalies = []
#         for row in cur.fetchall():
#             anomalies.append({
#                 "id": row[0],
#                 "feature": row[1],
#                 "session_duration": row[2],
#                 "error": float(row[3]),
#                 "threshold": float(row[4]),
#                 "anomaly_score": float(row[5]),
#                 "detected_at": row[6].strftime("%Y-%m-%d %H:%M:%S"),
#             })

#         cur.close()
#         conn.close()

#         return jsonify({
#             "status": "success",
#             "anomalies": anomalies,
#             "count": len(anomalies),
#         })
#     except Exception as e:
#         print(f"❌ Ошибка get_anomaly_history: {e}")
#         return jsonify({"error": str(e)}), 500


# @app.route('/get_user_stats', methods=['GET'])
# def get_user_stats():
#     """
#     Статистика использования приложения
#     ---
#     tags:
#       - Anomaly
#     """
#     try:
#         username = request.args.get('username', '').strip()
#         if not username:
#             return jsonify({"error": "Необходимо username"}), 400

#         conn = get_db_connection()
#         cur = conn.cursor()

#         # Общее количество действий
#         cur.execute(
#             "SELECT COUNT(*) FROM user_actions WHERE username = %s",
#             (username,)
#         )
#         total = cur.fetchone()[0]

#         # Топ фичи
#         cur.execute(
#             """SELECT feature, COUNT(*) as cnt
#                FROM user_actions
#                WHERE username = %s
#                GROUP BY feature
#                ORDER BY cnt DESC
#                LIMIT 5""",
#             (username,)
#         )
#         top_features = [{"feature": r[0], "count": r[1]} for r in cur.fetchall()]

#         # Действия за последнюю неделю
#         cur.execute(
#             """SELECT COUNT(*) FROM user_actions
#                WHERE username = %s
#                AND created_at > NOW() - INTERVAL '7 days'""",
#             (username,)
#         )
#         last_week = cur.fetchone()[0]

#         cur.close()
#         conn.close()

#         # Информация о модели
#         _, meta = load_user_model(username)
#         model_info = None
#         if meta:
#             model_info = {
#                 "trained_at": meta.get('trained_at'),
#                 "n_samples": meta.get('n_samples'),
#                 "threshold": meta.get('threshold'),
#             }

#         return jsonify({
#             "status": "success",
#             "total_actions": total,
#             "last_week_actions": last_week,
#             "top_features": top_features,
#             "model_info": model_info,
#             "ready_to_train": total >= 10,
#         })
#     except Exception as e:
#         return jsonify({"error": str(e)}), 500


# print("✅ Модуль обнаружения аномалий поведения готов")

# if __name__ == '__main__':
#     print("\n" + "=" * 70)
#     print("🚀 BLIND ASSISTANT SERVER v20")
#     print("=" * 70)
#     print("✅ Timezone = UTC+5 (Казахстан)")
#     print("✅ YOLO детекция 600+ объектов")
#     print("✅ Whisper субтитры")
#     print("✅ YAMNet звуковые алерты (521 класс)")
#     print("✅ OCR (EasyOCR)")
#     print("✅ Распознавание лиц (Facenet)")
#     print("✅ Голосовая регистрация (таблица users)")
#     print("✅ Текстовая регистрация (таблица text_users)")
#     print(f"✅ Swagger UI: http://localhost:5000/docs/")
#     print("=" * 70)
#     app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False, threaded=True)




# ═══════════════════════════════════════════════════════════════════════
# ИМПОРТЫ
# ═══════════════════════════════════════════════════════════════════════
import base64
import os
import csv
import hashlib
import json as json_lib
import pickle
import re
import shutil
import uuid
import wave
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import cv2
import numpy as np
import psycopg2
from flask import Flask, jsonify, request
from flasgger import Swagger
from gtts import gTTS
from langdetect import detect
from pydub import AudioSegment

import torch
import torch.nn as nn
import torch.optim as optim
import torchaudio
import torchaudio.transforms as T

from ultralytics import YOLO
from faster_whisper import WhisperModel
import tensorflow_hub as hub
import easyocr
from deepface import DeepFace


# ═══════════════════════════════════════════════════════════════════════
# КОНФИГУРАЦИЯ
# ═══════════════════════════════════════════════════════════════════════
TIMEZONE = ZoneInfo("Asia/Almaty")

DB_NAME = "blind_app"
DB_USER = "postgres"
DB_PASSWORD = "12345"
DB_HOST = os.environ.get("DB_HOST", "localhost")

PASSWORD_SALT = "blind_assistant_salt_2026"
TEXT_USER_ID_OFFSET = 1_000_000

# Камера и распознавание объектов
FOCAL_LENGTH_PIXELS = 1300          # калибровка камеры (см. estimate_distance)
YOLO_MODEL_PATH = 'yolov5x-oiv7-fixed.pt'
YOLO_CONF = 0.25
YOLO_IOU = 0.45
YOLO_IMGSZ = 640
YOLO_MAX_DET = 100

# Распознавание лиц
FACES_DIR = "registered_faces"
FACE_MODEL = "Facenet"
FACE_METRIC = "cosine"
FACE_THRESHOLD = 0.50
FACE_DETECTOR = "mtcnn"

# Аномалии поведения
MODELS_DIR = "anomaly_models"
TRACKED_FEATURES = [
    'camera', 'navigation', 'face', 'clothing',
    'subtitles', 'alerts', 'sos', 'notes',
]
FEATURE_TO_INDEX = {f: i for i, f in enumerate(TRACKED_FEATURES)}
N_FEATURES = len(TRACKED_FEATURES)
INPUT_DIM = N_FEATURES + 3
HIDDEN_DIM = 8
BOTTLENECK_DIM = 3

# Звук
SOUND_CHUNK_MIN_SECONDS = 0.5
SOUND_ENERGY_THRESHOLD = 0.005
SOUND_SCORE_THRESHOLD = 0.15

os.makedirs(FACES_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)


# ═══════════════════════════════════════════════════════════════════════
# FLASK
# ═══════════════════════════════════════════════════════════════════════
app = Flask(__name__)

swagger_config = {
    "headers": [],
    "specs": [{
        "endpoint": "apispec",
        "route": "/apispec.json",
        "rule_filter": lambda rule: True,
        "model_filter": lambda tag: True,
    }],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs/",
}

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "Blind Assistant API",
        "description": "Backend для помощника незрячих и слабослышащих людей.",
        "version": "21.0.0",
    },
    "basePath": "/",
    "schemes": ["http"],
    "consumes": ["multipart/form-data", "application/json"],
    "produces": ["application/json"],
    "tags": [
        {"name": "General"}, {"name": "Auth"}, {"name": "Detection"},
        {"name": "Commands"}, {"name": "Notes"}, {"name": "Time"},
        {"name": "Sound"}, {"name": "Faces"}, {"name": "Anomaly"},
    ],
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)


@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response


# ═══════════════════════════════════════════════════════════════════════
# УТИЛИТЫ
# ═══════════════════════════════════════════════════════════════════════
def hash_password(password):
    """SHA-256 хеш пароля с солью."""
    return hashlib.sha256(f"{PASSWORD_SALT}{password}".encode()).hexdigest()


def safe_remove(*paths):
    """Безопасное удаление одного или нескольких файлов."""
    for p in paths:
        if p and os.path.exists(p):
            try:
                os.remove(p)
            except Exception:
                pass


def error_response(message, code=400):
    return jsonify({"error": message}), code


def success_response(**kwargs):
    return jsonify({"status": "success", **kwargs})


# ═══════════════════════════════════════════════════════════════════════
# БАЗА ДАННЫХ
# ═══════════════════════════════════════════════════════════════════════
def get_db_connection():
    return psycopg2.connect(
        dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
    )


def get_user_id_by_username(username):
    """Ищет user_id в users (голосовые) или text_users (+смещение)."""
    if not username:
        return None
    try:
        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        if row:
            cur.close()
            conn.close()
            return row[0]

        cur.execute("SELECT id FROM text_users WHERE username = %s", (username,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        return (row[0] + TEXT_USER_ID_OFFSET) if row else None
    except Exception as e:
        print(f"❌ Ошибка получения user_id: {e}")
        return None


def save_obstacles_to_db(obstacles, username=None):
    if not obstacles:
        return False
    try:
        user_id = get_user_id_by_username(username) if username else None
        conn = get_db_connection()
        cur = conn.cursor()
        for obs in obstacles:
            cur.execute(
                """INSERT INTO obstacles (label, confidence, bbox, distance, user_id, detected_at)
                   VALUES (%s, %s, %s, %s, %s, NOW())""",
                (
                    obs.get('label', 'unknown'),
                    obs.get('confidence', 0.0),
                    str(obs.get('bbox', [])),
                    obs.get('distance_m'),
                    user_id,
                )
            )
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ Сохранено {len(obstacles)} препятствий в БД")
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения препятствий: {e}")
        return False


# ═══════════════════════════════════════════════════════════════════════
# СЕРВИС ВРЕМЕНИ
# ═══════════════════════════════════════════════════════════════════════
def _word_for_count(n, forms):
    """forms = (1, 2-4, 5+) — для правильных склонений."""
    n = abs(n) % 100
    if 11 <= n <= 19:
        return forms[2]
    last = n % 10
    if last == 1:
        return forms[0]
    if 2 <= last <= 4:
        return forms[1]
    return forms[2]


class TimeService:
    HOURS_FORMS = ("час", "часа", "часов")
    MINUTES_FORMS = ("минута", "минуты", "минут")

    def get_current_time(self):
        now = datetime.now(TIMEZONE)
        hours, minutes = now.hour, now.minute

        hour_word = _word_for_count(hours, self.HOURS_FORMS)
        if minutes == 0:
            time_str = f"Сейчас ровно {hours} {hour_word}"
        else:
            min_word = _word_for_count(minutes, self.MINUTES_FORMS)
            time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"

        return {'time': time_str, 'hour': hours, 'minute': minutes}


time_service = TimeService()


# ═══════════════════════════════════════════════════════════════════════
# ПАРСЕР ЕСТЕСТВЕННОГО ВРЕМЕНИ
# ═══════════════════════════════════════════════════════════════════════
class NaturalTimeParser:
    WORD_TO_NUM = {
        'один': 1, 'одного': 1, 'одну': 1,
        'два': 2, 'двух': 2, 'двенадцать': 12,
        'три': 3, 'трёх': 3, 'трех': 3,
        'четыре': 4, 'четырёх': 4, 'четырех': 4,
        'пять': 5, 'пяти': 5, 'шесть': 6, 'шести': 6,
        'семь': 7, 'семи': 7, 'восемь': 8, 'восьми': 8,
        'девять': 9, 'девяти': 9, 'десять': 10, 'десяти': 10,
        'одиннадцать': 11, 'одиннадцати': 11,
        'полдень': 12, 'полночь': 0,
        'тринадцать': 13, 'четырнадцать': 14,
        'пятнадцать': 15, 'шестнадцать': 16,
        'семнадцать': 17, 'восемнадцать': 18,
        'девятнадцать': 19, 'двадцать': 20, 'двадцати': 20,
    }

    DAYS_OF_WEEK = {
        'понедельник': 0, 'вторник': 1, 'среду': 2, 'среда': 2,
        'четверг': 3, 'пятницу': 4, 'пятница': 4,
        'субботу': 5, 'суббота': 5, 'воскресенье': 6,
    }

    EVENING_WORDS = ('вечер', 'ночи', 'ночь')
    DAY_WORDS = ('дня', 'после обеда', 'полудня')

    def parse(self, text):
        if not text:
            return None

        text = text.lower().strip()
        now = datetime.now(TIMEZONE)

        # ── «через N минут/часов» ──
        m = re.search(r'через\s+(\d+)\s*(минут|час)', text)
        if m:
            amount, unit = int(m.group(1)), m.group(2)
            delta = timedelta(hours=amount) if 'час' in unit else timedelta(minutes=amount)
            return now + delta

        # ── «через час/минуту/полчаса» ──
        m = re.search(r'через\s+(час|минуту|полчаса)', text)
        if m:
            unit = m.group(1)
            if unit == 'час':
                return now + timedelta(hours=1)
            if unit == 'полчаса':
                return now + timedelta(minutes=30)
            return now + timedelta(minutes=1)

        # ── Дата (сегодня/завтра/послезавтра/день недели) ──
        result_date = now.date()
        if 'послезавтра' in text:
            result_date = (now + timedelta(days=2)).date()
        elif 'завтра' in text:
            result_date = (now + timedelta(days=1)).date()
        else:
            for day_name, day_num in self.DAYS_OF_WEEK.items():
                if day_name in text:
                    days_ahead = (day_num - now.weekday()) % 7 or 7
                    result_date = (now + timedelta(days=days_ahead)).date()
                    break

        # ── Время ──
        result_hour, result_minute = None, 0
        m = re.search(r'\b(\d{1,2})[:\s\.](\d{2})\b', text)
        if m:
            result_hour, result_minute = int(m.group(1)), int(m.group(2))
        else:
            m = re.search(r'\bв\s+(\d{1,2})\b', text)
            if m:
                result_hour = int(m.group(1))
            else:
                for word, num in self.WORD_TO_NUM.items():
                    if re.search(r'\b' + word + r'\b', text):
                        result_hour = num
                        break

        if result_hour is None:
            return None

        # Утро / вечер коррекция
        if result_hour < 12:
            if any(w in text for w in self.EVENING_WORDS) and result_hour < 8:
                result_hour += 12
            elif any(w in text for w in self.DAY_WORDS):
                result_hour += 12

        try:
            result_dt = datetime(
                result_date.year, result_date.month, result_date.day,
                result_hour, result_minute, 0, tzinfo=TIMEZONE,
            )
            if result_dt <= now and result_date == now.date():
                result_dt += timedelta(days=1)
            return result_dt
        except ValueError:
            return None


natural_time_parser = NaturalTimeParser()


# ═══════════════════════════════════════════════════════════════════════
# АНАЛИЗ ЦВЕТОВ
# ═══════════════════════════════════════════════════════════════════════
class ColorAnalyzer:
    CHROMATIC_RANGES = {
        'красный_1':  ([0, 60, 50],     [10, 255, 255]),
        'красный_2':  ([170, 60, 50],   [179, 255, 255]),
        'оранжевый':  ([10, 60, 80],    [22, 255, 255]),
        'желтый':     ([22, 60, 80],    [35, 255, 255]),
        'зеленый':    ([35, 40, 30],    [85, 255, 255]),
        'голубой':    ([85, 40, 80],    [100, 255, 255]),
        'синий':      ([100, 50, 30],   [130, 255, 255]),
        'фиолетовый': ([130, 40, 30],   [160, 255, 255]),
        'розовый':    ([160, 50, 100],  [175, 200, 255]),
    }
    ACHROMATIC_RANGES = {
        'белый':  ([0, 0, 200],  [179, 40, 255]),
        'серый':  ([0, 0, 70],   [179, 30, 200]),
        'черный': ([0, 0, 0],    [179, 255, 60]),
    }
    CHROMATIC_NAMES = [
        'красный', 'оранжевый', 'желтый', 'зеленый',
        'голубой', 'синий', 'фиолетовый', 'розовый',
    ]
    ACHROMATIC_NAMES = ['белый', 'серый', 'черный']

    def _percent_for_range(self, hsv, lo, hi, total):
        mask = cv2.inRange(hsv, np.array(lo), np.array(hi))
        return (np.sum(mask > 0) / total) * 100

    def analyze_colors(self, frame):
        try:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            total = hsv.shape[0] * hsv.shape[1]
            percents = {}

            for name, (lo, hi) in self.CHROMATIC_RANGES.items():
                percents[name] = self._percent_for_range(hsv, lo, hi, total)
            percents['красный'] = percents.pop('красный_1', 0) + percents.pop('красный_2', 0)

            for name, (lo, hi) in self.ACHROMATIC_RANGES.items():
                percents[name] = self._percent_for_range(hsv, lo, hi, total)

            chromatic = sorted(
                [(n, percents[n]) for n in self.CHROMATIC_NAMES if percents.get(n, 0) >= 8],
                key=lambda x: x[1], reverse=True,
            )
            achromatic = sorted(
                [(n, percents[n]) for n in self.ACHROMATIC_NAMES if percents.get(n, 0) >= 15],
                key=lambda x: x[1], reverse=True,
            )

            top_c = chromatic[0] if chromatic else None
            top_a = achromatic[0] if achromatic else None

            if top_c and top_c[1] >= 12:
                result = chromatic[:2] + achromatic[:1]
            elif top_c and top_c[1] >= 8:
                if top_a and top_a[1] > top_c[1] * 2:
                    result = achromatic[:1] + chromatic[:2]
                else:
                    result = chromatic[:2] + achromatic[:1]
            else:
                result = achromatic[:2]

            detected = [
                {'color': n, 'percentage': round(p, 1)}
                for n, p in result if p > 0
            ]

            print("🎨 Распределение цветов:")
            for name in self.CHROMATIC_NAMES + self.ACHROMATIC_NAMES:
                v = percents.get(name, 0)
                if v > 3:
                    print(f"     {name}: {v:.1f}%")
            print(f"   Выбрано: {[c['color'] for c in detected[:3]]}")
            return detected[:3]

        except Exception as e:
            print(f"❌ Ошибка анализа цвета: {e}")
            return []

    def get_brightness_level(self, frame):
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            b = np.mean(gray)
            if b < 50:
                return "очень темно"
            if b < 100:
                return "темно"
            if b < 150:
                return "нормальное освещение"
            if b < 200:
                return "светло"
            return "очень светло"
        except Exception:
            return "не определено"


color_analyzer = ColorAnalyzer()


# ═══════════════════════════════════════════════════════════════════════
# OBJECT DETECTION — словари и перевод
# ═══════════════════════════════════════════════════════════════════════
OBJECT_HEIGHTS = {
    # Люди и животные
    'person': 1.70, 'man': 1.75, 'woman': 1.65, 'boy': 1.40, 'girl': 1.40,
    'human face': 0.22, 'human head': 0.22, 'human hand': 0.18,
    'human foot': 0.25, 'human ear': 0.06, 'human nose': 0.05,
    'human mouth': 0.05, 'human eye': 0.03,
    'dog': 0.50, 'cat': 0.30, 'horse': 1.60, 'cow': 1.50, 'sheep': 0.90,
    'bird': 0.20, 'rabbit': 0.25, 'mouse': 0.05, 'fish': 0.30,
    'butterfly': 0.05, 'bee': 0.02, 'spider': 0.03, 'chicken': 0.40,

    # Транспорт
    'car': 1.50, 'bicycle': 1.05, 'motorcycle': 1.20, 'bus': 3.20,
    'truck': 3.00, 'van': 2.20, 'taxi': 1.50, 'ambulance': 2.30,
    'fire truck': 3.20, 'police car': 1.50, 'airplane': 4.00,
    'helicopter': 3.50, 'boat': 1.50, 'ship': 10.0, 'train': 4.0,

    # Дорожные объекты
    'traffic light': 3.50, 'stop sign': 1.90, 'parking meter': 1.20,
    'street light': 4.50, 'traffic sign': 2.00, 'fire hydrant': 0.75,
    'wheel': 0.65, 'tire': 0.65,

    # Мебель
    'chair': 0.90, 'table': 0.75, 'dining table': 0.75,
    'kitchen & dining room table': 0.75, 'coffee table': 0.45,
    'desk': 0.75, 'couch': 0.85, 'sofa': 0.85, 'sofa bed': 0.85,
    'bed': 0.55, 'infant bed': 0.90, 'bench': 0.85,
    'cabinet': 1.80, 'cabinetry': 1.80, 'shelf': 1.80,
    'bookcase': 1.80, 'closet': 2.00, 'cupboard': 1.80,
    'wardrobe': 2.00, 'chest of drawers': 1.10, 'drawer': 0.20,
    'nightstand': 0.55, 'stool': 0.70, 'pillow': 0.30,
    'door': 2.05, 'window': 1.20, 'stairs': 1.50, 'ladder': 1.80,

    # Кухня и посуда
    'bottle': 0.25, 'cup': 0.10, 'coffee cup': 0.10,
    'mug': 0.11, 'wine glass': 0.20, 'glass': 0.12,
    'bowl': 0.07, 'plate': 0.025, 'fork': 0.20, 'knife': 0.22,
    'spoon': 0.18, 'pitcher': 0.25, 'jug': 0.25,
    'teapot': 0.18, 'kettle': 0.25, 'frying pan': 0.05,
    'wok': 0.10, 'saucer': 0.02, 'serving tray': 0.03,
    'microwave': 0.30, 'microwave oven': 0.30,
    'oven': 0.85, 'gas stove': 0.20, 'toaster': 0.20,
    'sink': 0.25, 'refrigerator': 1.80, 'dishwasher': 0.85,
    'blender': 0.40, 'coffeemaker': 0.40, 'mixer': 0.40,
    'food processor': 0.40, 'slow cooker': 0.30,

    # Еда
    'apple': 0.08, 'banana': 0.18, 'orange': 0.08, 'lemon': 0.07,
    'strawberry': 0.04, 'grape': 0.02, 'watermelon': 0.25, 'pear': 0.10,
    'pineapple': 0.30, 'carrot': 0.20, 'tomato': 0.08, 'potato': 0.08,
    'bread': 0.10, 'sandwich': 0.06, 'pizza': 0.04, 'hot dog': 0.05,
    'hamburger': 0.08, 'cake': 0.10, 'cookie': 0.02, 'donut': 0.04,
    'ice cream': 0.10, 'pasta': 0.05, 'rice': 0.05,
    'pretzel': 0.10, 'pancake': 0.02, 'waffle': 0.02,
    'candy': 0.02, 'salad': 0.07,

    # Электроника
    'tv': 0.50, 'television': 0.50, 'laptop': 0.25, 'computer monitor': 0.40,
    'computer keyboard': 0.03, 'computer mouse': 0.04, 'keyboard': 0.03,
    'remote control': 0.18, 'remote': 0.18,
    'cell phone': 0.15, 'telephone': 0.20, 'mobile phone': 0.15,
    'clock': 0.25, 'alarm clock': 0.10, 'wall clock': 0.30,
    'camera': 0.12, 'video camera': 0.12,
    'microphone': 0.15, 'headphones': 0.18,
    'printer': 0.30, 'scanner': 0.08, 'tablet computer': 0.25,
    'speaker': 0.25, 'loudspeaker': 0.35,

    # Сумки и одежда
    'backpack': 0.45, 'handbag': 0.30, 'briefcase': 0.30,
    'suitcase': 0.55, 'luggage and bags': 0.55,
    'umbrella': 0.90, 'tie': 0.50, 'necktie': 0.50,
    'hat': 0.18, 'cap': 0.15, 'cowboy hat': 0.20, 'fedora': 0.20,
    'sun hat': 0.18, 'glasses': 0.05, 'sunglasses': 0.05,
    'shoe': 0.12, 'high heels': 0.12, 'boot': 0.30, 'sandal': 0.10,
    'belt': 0.04, 'jacket': 0.70, 'coat': 0.90, 'shirt': 0.70,
    'jeans': 1.00, 'dress': 1.00, 'skirt': 0.55, 'shorts': 0.40,
    'glove': 0.25, 'mitten': 0.25, 'sock': 0.20, 'scarf': 0.30,
    'sports uniform': 0.70, 'swimwear': 0.35,

    # Спорт
    'ball': 0.20, 'football': 0.22, 'basketball': 0.24, 'volleyball': 0.21,
    'tennis ball': 0.07, 'cricket ball': 0.07, 'rugby ball': 0.28,
    'tennis racket': 0.68, 'baseball bat': 0.85,
    'baseball glove': 0.30, 'skateboard': 0.20, 'surfboard': 1.80,
    'ski': 1.70, 'snowboard': 1.50,
    'racket': 0.68, 'golf ball': 0.04, 'golf cart': 1.20,

    # Растения и природа
    'tree': 5.0, 'palm tree': 8.0, 'christmas tree': 2.0, 'maple': 5.0,
    'flower': 0.30, 'plant': 0.40, 'houseplant': 0.50, 'grass': 0.20,
    'rose': 0.30, 'mushroom': 0.10, 'fountain': 1.20, 'flowerpot': 0.25,

    # Здания
    'building': 10.0, 'house': 7.0, 'skyscraper': 50.0,
    'tower': 20.0, 'bridge': 8.0, 'castle': 15.0, 'lighthouse': 20.0,

    # Канцелярия
    'book': 0.22, 'pen': 0.14, 'pencil': 0.16, 'pencil case': 0.20,
    'pencil sharpener': 0.04, 'eraser': 0.02, 'ruler': 0.30,
    'scissors': 0.18, 'stapler': 0.06, 'paper towel': 0.25,
    'envelope': 0.16, 'calculator': 0.15,

    # Инструменты
    'key': 0.05, 'lock': 0.07, 'hammer': 0.30, 'screwdriver': 0.20,
    'wrench': 0.20, 'toolbox': 0.30, 'tool': 0.20, 'axe': 0.70,
    'chainsaw': 0.40, 'drill': 0.25,

    # Контейнеры
    'trash can': 0.55, 'waste container': 0.55, 'bin': 0.55,
    'box': 0.30, 'bag': 0.40, 'basket': 0.30, 'picnic basket': 0.25,
    'storage box': 0.30, 'tin can': 0.12, 'food storage container': 0.15,

    # Декор и быт
    'blanket': 0.05, 'towel': 0.60, 'candle': 0.20, 'lamp': 0.45,
    'lantern': 0.30, 'lighting': 0.40, 'chandelier': 0.50,
    'light bulb': 0.10, 'mirror': 0.80, 'picture frame': 0.30,
    'poster': 0.60, 'vase': 0.30, 'curtain': 1.80, 'rug': 0.02,
    'carpet': 0.02, 'ceiling fan': 0.30, 'fireplace': 1.20,

    # Игрушки
    'toy': 0.20, 'kite': 0.50, 'fireworks': 0.30, 'balloon': 0.30,
    'doll': 0.30, 'teddy bear': 0.25, 'flying disc': 0.03,

    # Прочее
    'fan': 0.35, 'heater': 0.50, 'piano': 1.00, 'guitar': 1.00,
    'violin': 0.60, 'drum': 0.50, 'saxophone': 0.70,
    'syringe': 0.10, 'first aid': 0.20, 'bandage': 0.05,
    'plumbing fixture': 0.50, 'tap': 0.20, 'toilet': 0.40,
    'bathtub': 0.55, 'shower': 1.90, 'jacuzzi': 0.60,
}

OBJECT_TRANSLATIONS = {
    # Люди и животные
    'person': 'человек', 'man': 'мужчина', 'woman': 'женщина',
    'boy': 'мальчик', 'girl': 'девочка',
    'human face': 'лицо человека', 'human hand': 'рука',
    'human foot': 'нога', 'human ear': 'ухо', 'human nose': 'нос',
    'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
    'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь',
    'cow': 'корова', 'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь',
    'zebra': 'зебра', 'giraffe': 'жираф', 'rabbit': 'кролик',
    'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
    'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук',
    'fish': 'рыба', 'chicken': 'курица',
    'animal': 'животное', 'mammal': 'животное', 'invertebrate': 'насекомое',

    # Транспорт
    'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл',
    'bus': 'автобус', 'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси',
    'ambulance': 'скорая помощь', 'fire truck': 'пожарная машина',
    'police car': 'полицейская машина', 'airplane': 'самолет',
    'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
    'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина',
    'vehicle registration plate': 'номерной знак',
    'land vehicle': 'транспорт', 'vehicle': 'транспорт',
    'auto part': 'деталь авто', 'segway': 'сегвей',

    # Дорожные
    'traffic light': 'светофор', 'stop sign': 'знак стоп',
    'parking meter': 'парковочный счетчик', 'street light': 'уличный фонарь',
    'traffic sign': 'дорожный знак', 'fire hydrant': 'пожарный гидрант',

    # Мебель
    'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
    'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
    'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
    'dining table': 'обеденный стол',
    'kitchen & dining room table': 'обеденный стол',
    'coffee table': 'журнальный стол', 'infant bed': 'детская кроватка',
    'sofa bed': 'диван-кровать', 'cabinetry': 'шкафы', 'closet': 'шкаф',
    'cupboard': 'буфет', 'wardrobe': 'гардероб',
    'chest of drawers': 'комод', 'drawer': 'ящик',
    'nightstand': 'тумбочка', 'stool': 'табурет', 'bookcase': 'книжный шкаф',
    'furniture': 'мебель',

    # Кухня
    'bottle': 'бутылка', 'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка',
    'fork': 'вилка', 'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан',
    'wine glass': 'бокал', 'mug': 'кружка', 'pitcher': 'кувшин',
    'microwave': 'микроволновка', 'oven': 'духовка', 'toaster': 'тостер',
    'sink': 'раковина', 'refrigerator': 'холодильник',
    'blender': 'блендер', 'kettle': 'чайник',
    'coffee cup': 'кофейная чашка', 'jug': 'кувшин',
    'teapot': 'чайник для заварки', 'frying pan': 'сковорода', 'wok': 'вок',
    'saucer': 'блюдце', 'serving tray': 'поднос',
    'microwave oven': 'микроволновка', 'gas stove': 'газовая плита',
    'dishwasher': 'посудомойка', 'coffeemaker': 'кофеварка',
    'mixer': 'миксер', 'food processor': 'кухонный комбайн',
    'slow cooker': 'мультиварка', 'tin can': 'банка',
    'food storage container': 'контейнер для еды',
    'kitchenware': 'кухонная утварь', 'kitchen appliance': 'кухонная техника',
    'tableware': 'посуда',

    # Еда
    'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин',
    'lemon': 'лимон', 'strawberry': 'клубника', 'grape': 'виноград',
    'watermelon': 'арбуз', 'pear': 'груша', 'pineapple': 'ананас',
    'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
    'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца',
    'hot dog': 'хот-дог', 'hamburger': 'гамбургер', 'cake': 'торт',
    'cookie': 'печенье', 'donut': 'пончик', 'ice cream': 'мороженое',
    'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино', 'beer': 'пиво',
    'juice': 'сок', 'milk': 'молоко',
    'pasta': 'паста', 'rice': 'рис', 'pretzel': 'крендель',
    'pancake': 'блин', 'waffle': 'вафля', 'candy': 'конфета',
    'salad': 'салат', 'guacamole': 'гуакамоле', 'taco': 'тако',
    'burrito': 'буррито', 'french fries': 'картофель фри',
    'baked goods': 'выпечка', 'dessert': 'десерт', 'fast food': 'фастфуд',
    'food': 'еда', 'drink': 'напиток', 'fruit': 'фрукт', 'vegetable': 'овощ',

    # Электроника
    'tv': 'телевизор', 'television': 'телевизор', 'laptop': 'ноутбук',
    'computer': 'компьютер', 'keyboard': 'клавиатура', 'remote': 'пульт',
    'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
    'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
    'computer monitor': 'монитор', 'computer keyboard': 'клавиатура',
    'computer mouse': 'мышь', 'remote control': 'пульт',
    'mobile phone': 'мобильный телефон', 'wall clock': 'настенные часы',
    'video camera': 'видеокамера', 'tablet computer': 'планшет',
    'loudspeaker': 'громкоговоритель', 'printer': 'принтер', 'scanner': 'сканер',
    'home appliance': 'бытовая техника',

    # Одежда и сумки
    'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
    'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
    'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
    'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
    'high heels': 'туфли на каблуке', 'cowboy hat': 'ковбойская шляпа',
    'fedora': 'фетровая шляпа', 'sun hat': 'летняя шляпа',
    'sandal': 'сандалия', 'shirt': 'рубашка', 'jeans': 'джинсы',
    'dress': 'платье', 'skirt': 'юбка', 'shorts': 'шорты',
    'glove': 'перчатка', 'mitten': 'варежка', 'sock': 'носок', 'scarf': 'шарф',
    'necktie': 'галстук', 'swimwear': 'купальник',
    'sports uniform': 'спортивная форма', 'sports equipment': 'спортивный инвентарь',
    'luggage and bags': 'багаж', 'briefcase': 'портфель',
    'clothing': 'одежда', 'footwear': 'обувь', 'personal care': 'личная гигиена',

    # Спорт
    'ball': 'мяч', 'football': 'футбольный мяч',
    'basketball': 'баскетбольный мяч', 'tennis racket': 'теннисная ракетка',
    'baseball bat': 'бейсбольная бита', 'baseball glove': 'бейсбольная перчатка',
    'skateboard': 'скейтборд', 'surfboard': 'доска для серфинга',
    'ski': 'лыжи', 'snowboard': 'сноуборд',
    'volleyball': 'волейбольный мяч', 'tennis ball': 'теннисный мяч',
    'cricket ball': 'мяч для крикета', 'rugby ball': 'мяч для регби',
    'golf ball': 'мяч для гольфа', 'racket': 'ракетка', 'golf cart': 'гольф-кар',

    # Растения
    'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение',
    'grass': 'трава', 'rose': 'роза', 'mushroom': 'гриб', 'fountain': 'фонтан',
    'palm tree': 'пальма', 'christmas tree': 'ёлка',
    'houseplant': 'комнатное растение', 'maple': 'клён',
    'flowerpot': 'цветочный горшок',

    # Здания
    'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
    'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',

    # Канцелярия
    'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
    'pencil case': 'пенал', 'pencil sharpener': 'точилка',
    'eraser': 'ластик', 'ruler': 'линейка', 'stapler': 'степлер',
    'paper towel': 'бумажное полотенце', 'envelope': 'конверт',
    'calculator': 'калькулятор', 'office supplies': 'канцелярия',

    # Инструменты
    'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток',
    'screwdriver': 'отвертка', 'wrench': 'гаечный ключ',
    'toolbox': 'ящик для инструментов', 'tool': 'инструмент',
    'axe': 'топор', 'chainsaw': 'бензопила', 'drill': 'дрель',
    'weapon': 'оружие',

    # Контейнеры
    'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
    'basket': 'корзина', 'waste container': 'мусорный контейнер',
    'bin': 'бак', 'picnic basket': 'корзина для пикника',
    'storage box': 'коробка',

    # Декор и быт
    'pillow': 'подушка', 'blanket': 'одеяло', 'towel': 'полотенце',
    'candle': 'свеча', 'lamp': 'лампа', 'light': 'свет', 'mirror': 'зеркало',
    'picture frame': 'рамка для фото', 'vase': 'ваза', 'curtain': 'штора',
    'rug': 'ковер', 'carpet': 'ковер', 'ceiling': 'потолок',
    'floor': 'пол', 'wall': 'стена', 'flag': 'флаг',
    'balloon': 'воздушный шар', 'lantern': 'фонарь', 'lighting': 'освещение',
    'chandelier': 'люстра', 'light bulb': 'лампочка',
    'ceiling fan': 'потолочный вентилятор', 'fireplace': 'камин',
    'poster': 'плакат',

    # Игрушки
    'toy': 'игрушка', 'kite': 'воздушный змей', 'fireworks': 'фейерверк',
    'doll': 'кукла', 'teddy bear': 'плюшевый мишка', 'flying disc': 'летающий диск',

    # Музыка
    'piano': 'пианино', 'guitar': 'гитара', 'violin': 'скрипка',
    'drum': 'барабан', 'saxophone': 'саксофон',
    'musical instrument': 'музыкальный инструмент', 'organ': 'орган',
    'trumpet': 'труба', 'flute': 'флейта', 'cello': 'виолончель', 'harp': 'арфа',

    # Сантехника / медицина
    'plumbing fixture': 'сантехника', 'tap': 'кран', 'toilet': 'унитаз',
    'bathtub': 'ванна', 'shower': 'душ', 'jacuzzi': 'джакузи',
    'soap': 'мыло', 'toothbrush': 'зубная щётка', 'hair dryer': 'фен',
    'syringe': 'шприц', 'first aid': 'аптечка', 'bandage': 'бинт',
    'stethoscope': 'стетоскоп',
}

PRIORITY_OBJECTS = {
    'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck',
    'traffic light', 'stop sign', 'dog', 'cat',
}


def translate_label(label):
    """Перевод названия объекта на русский с фолбэками по регистру/мн.числу."""
    if not label:
        return label
    low = label.lower().strip()
    if low in OBJECT_TRANSLATIONS:
        return OBJECT_TRANSLATIONS[low]
    if label in OBJECT_TRANSLATIONS:
        return OBJECT_TRANSLATIONS[label]
    if low.endswith('s') and low[:-1] in OBJECT_TRANSLATIONS:
        return OBJECT_TRANSLATIONS[low[:-1]]
    return label


# ═══════════════════════════════════════════════════════════════════════
# РАССТОЯНИЕ ДО ОБЪЕКТА
# ═══════════════════════════════════════════════════════════════════════
def estimate_distance(bbox, frame_height, frame_width, label):
    """
    Расстояние до объекта в метрах через формулу pinhole-камеры:
        distance = (real_height * focal_pixels) / bbox_height_pixels
    Если объект неизвестен — оценка по доле кадра.
    """
    bbox_h = bbox[3] - bbox[1]
    bbox_w = bbox[2] - bbox[0]
    if bbox_h <= 0 or bbox_w <= 0:
        return None

    real_height = OBJECT_HEIGHTS.get(label.lower())

    # Неизвестный объект — по доле кадра
    if real_height is None:
        area_ratio = (bbox_h * bbox_w) / (frame_height * frame_width)
        if area_ratio > 0.40:
            return 0.3
        if area_ratio > 0.20:
            return 0.6
        if area_ratio > 0.08:
            return 1.2
        if area_ratio > 0.03:
            return 2.5
        return 4.0

    # Корректируем фокус под реальное разрешение (FOCAL калиброван под 1080p)
    focal = FOCAL_LENGTH_PIXELS * (frame_height / 1080.0)
    distance = (real_height * focal) / bbox_h
    return round(max(0.1, min(50.0, distance)), 2)


def format_distance_human(distance):
    """Преобразование числа метров в естественное описание."""
    if distance is None:
        return "расстояние неизвестно"
    if distance < 0.3:
        return "вплотную, в нескольких сантиметрах"
    if distance < 0.6:
        return f"очень близко, около {int(distance * 100)} сантиметров"
    if distance < 1.0:
        return f"близко, около {int(distance * 100)} сантиметров"
    if distance < 1.5:
        return "в полуметре"
    if distance < 2.5:
        return f"около {distance:.1f} метра".replace('.', ',')
    if distance < 10:
        meters = int(distance)
        word = _word_for_count(meters, ("метр", "метра", "метров"))
        return f"в {meters} {word}"
    return "далеко"


# ═══════════════════════════════════════════════════════════════════════
# ВИЗУАЛИЗАЦИЯ ОБНАРУЖЕНИЙ
# ═══════════════════════════════════════════════════════════════════════
class ObjectVisualizer:
    FONT = cv2.FONT_HERSHEY_SIMPLEX

    def draw_detections(self, frame, detections):
        try:
            annotated = frame.copy()
            for det in detections:
                bbox = det['bbox']
                label_ru = translate_label(det['label'])
                distance = det.get('distance_m')
                priority = det.get('priority', False)
                color = (0, 255, 0)
                thickness = 3 if priority else 2

                cv2.rectangle(annotated, (bbox[0], bbox[1]),
                              (bbox[2], bbox[3]), color, thickness)
                text = f"{label_ru} - {distance:.1f}м" if distance else label_ru
                (tw, th), _ = cv2.getTextSize(text, self.FONT, 0.7, 2)
                cv2.rectangle(annotated, (bbox[0], bbox[1] - th - 10),
                              (bbox[0] + tw + 10, bbox[1]), color, -1)
                cv2.putText(annotated, text, (bbox[0] + 5, bbox[1] - 5),
                            self.FONT, 0.7, (0, 0, 0), 2)
            return annotated
        except Exception:
            return frame


object_visualizer = ObjectVisualizer()


# ═══════════════════════════════════════════════════════════════════════
# TTS
# ═══════════════════════════════════════════════════════════════════════
class MultilingualTTS:
    def __init__(self):
        self.cache_dir = "audio_cache"
        os.makedirs(self.cache_dir, exist_ok=True)

    def detect_language(self, text):
        try:
            clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
            if len(clean) < 3:
                return 'ru'
            cyrillic = len(re.findall(r'[а-яА-ЯЁё]', clean))
            latin = len(re.findall(r'[a-zA-Z]', clean))
            if cyrillic > latin:
                return 'ru'
            if latin > cyrillic:
                return 'en'
            return 'en' if detect(clean) == 'en' else 'ru'
        except Exception:
            return 'ru'

    def text_to_speech(self, text, lang=None):
        try:
            if lang is None:
                lang = self.detect_language(text)
            text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
            audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
            if os.path.exists(audio_path):
                return audio_path
            gTTS(text=text, lang=lang, slow=False).save(audio_path)
            return audio_path
        except Exception as e:
            print(f"Ошибка озвучки: {e}")
            return None


tts_engine = MultilingualTTS()


# ═══════════════════════════════════════════════════════════════════════
# ГОЛОСОВАЯ БИОМЕТРИЯ
# ═══════════════════════════════════════════════════════════════════════
class SimpleVoiceBiometrics:
    FREQ_BANDS = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]

    def extract_mfcc_features(self, audio_path):
        try:
            with wave.open(audio_path, 'rb') as wf:
                sample_width = wf.getsampwidth()
                frame_rate = wf.getframerate()
                frames = wf.readframes(wf.getnframes())

            if sample_width == 2:
                audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
            else:
                audio = np.frombuffer(frames, dtype=np.uint8).astype(np.float32) - 128
            audio /= 32768.0

            features = self._compute_features(audio, frame_rate)
            return base64.b64encode(features.astype(np.float32).tobytes()).decode('utf-8')
        except Exception as e:
            print(f"Ошибка извлечения характеристик: {e}")
            return None

    def _compute_features(self, audio, sample_rate):
        feats = [np.mean(audio ** 2), np.std(audio), np.max(np.abs(audio))]
        fft = np.fft.fft(audio)
        magnitude = np.abs(fft[:len(fft) // 2])
        freqs = np.fft.fftfreq(len(audio), 1 / sample_rate)[:len(audio) // 2]
        for lo, hi in self.FREQ_BANDS:
            mask = (freqs >= lo) & (freqs < hi)
            feats.append(np.mean(magnitude[mask]) if np.any(mask) else 0.0)
        return np.array(feats)

    def compare_voice_features(self, f1_b64, f2_b64):
        try:
            f1 = np.frombuffer(base64.b64decode(f1_b64), dtype=np.float32)
            f2 = np.frombuffer(base64.b64decode(f2_b64), dtype=np.float32)
            n = min(len(f1), len(f2))
            f1, f2 = f1[:n], f2[:n]
            distance = np.linalg.norm(f1 - f2)
            max_dist = np.linalg.norm(f1) + np.linalg.norm(f2)
            similarity = 1.0 - (distance / (max_dist + 1e-8))
            return float(max(0.0, min(1.0, similarity)))
        except Exception:
            return 0.0


voice_biometrics = SimpleVoiceBiometrics()


# ═══════════════════════════════════════════════════════════════════════
# ГОЛОСОВЫЕ КОМАНДЫ
# ═══════════════════════════════════════════════════════════════════════
class VoiceCommandRecognizer:
    COMMANDS = {
        'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
        'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу',
                        'что впереди', 'анализ', 'scan', 'посмотри',
                        'смотри', 'камера'],
        'время': ['время', 'который час', 'сколько времени', 'time',
                  'скажи время', 'какое время'],
        'заметка': ['заметка', 'заметки', 'записать', 'запись',
                    'напоминание', 'note', 'напомни', 'записки', 'мои записи'],
        'субтитры': ['субтитры', 'включи субтитры', 'subtitles', 'caption'],
        'лица': ['лица', 'распознай', 'кто это', 'кто передо мной', 'face'],
        'навигация': ['навигация', 'куда идти', 'направление', 'путь'],
        'цвет': ['цвет', 'цвет одежды', 'какого цвета'],
        'sos': ['помощь', 'sos', 'тревога', 'спасите', 'экстренно'],
    }
    NOISE_WORDS = ['слушаю', 'команду', 'команда', 'пожалуйста', 'привет', 'ассистент']
    TIME_PATTERNS = [
        r'\bзавтра\b', r'\bпослезавтра\b',
        r'\bчерез\s+\d+\s*(минут|час\w*)\b',
        r'\bчерез\s+(час|полчаса|минуту)\b',
        r'\bв\s+\d{1,2}[:\s\.]\d{2}\b',
        r'\bв\s+\d{1,2}\s*(утра|дня|вечера|ночи)?\b',
        r'\b(понедельник|вторник|среду?|четверг|пятницу?|субботу?|воскресенье)\b',
        r'\b(утра|утром|вечера|вечером|дня|ночью|ночи)\b',
        r'\bнапомни\b', r'\bнапоминание\b',
    ]

    def recognize_command(self, text):
        if not text:
            return None
        text = text.lower().strip()
        for n in self.NOISE_WORDS:
            text = text.replace(n, '')
        text = ' '.join(text.split())
        print(f"🎤 Анализ: '{text}'")
        for cmd, keywords in self.COMMANDS.items():
            for kw in keywords:
                if kw in text or text in kw:
                    print(f"✅ Команда: {cmd}")
                    return cmd
        print(f"❌ Не распознано: '{text}'")
        return None

    def extract_note_time(self, text):
        parsed_dt = natural_time_parser.parse(text)
        clean = text
        for pattern in self.TIME_PATTERNS:
            clean = re.sub(pattern, '', clean, flags=re.IGNORECASE)
        clean = ' '.join(clean.split()).strip() or text
        return clean, parsed_dt


voice_command_recognizer = VoiceCommandRecognizer()


# ═══════════════════════════════════════════════════════════════════════
# КОНВЕРТЕР АУДИО
# ═══════════════════════════════════════════════════════════════════════
class AudioConverter:
    def convert_aac_to_wav(self, aac_path):
        try:
            audio = AudioSegment.from_file(aac_path, format="aac")
            wav_path = aac_path.replace('.aac', '.wav')
            audio.export(wav_path, format="wav")
            return wav_path
        except Exception as e:
            print(f"Ошибка конвертации: {e}")
            return None


audio_converter = AudioConverter()


# ═══════════════════════════════════════════════════════════════════════
# ЗАГРУЗКА МОДЕЛЕЙ
# ═══════════════════════════════════════════════════════════════════════
print("🔄 Загрузка YOLO...")
yolo_model = YOLO(YOLO_MODEL_PATH)
print("✅ YOLO готов")

print("🔄 Загрузка Whisper...")
whisper_model = WhisperModel(
    "base", device="cpu", compute_type="int8", num_workers=2, cpu_threads=4
)
print("✅ Whisper готов")

print("🔄 Загрузка YAMNet...")
yamnet_model = hub.load("https://tfhub.dev/google/yamnet/1")
class_map_path = yamnet_model.class_map_path().numpy().decode('utf-8')
yamnet_classes = []
with open(class_map_path, 'r', encoding='utf-8') as f:
    for row in csv.DictReader(f):
        yamnet_classes.append(row['display_name'])
print(f"✅ YAMNet готов ({len(yamnet_classes)} классов)")

print("🔄 Загрузка EasyOCR...")
ocr_reader = easyocr.Reader(['ru', 'en'], gpu=False)
print("✅ EasyOCR готов")


# ═══════════════════════════════════════════════════════════════════════
# ОБНАРУЖЕНИЕ ОБЪЕКТОВ
# ═══════════════════════════════════════════════════════════════════════
def detect_objects(frame):
    try:
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = yolo_model.predict(
            img_rgb, conf=YOLO_CONF, iou=YOLO_IOU,
            verbose=False, imgsz=YOLO_IMGSZ, max_det=YOLO_MAX_DET,
        )[0]

        frame_h, frame_w = frame.shape[:2]
        detections = []
        for r in results.boxes:
            bbox = r.xyxy[0].cpu().numpy()
            conf = float(r.conf[0])
            label = yolo_model.names[int(r.cls[0])]
            distance = estimate_distance(bbox, frame_h, frame_w, label)
            detections.append({
                "label": label,
                "confidence": conf,
                "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
                "distance_m": float(distance) if distance else None,
                "priority": label in PRIORITY_OBJECTS,
                "x_center": float((bbox[0] + bbox[2]) / 2),
                "y_center": float((bbox[1] + bbox[3]) / 2),
            })

        detections.sort(key=lambda x: (
            not x['priority'],
            x['distance_m'] if x['distance_m'] else 999,
        ))
        print(f"🔍 Обнаружено: {len(detections)} объектов")
        save_obstacles_to_db(detections)
        return detections
    except Exception as e:
        print(f"❌ Ошибка YOLO: {e}")
        return []


def generate_obstacle_description(obstacles, colors=None, brightness=None):
    parts = []
    if brightness:
        parts.append(brightness)
    if colors:
        color_desc = " и ".join(c['color'] for c in colors[:2])
        parts.append(f"Основные цвета: {color_desc}")

    if not obstacles:
        parts.append("Препятствий не обнаружено")
        return ". ".join(parts)

    parts.append(f"Объектов: {len(obstacles)}")
    for obs in obstacles[:10]:
        label_ru = translate_label(obs['label'])
        dist_text = format_distance_human(obs.get('distance_m'))
        prefix = "Внимание! " if obs.get('priority') else ""
        parts.append(f"{prefix}{label_ru}, {dist_text}")

    if len(obstacles) > 10:
        parts.append(f"и еще {len(obstacles) - 10} объектов")
    return ". ".join(parts)


# ═══════════════════════════════════════════════════════════════════════
# ОБЩИЕ ЭНДПОИНТЫ
# ═══════════════════════════════════════════════════════════════════════
@app.route('/')
def index():
    """Главная страница
    ---
    tags: [General]
    """
    return jsonify({
        "status": "Blind Assistant Server v21",
        "features": [
            "YOLO детекция 600+ объектов",
            "Голосовые команды",
            "Анализ цветов и яркости",
            "Голосовые заметки и напоминания",
            "Распознавание лиц (Facenet)",
            "YAMNet звуковые алерты (521 класс)",
            "Текстовая регистрация (отдельная таблица)",
        ]
    })


@app.route('/test_connection', methods=['GET'])
def test_connection():
    """Проверка подключения
    ---
    tags: [General]
    """
    return success_response(message="Сервер работает")


# ═══════════════════════════════════════════════════════════════════════
# AUTH — ГОЛОСОВАЯ
# ═══════════════════════════════════════════════════════════════════════
@app.route('/register_voice', methods=['POST'])
def register_voice():
    """Регистрация голосового профиля
    ---
    tags: [Auth]
    """
    temp_audio = temp_wav = None
    try:
        if 'audio' not in request.files or 'username' not in request.form:
            return error_response("Необходимо аудио и имя")

        username = request.form['username'].strip()
        temp_audio = f"temp_register_{uuid.uuid4()}.aac"
        request.files['audio'].save(temp_audio)
        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        if not temp_wav:
            return error_response("Ошибка конвертации")

        features = voice_biometrics.extract_mfcc_features(temp_wav)
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        existing = cur.fetchone()
        if existing:
            cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s",
                        (features, username))
            message = "Профиль обновлен"
        else:
            cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)",
                        (username, features))
            message = "Профиль создан"
        conn.commit()
        cur.close()
        conn.close()
        return success_response(message=message, username=username)
    except Exception as e:
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_audio, temp_wav)


@app.route('/login_voice', methods=['POST'])
def login_voice():
    """Вход по голосу
    ---
    tags: [Auth]
    """
    temp_audio = temp_wav = None
    try:
        username = request.form['username'].strip()
        temp_audio = f"temp_login_{uuid.uuid4()}.aac"
        request.files['audio'].save(temp_audio)
        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        current = voice_biometrics.extract_mfcc_features(temp_wav)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            return error_response("Пользователь не найден", 404)

        similarity = voice_biometrics.compare_voice_features(row[0], current)
        if similarity > 0.7:
            return success_response(
                message="Вход выполнен",
                username=username,
                similarity=float(similarity),
                welcome_text=f"Добро пожаловать, {username}! Камера готова.",
                skippable=True,
            )
        return jsonify({"status": "fail", "message": "Голос не распознан"})
    except Exception as e:
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_audio, temp_wav)


# ═══════════════════════════════════════════════════════════════════════
# AUTH — ТЕКСТОВАЯ
# ═══════════════════════════════════════════════════════════════════════
@app.route('/register_text', methods=['POST'])
def register_text():
    """Текстовая регистрация (логин + пароль)
    ---
    tags: [Auth]
    """
    try:
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        profile_type = request.form.get('profile_type', 'hearing')

        if not username or not password:
            return error_response("Необходимо указать логин и пароль")
        if len(username) < 3:
            return error_response("Логин минимум 3 символа")
        if len(password) < 4:
            return error_response("Пароль минимум 4 символа")
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            return error_response("Логин: только латиница, цифры, подчёркивание")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            cur.close()
            conn.close()
            return error_response("Это имя уже занято голосовым пользователем")

        cur.execute("SELECT id FROM text_users WHERE username = %s", (username,))
        if cur.fetchone():
            cur.close()
            conn.close()
            return error_response("Пользователь с таким логином уже существует")

        cur.execute(
            "INSERT INTO text_users (username, password_hash, profile_type) VALUES (%s, %s, %s)",
            (username, hash_password(password), profile_type),
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ Текстовая регистрация: {username} (профиль: {profile_type})")
        return success_response(
            message="Регистрация успешна",
            username=username,
            profile_type=profile_type,
        )
    except Exception as e:
        print(f"❌ Ошибка register_text: {e}")
        return error_response(str(e), 500)


@app.route('/login_text', methods=['POST'])
def login_text():
    """Текстовый вход (логин + пароль)
    ---
    tags: [Auth]
    """
    try:
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        if not username or not password:
            return error_response("Необходимо указать логин и пароль")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT id, password_hash, profile_type FROM text_users WHERE username = %s",
            (username,),
        )
        row = cur.fetchone()
        cur.close()
        conn.close()
        if not row:
            return error_response("Пользователь не найден", 404)
        if hash_password(password) != row[1]:
            return error_response("Неверный пароль", 401)

        profile_type = row[2] or 'hearing'
        print(f"✅ Текстовый вход: {username} (профиль: {profile_type})")
        return success_response(
            message="Вход выполнен",
            username=username,
            profile_type=profile_type,
            welcome_text=f"Добро пожаловать, {username}!",
        )
    except Exception as e:
        print(f"❌ Ошибка login_text: {e}")
        return error_response(str(e), 500)


@app.route('/get_user_features', methods=['GET'])
def get_user_features():
    """Список включённых функций
    ---
    tags: [Auth]
    """
    try:
        username = request.args.get('username', '').strip()
        if not username:
            return error_response("Необходим username")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT enabled_features FROM text_users WHERE username = %s",
                    (username,))
        row = cur.fetchone()
        cur.close()
        conn.close()

        if not row or not row[0]:
            return success_response(features=None)
        try:
            features = json_lib.loads(row[0])
        except Exception:
            features = None
        return success_response(features=features)
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/update_user_features', methods=['POST'])
def update_user_features():
    """Сохранить список включённых функций
    ---
    tags: [Auth]
    """
    try:
        username = request.form.get('username', '').strip()
        features_raw = request.form.get('features', '')
        if not username:
            return error_response("Необходим username")

        try:
            features_list = json_lib.loads(features_raw) if features_raw else []
            if not isinstance(features_list, list):
                return error_response("features должен быть JSON-массивом")
        except Exception:
            return error_response("Неверный формат features")

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "UPDATE text_users SET enabled_features = %s WHERE username = %s",
            (json_lib.dumps(features_list), username),
        )
        conn.commit()
        cur.close()
        conn.close()
        return success_response(features=features_list)
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# DETECTION
# ═══════════════════════════════════════════════════════════════════════
def _read_frame_from_request():
    """Читает изображение из request.files['frame']. Возвращает (frame, error)."""
    if 'frame' not in request.files:
        return None, "Кадр не передан"
    nparr = np.frombuffer(request.files['frame'].read(), np.uint8)
    frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if frame is None:
        return None, "Неверное изображение"
    return frame, None


@app.route('/process_frame', methods=['POST'])
def process_frame():
    """Обработка кадра с камеры
    ---
    tags: [Detection]
    """
    try:
        frame, err = _read_frame_from_request()
        if err:
            return error_response(err)

        obstacles = detect_objects(frame)
        colors = color_analyzer.analyze_colors(frame)
        brightness = color_analyzer.get_brightness_level(frame)
        annotated = object_visualizer.draw_detections(frame, obstacles)
        description = generate_obstacle_description(obstacles, colors, brightness)
        audio_path = tts_engine.text_to_speech(description, lang='ru')

        annotated_path = f"annotated_{uuid.uuid4()}.jpg"
        cv2.imwrite(annotated_path, annotated)
        with open(annotated_path, 'rb') as f:
            annotated_b64 = base64.b64encode(f.read()).decode('utf-8')
        safe_remove(annotated_path)

        return jsonify({
            "obstacles": obstacles,
            "colors": colors,
            "brightness": brightness,
            "description": description,
            "count": len(obstacles),
            "audio_available": audio_path is not None,
            "annotated_frame": annotated_b64,
            "message": "Кадр обработан",
        })
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return error_response(str(e), 500)


@app.route('/read_text', methods=['POST'])
def read_text():
    """Распознавание текста на изображении (OCR)
    ---
    tags: [Detection]
    """
    try:
        frame, err = _read_frame_from_request()
        if err:
            return error_response(err)

        results = ocr_reader.readtext(frame)
        confident = [(b, t, c) for b, t, c in results if c > 0.3]

        if not confident:
            return jsonify({
                "status": "success", "text": "", "empty": True,
                "message": "Текст не обнаружен",
            })

        confident.sort(key=lambda x: x[0][0][1])
        full_text = " ".join(t for _, t, _ in confident)
        blocks = [{"text": t, "confidence": round(c, 2)} for _, t, c in confident]
        print(f"📖 OCR результат: '{full_text}' ({len(blocks)} блоков)")
        return jsonify({
            "status": "success", "text": full_text, "blocks": blocks,
            "count": len(blocks), "empty": False,
        })
    except Exception as e:
        print(f"❌ Ошибка OCR: {e}")
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# НАВИГАЦИЯ
# ═══════════════════════════════════════════════════════════════════════
NAV_IGNORE = {
    'bottle', 'cup', 'glass', 'wine glass', 'mug', 'bowl', 'plate',
    'fork', 'knife', 'spoon', 'book', 'pen', 'pencil', 'cell phone',
    'telephone', 'remote', 'mouse', 'keyboard', 'scissors', 'apple',
    'banana', 'orange', 'lemon', 'sandwich', 'pizza', 'cake', 'cookie',
    'donut', 'tie', 'hat', 'cap', 'glasses', 'sunglasses', 'clock',
    'vase', 'picture frame', 'flag', 'toy', 'ball', 'kite',
    'human face', 'human hand', 'human foot', 'human ear',
    'human nose', 'human mouth', 'human eye', 'human head',
}

NAV_IMPORTANT = {
    'person', 'man', 'woman', 'boy', 'girl',
    'car', 'bicycle', 'motorcycle', 'bus', 'truck', 'van',
    'chair', 'table', 'desk', 'couch', 'sofa', 'bed', 'bench',
    'cabinet', 'shelf', 'door', 'stairs', 'ladder',
    'dog', 'cat', 'horse', 'cow', 'tree', 'pole',
    'traffic light', 'stop sign', 'refrigerator', 'tv', 'fountain',
}


@app.route('/navigate', methods=['POST'])
def navigate():
    """Навигационные подсказки
    ---
    tags: [Detection]
    """
    try:
        frame, err = _read_frame_from_request()
        if err:
            return error_response(err)

        frame_h, frame_w = frame.shape[:2]
        frame_area = frame_h * frame_w
        obstacles = detect_objects(frame)

        if not obstacles:
            return success_response(hint="Путь свободен", direction="clear",
                                    obstacles_count=0)

        filtered = []
        for o in obstacles:
            if o['label'] in NAV_IGNORE:
                continue
            bbox = o['bbox']
            area_pct = ((bbox[2] - bbox[0]) * (bbox[3] - bbox[1]) / frame_area) * 100
            o['area_pct'] = area_pct
            o['is_important'] = o['label'] in NAV_IMPORTANT
            if area_pct > 3.0 or (o['is_important'] and area_pct > 1.5):
                filtered.append(o)

        if not filtered:
            return success_response(hint="Путь свободен", direction="clear",
                                    obstacles_count=0)

        filtered.sort(key=lambda o: (not o['is_important'], -o['area_pct']))
        main = filtered[0]
        main_label_ru = translate_label(main['label'])
        main_area = main['area_pct']
        main_distance = main.get('distance_m')

        # Близость
        if main_area > 25:
            proximity = "очень близко"
            is_critical = True
        elif main_area > 10:
            proximity = "близко"
            is_critical = False
        else:
            if main_distance and main_distance < 3:
                proximity = f"в {int(main_distance)} метрах"
            else:
                proximity = "впереди"
            is_critical = False

        # Направление
        x_center = main['x_center']
        left_zone = frame_w * 0.40
        right_zone = frame_w * 0.60

        if is_critical:
            hint = f"Стоп! {main_label_ru} {proximity}"
            direction = "stop"
        elif x_center < left_zone:
            hint = f"{main_label_ru} слева, держитесь правее"
            direction = "right"
        elif x_center > right_zone:
            hint = f"{main_label_ru} справа, держитесь левее"
            direction = "left"
        else:
            left_count = sum(1 for o in filtered if o['x_center'] < frame_w / 2)
            right_count = sum(1 for o in filtered if o['x_center'] >= frame_w / 2)
            if left_count > right_count:
                hint = f"{main_label_ru} впереди, обходите справа"
                direction = "right"
            else:
                hint = f"{main_label_ru} впереди, обходите слева"
                direction = "left"

        # Второй объект
        if len(filtered) > 1 and filtered[1]['area_pct'] > 8:
            second_label_ru = translate_label(filtered[1]['label'])
            hint += f". Также {second_label_ru} рядом"

        print(f"🧭 Навигация: {hint}")
        print(f"   Главное: {main['label']} ({main_area:.1f}% кадра)")
        print(f"   Препятствий после фильтра: {len(filtered)}")

        return success_response(
            hint=hint, direction=direction,
            nearest_label=main_label_ru,
            nearest_distance=main_distance,
            main_area_pct=round(main_area, 1),
            obstacles_count=len(filtered),
        )
    except Exception as e:
        print(f"❌ Ошибка навигации: {e}")
        import traceback
        traceback.print_exc()
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# ЦВЕТ ОДЕЖДЫ
# ═══════════════════════════════════════════════════════════════════════
@app.route('/detect_clothing_color', methods=['POST'])
def detect_clothing_color():
    """Определение цвета одежды.
    1. Ищет человека через YOLO.
    2. Если нашёл — анализирует зону торса.
    3. Если нет — центральную зону кадра.
    ---
    tags: [Detection]
    """
    try:
        frame, err = _read_frame_from_request()
        if err:
            return error_response(err)

        h, w = frame.shape[:2]
        clothing_region = None
        zone_info = "default"

        # Попытка 1: найти человека через YOLO
        try:
            img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            yolo_results = yolo_model.predict(
                img_rgb, conf=0.30, iou=0.45,
                verbose=False, imgsz=YOLO_IMGSZ, max_det=10,
            )[0]
            person_box, person_area = None, 0
            for r in yolo_results.boxes:
                label = yolo_model.names[int(r.cls[0])]
                if label in ('person', 'man', 'woman', 'boy', 'girl'):
                    bbox = r.xyxy[0].cpu().numpy()
                    area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                    if area > person_area:
                        person_area, person_box = area, bbox

            if person_box is not None:
                px1, py1, px2, py2 = [int(v) for v in person_box]
                bh, bw = py2 - py1, px2 - px1
                # Зона торса: 20-60% высоты, 15-85% ширины
                y1 = max(0, py1 + int(bh * 0.20))
                y2 = min(h, py1 + int(bh * 0.60))
                x1 = max(0, px1 + int(bw * 0.15))
                x2 = min(w, px2 - int(bw * 0.15))
                if (y2 - y1) > 20 and (x2 - x1) > 20:
                    clothing_region = frame[y1:y2, x1:x2]
                    zone_info = f"торс человека ({x2-x1}x{y2-y1}px)"
                    print(f"👤 Найден человек, анализирую торс: {zone_info}")
        except Exception as e:
            print(f"⚠️ YOLO для одежды не сработал: {e}")

        # Попытка 2: центральная зона
        if clothing_region is None:
            y1, y2 = int(h * 0.30), int(h * 0.70)
            x1, x2 = int(w * 0.25), int(w * 0.75)
            clothing_region = frame[y1:y2, x1:x2]
            zone_info = f"центр кадра ({x2-x1}x{y2-y1}px)"
            print(f"📍 Человек не найден, анализирую {zone_info}")

        # Маскируем кожу
        hsv = cv2.cvtColor(clothing_region, cv2.COLOR_BGR2HSV)
        skin1 = cv2.inRange(hsv, np.array([0, 20, 60]), np.array([25, 150, 255]))
        skin2 = cv2.inRange(hsv, np.array([160, 20, 60]), np.array([179, 150, 255]))
        not_skin = cv2.bitwise_not(cv2.bitwise_or(skin1, skin2))
        non_skin_count = np.sum(not_skin > 0)
        skin_pct = (1 - non_skin_count / not_skin.size) * 100
        print(f"   Кожи в зоне: {skin_pct:.1f}%")

        if skin_pct < 40 and non_skin_count > 100:
            clothing = cv2.bitwise_and(clothing_region, clothing_region, mask=not_skin)
        else:
            clothing = clothing_region

        colors = color_analyzer.analyze_colors(clothing)
        brightness = color_analyzer.get_brightness_level(clothing_region)

        if not colors:
            return success_response(
                colors=[], main_color=None,
                message="Цвет не определён. Подойдите ближе или улучшите освещение",
                brightness=brightness, zone=zone_info,
            )

        top = colors[0]['color']
        message = (f"Основной цвет: {top}, также {colors[1]['color']}"
                   if len(colors) >= 2 else f"Цвет одежды: {top}")
        print(f"👕 Результат: {message}")

        return success_response(
            colors=colors, main_color=top, message=message,
            brightness=brightness, zone=zone_info,
        )
    except Exception as e:
        print(f"❌ Ошибка определения цвета: {e}")
        import traceback
        traceback.print_exc()
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# COMMANDS / TIME
# ═══════════════════════════════════════════════════════════════════════
@app.route('/voice_command', methods=['POST'])
def voice_command():
    """Распознавание голосовой команды
    ---
    tags: [Commands]
    """
    try:
        text = request.form.get('text', '').lower().strip()
        print(f"🎤 Голосовая команда: '{text}'")
        if not text:
            return error_response("Текст не распознан")

        command = voice_command_recognizer.recognize_command(text)

        if command == 'время':
            return success_response(command="время",
                                    data=time_service.get_current_time())

        if command == 'заметка':
            clean_text, remind_dt = voice_command_recognizer.extract_note_time(text)
            result = {
                "status": "success", "command": "заметка",
                "message": "Режим заметок активирован",
                "available_actions": ["добавить заметку", "показать заметки", "удалить заметку"],
            }
            if remind_dt:
                remind_str = remind_dt.strftime("%Y-%m-%d %H:%M:%S")
                result["detected_time"] = remind_str
                result["detected_text"] = clean_text
                result["message"] = f"Напоминание распознано: {remind_str}"
            return jsonify(result)

        if command in ('сканировать', 'выйти', 'субтитры',
                       'лица', 'навигация', 'цвет', 'sos'):
            return success_response(command=command)

        return jsonify({
            "status": "unknown",
            "message": "Команда не распознана",
            "received_text": text,
            "available_commands": ["сканировать", "время", "заметка", "выйти",
                                   "лица", "навигация", "цвет", "sos"],
        })
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/get_time', methods=['GET'])
def get_time():
    """Получить текущее время
    ---
    tags: [Time]
    """
    try:
        return jsonify(time_service.get_current_time())
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/parse_time', methods=['POST'])
def parse_time():
    """Парсер естественного времени для заметок
    ---
    tags: [Time]
    """
    try:
        text = request.form.get('text', '').strip()
        if not text:
            return error_response("Текст не передан")

        parsed = natural_time_parser.parse(text)
        if parsed:
            return success_response(
                datetime=parsed.strftime("%Y-%m-%d %H:%M:%S"),
                readable=parsed.strftime("%d.%m.%Y в %H:%M"),
            )
        return jsonify({
            "status": "not_found",
            "message": "Не удалось распознать время",
            "tip": "Попробуйте: 'завтра в 9', 'через час', 'в пятницу в 15:30'",
        })
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# NOTES
# ═══════════════════════════════════════════════════════════════════════
@app.route('/add_note', methods=['POST'])
def add_note():
    """Добавить заметку
    ---
    tags: [Notes]
    """
    try:
        username = request.form.get('username')
        note_text = request.form.get('note_text')
        remind_at_str = request.form.get('remind_at')
        remind_text = request.form.get('remind_text')

        if not username or not note_text:
            return error_response("Необходимо имя пользователя и текст заметки")

        user_id = get_user_id_by_username(username)
        if not user_id:
            return error_response("Пользователь не найден", 404)

        remind_at = None
        if remind_at_str:
            try:
                remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return error_response("Неверный формат времени. Используйте YYYY-MM-DD HH:MM:SS")
        elif remind_text:
            remind_at = natural_time_parser.parse(remind_text)
            if remind_at is None:
                return jsonify({
                    "error": "Не удалось распознать время из текста",
                    "tip": "Скажите например: 'завтра в 9 утра', 'через час', 'в пятницу в 15:30'",
                }), 400
        elif note_text:
            _, auto_dt = voice_command_recognizer.extract_note_time(note_text)
            if auto_dt:
                remind_at = auto_dt

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO voice_notes (user_id, note_text, remind_at, created_at)
               VALUES (%s, %s, %s, NOW()) RETURNING id""",
            (user_id, note_text, remind_at),
        )
        note_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()

        remind_str = remind_at.strftime("%Y-%m-%d %H:%M:%S") if remind_at else None
        print(f"✅ Заметка #{note_id} создана для {username}, напоминание: {remind_str}")
        return success_response(
            message="Заметка создана", note_id=note_id,
            note_text=note_text, remind_at=remind_str,
        )
    except Exception as e:
        print(f"❌ Ошибка создания заметки: {e}")
        return error_response(str(e), 500)


@app.route('/get_notes', methods=['GET'])
def get_notes():
    """Получить заметки пользователя
    ---
    tags: [Notes]
    """
    try:
        username = request.args.get('username')
        if not username:
            return error_response("Необходимо имя пользователя")
        user_id = get_user_id_by_username(username)
        if not user_id:
            return error_response("Пользователь не найден", 404)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT id, note_text, remind_at, created_at, is_completed
               FROM voice_notes
               WHERE user_id = %s AND is_completed = FALSE
               ORDER BY created_at DESC""",
            (user_id,),
        )
        notes = [{
            "id": r[0], "note_text": r[1],
            "remind_at": r[2].strftime("%Y-%m-%d %H:%M:%S") if r[2] else None,
            "created_at": r[3].strftime("%Y-%m-%d %H:%M:%S"),
            "is_completed": r[4],
        } for r in cur.fetchall()]
        cur.close()
        conn.close()
        return success_response(notes=notes, count=len(notes))
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/update_note', methods=['POST'])
def update_note():
    """Обновить заметку
    ---
    tags: [Notes]
    """
    try:
        note_id = request.form.get('note_id')
        note_text = request.form.get('note_text')
        remind_at_str = request.form.get('remind_at')
        remind_text = request.form.get('remind_text')

        if not note_id:
            return error_response("Необходим ID заметки")

        conn = get_db_connection()
        cur = conn.cursor()

        if note_text:
            cur.execute("UPDATE voice_notes SET note_text = %s WHERE id = %s",
                        (note_text, note_id))

        if remind_at_str:
            try:
                remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
                cur.execute("UPDATE voice_notes SET remind_at = %s WHERE id = %s",
                            (remind_at, note_id))
            except ValueError:
                return error_response("Неверный формат времени")
        elif remind_text:
            remind_at = natural_time_parser.parse(remind_text)
            if remind_at:
                cur.execute("UPDATE voice_notes SET remind_at = %s WHERE id = %s",
                            (remind_at, note_id))

        conn.commit()
        cur.close()
        conn.close()
        return success_response(message="Заметка обновлена")
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/delete_note', methods=['POST'])
def delete_note():
    """Удалить заметку
    ---
    tags: [Notes]
    """
    try:
        note_id = request.form.get('note_id')
        if not note_id:
            return error_response("Необходим ID заметки")
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM voice_notes WHERE id = %s", (note_id,))
        conn.commit()
        cur.close()
        conn.close()
        return success_response(message="Заметка удалена")
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/complete_note', methods=['POST'])
def complete_note():
    """Отметить заметку как выполненную
    ---
    tags: [Notes]
    """
    try:
        note_id = request.form.get('note_id')
        if not note_id:
            return error_response("Необходим ID заметки")
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE voice_notes SET is_completed = TRUE WHERE id = %s", (note_id,))
        conn.commit()
        cur.close()
        conn.close()
        return success_response(message="Заметка отмечена как выполненная")
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/check_reminders', methods=['GET'])
def check_reminders():
    """Проверка активных напоминаний
    ---
    tags: [Notes]
    """
    try:
        username = request.args.get('username')
        if not username:
            return error_response("Необходимо имя пользователя")
        user_id = get_user_id_by_username(username)
        if not user_id:
            return error_response("Пользователь не найден", 404)

        conn = get_db_connection()
        cur = conn.cursor()
        one_minute_later = datetime.now(TIMEZONE) + timedelta(minutes=1)
        cur.execute(
            """SELECT id, note_text, remind_at
               FROM voice_notes
               WHERE user_id = %s
                 AND remind_at IS NOT NULL
                 AND remind_at <= %s
                 AND is_completed = FALSE
               ORDER BY remind_at ASC""",
            (user_id, one_minute_later),
        )
        reminders = [{
            "id": r[0], "note_text": r[1],
            "remind_at": r[2].strftime("%Y-%m-%d %H:%M:%S"),
        } for r in cur.fetchall()]
        cur.close()
        conn.close()
        return success_response(reminders=reminders, count=len(reminders))
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# SOUND — WHISPER (субтитры)
# ═══════════════════════════════════════════════════════════════════════
@app.route('/transcribe', methods=['POST'])
def transcribe():
    """Транскрибация аудио в текст
    ---
    tags: [Sound]
    """
    temp_audio = temp_wav = None
    try:
        if 'audio' not in request.files:
            return error_response("Аудио не передано")

        lang = request.form.get('lang') or "ru"
        temp_audio = f"temp_transcribe_{uuid.uuid4()}.aac"
        request.files['audio'].save(temp_audio)
        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        if not temp_wav:
            return error_response("Ошибка конвертации аудио")

        segments, info = whisper_model.transcribe(
            temp_wav, language=lang,
            beam_size=1, best_of=1,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=400),
            without_timestamps=True,
            condition_on_previous_text=False,
        )

        text = " ".join(s.text.strip() for s in segments).strip()
        print(f"📝 Транскрибировано [{info.language}]: '{text}'")
        return jsonify({
            "status": "success", "text": text,
            "language": info.language,
            "confidence": round(info.language_probability, 2),
            "empty": len(text) == 0,
        })
    except Exception as e:
        print(f"❌ Ошибка транскрибации: {e}")
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_audio, temp_wav)


# ═══════════════════════════════════════════════════════════════════════
# SOUND — YAMNET (звуковые алерты)
# ═══════════════════════════════════════════════════════════════════════
SOUND_ALERTS = {
    "Siren":                              ("Сирена",              "danger"),
    "Civil defense siren":                ("Аварийная сирена",    "danger"),
    "Smoke detector":                     ("Пожарная тревога",    "danger"),
    "Fire alarm":                         ("Пожарная тревога",    "danger"),
    "Smoke alarm":                        ("Пожарная тревога",    "danger"),
    "Ambulance (siren)":                  ("Скорая помощь",       "danger"),
    "Police car (siren)":                 ("Полиция",             "danger"),
    "Fire engine, fire truck (siren)":    ("Пожарная машина",     "danger"),
    "Car alarm":                          ("Сигнализация авто",   "danger"),
    "Air horn, truck horn":               ("Гудок",               "danger"),
    "Vehicle horn, car horn, honking":    ("Автогудок",           "danger"),
    "Explosion":                          ("Взрыв",               "danger"),
    "Gunshot, gunfire":                   ("Выстрел",             "danger"),
    "Glass":                              ("Звон стекла",         "danger"),
    "Shatter":                            ("Бьющееся стекло",     "danger"),
    "Doorbell":                           ("Дверной звонок",      "warning"),
    "Ding-dong":                          ("Звонок",              "warning"),
    "Telephone bell ringing":             ("Телефонный звонок",   "warning"),
    "Ringtone":                           ("Рингтон",             "warning"),
    "Alarm clock":                        ("Будильник",           "warning"),
    "Beep, bleep":                        ("Сигнал",              "warning"),
    "Buzzer":                             ("Зуммер",              "warning"),
    "Microwave oven":                     ("Микроволновка",       "warning"),
    "Crying, sobbing":                    ("Плач",                "warning"),
    "Baby cry, infant cry":               ("Плач ребёнка",        "warning"),
    "Screaming":                          ("Крик",                "warning"),
    "Shout":                              ("Крик",                "warning"),
    "Yell":                               ("Окрик",               "warning"),
    "Bark":                               ("Лай собаки",          "warning"),
    "Dog":                                ("Собака",              "warning"),
    "Knock":                              ("Стук в дверь",        "info"),
    "Door":                               ("Звук двери",          "info"),
    "Slam":                               ("Хлопок двери",        "info"),
    "Applause":                           ("Аплодисменты",        "info"),
    "Cheering":                           ("Радостные крики",     "info"),
    "Laughter":                           ("Смех",                "info"),
    "Whistle":                            ("Свист",               "info"),
    "Cat":                                ("Кошка",               "info"),
    "Meow":                               ("Мяуканье",            "info"),
    "Water":                              ("Звук воды",           "info"),
    "Music":                              ("Музыка",              "info"),
}
SOUND_LEVEL_ORDER = {'danger': 0, 'warning': 1, 'info': 2}


def classify_audio_yamnet(wav_path):
    try:
        waveform, sample_rate = torchaudio.load(wav_path)
        if waveform.shape[0] > 1:
            waveform = waveform.mean(dim=0, keepdim=True)
        if sample_rate != 16000:
            waveform = T.Resample(orig_freq=sample_rate, new_freq=16000)(waveform)

        audio_np = waveform.squeeze().numpy().astype(np.float32)
        if len(audio_np) < 16000 * SOUND_CHUNK_MIN_SECONDS:
            print(f"⚠️ Аудио слишком короткое: {len(audio_np) / 16000:.2f}с")
            return []

        energy = float(np.sqrt(np.mean(audio_np ** 2)))
        if energy < SOUND_ENERGY_THRESHOLD:
            print(f"⚠️ Аудио слишком тихое (energy={energy:.4f})")
            return []

        scores, _, _ = yamnet_model(audio_np)
        mean_scores = scores.numpy().mean(axis=0)
        top_indices = np.argsort(mean_scores)[::-1][:10]

        print(f"🔊 Энергия: {energy:.4f}")
        print(f"   Топ классов YAMNet:")
        for idx in top_indices[:5]:
            print(f"     {yamnet_classes[idx]}: {mean_scores[idx]:.3f}")

        alerts, seen = [], set()
        for idx in top_indices:
            class_name = yamnet_classes[idx]
            score = float(mean_scores[idx])
            if score < SOUND_SCORE_THRESHOLD:
                continue
            for key, (ru_name, level) in SOUND_ALERTS.items():
                if key.lower() in class_name.lower():
                    if ru_name in seen:
                        continue
                    seen.add(ru_name)
                    alerts.append({
                        "name": ru_name, "level": level,
                        "score": round(score, 3), "class": class_name,
                    })
                    break

        alerts.sort(key=lambda a: SOUND_LEVEL_ORDER.get(a['level'], 3))
        print(f"🔊 Алертов обнаружено: {len(alerts)}")
        return alerts
    except Exception as e:
        print(f"❌ Ошибка классификатора: {e}")
        import traceback
        traceback.print_exc()
        return []


@app.route('/classify_sound', methods=['POST'])
def classify_sound():
    """Классификация звуков (YAMNet)
    ---
    tags: [Sound]
    """
    temp_audio = temp_wav = None
    try:
        if 'audio' not in request.files:
            return error_response("Аудио не передано")

        temp_audio = f"temp_sound_{uuid.uuid4()}.aac"
        request.files['audio'].save(temp_audio)
        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        if not temp_wav:
            return error_response("Ошибка конвертации")

        alerts = classify_audio_yamnet(temp_wav)
        has_danger = any(a['level'] == 'danger' for a in alerts)
        print(f"🔊 Звуков: {len(alerts)}, опасных: {has_danger}")

        return success_response(
            alerts=alerts,
            has_alert=len(alerts) > 0,
            has_danger=has_danger,
            count=len(alerts),
        )
    except Exception as e:
        print(f"❌ Ошибка classify_sound: {e}")
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_audio, temp_wav)


# ═══════════════════════════════════════════════════════════════════════
# FACES (DeepFace + Facenet)
# ═══════════════════════════════════════════════════════════════════════
def clear_face_cache(user_dir):
    for f in os.listdir(user_dir):
        if f.endswith('.pkl'):
            try:
                os.remove(os.path.join(user_dir, f))
                print(f"🗑️ Удалён кэш: {f}")
            except Exception:
                pass


def _safe_username(username):
    if not username or not re.match(r'^[a-zA-Z0-9_]+$', username):
        return 'default'
    return username


@app.route('/register_face', methods=['POST'])
def register_face():
    """Регистрация лица знакомого
    ---
    tags: [Faces]
    """
    temp_path = None
    try:
        if 'photo' not in request.files or 'name' not in request.form:
            return error_response("Необходимо фото и имя")

        name = request.form['name'].strip().replace(' ', '_')
        username = _safe_username(request.form.get('username', 'default'))

        if not re.match(r'^[a-zA-Z0-9_]+$', name):
            return error_response(
                "Имя должно быть на английском. Используйте только латинские буквы "
                "(например: Mama, Alex, Brother)"
            )

        user_dir = os.path.join(FACES_DIR, username)
        os.makedirs(user_dir, exist_ok=True)

        temp_path = f"temp_face_{uuid.uuid4()}.jpg"
        request.files['photo'].save(temp_path)

        try:
            faces = DeepFace.extract_faces(
                temp_path, detector_backend=FACE_DETECTOR,
                enforce_detection=True, align=True,
            )
            print(f"✅ Найдено лиц на фото: {len(faces)}")
        except Exception as e:
            print(f"❌ Лицо не обнаружено: {e}")
            return error_response(
                "Лицо не обнаружено на фото. Сделайте фото так, чтобы лицо было хорошо видно"
            )

        shutil.copy(temp_path, os.path.join(user_dir, f"{name}.jpg"))
        clear_face_cache(user_dir)
        print(f"✅ Лицо зарегистрировано: {name} для {username}")
        return success_response(message=f"Лицо {name} зарегистрировано", name=name)
    except Exception as e:
        print(f"❌ Ошибка регистрации лица: {e}")
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_path)


@app.route('/recognize_face', methods=['POST'])
def recognize_face():
    """Распознавание лица на кадре
    ---
    tags: [Faces]
    """
    temp_path = None
    try:
        frame, err = _read_frame_from_request()
        if err:
            return error_response(err)

        username = _safe_username(request.form.get('username', 'default'))
        user_dir = os.path.join(FACES_DIR, username)
        photos = ([f for f in os.listdir(user_dir)
                   if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
                  if os.path.exists(user_dir) else [])

        if not photos:
            return success_response(recognized=False, message="Нет зарегистрированных лиц")

        print(f"🔎 Ищу среди {len(photos)} зарегистрированных лиц...")
        temp_path = f"temp_recognize_{uuid.uuid4()}.jpg"
        cv2.imwrite(temp_path, frame)

        try:
            detected = DeepFace.extract_faces(
                img_path=temp_path, detector_backend=FACE_DETECTOR,
                enforce_detection=False, align=True,
            )
            good = [f for f in detected if f.get('confidence', 0) > 0.9]
            print(f"👤 На кадре лиц: {len(detected)}, уверенных: {len(good)}")
        except Exception as e:
            print(f"⚠️ Не удалось проверить лица: {e}")
            good = []

        if not good:
            return success_response(
                recognized=False, name=None,
                message="Лицо не видно. Поверните камеру к лицу",
            )

        results = DeepFace.find(
            img_path=temp_path, db_path=user_dir,
            model_name=FACE_MODEL, distance_metric=FACE_METRIC,
            enforce_detection=False, detector_backend=FACE_DETECTOR,
            silent=True, align=True,
        )
        print(f"🔍 DeepFace вернул {len(results) if results else 0} наборов")

        if results and len(results) > 0 and len(results[0]) > 0:
            df = results[0]
            print(f"   В таблице {len(df)} совпадений")

            best = df.iloc[0]
            name = os.path.splitext(os.path.basename(best['identity']))[0].replace('_', ' ')

            distance = 1.0
            for col in df.columns:
                if 'distance' in col.lower() or '_cosine' in col.lower() or '_euclidean' in col.lower():
                    try:
                        distance = float(best[col])
                        print(f"   📏 Дистанция из '{col}' = {distance:.4f}")
                        break
                    except Exception:
                        continue

            print(f"📊 Лучшее: {name}, distance={distance:.4f}, threshold={FACE_THRESHOLD}")
            if distance < FACE_THRESHOLD:
                confidence = round(max(0.0, 1.0 - distance), 2)
                print(f"✅ РАСПОЗНАН: {name} (уверенность: {confidence})")
                return success_response(
                    recognized=True, name=name,
                    distance=distance, confidence=confidence,
                    message=f"Перед вами {name}",
                )
            print(f"❌ Дистанция {distance:.4f} > порога {FACE_THRESHOLD} — незнакомец")

        return success_response(recognized=False, name=None, message="Незнакомый человек")
    except Exception as e:
        print(f"❌ Ошибка распознавания лица: {e}")
        return error_response(str(e), 500)
    finally:
        safe_remove(temp_path)


@app.route('/list_faces', methods=['GET'])
def list_faces():
    """Список зарегистрированных лиц
    ---
    tags: [Faces]
    """
    try:
        username = _safe_username(request.args.get('username', 'default'))
        user_dir = os.path.join(FACES_DIR, username)
        if not os.path.exists(user_dir):
            return success_response(faces=[], count=0)
        faces = [
            os.path.splitext(f)[0].replace('_', ' ')
            for f in os.listdir(user_dir)
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ]
        return success_response(faces=faces, count=len(faces))
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/delete_face', methods=['POST'])
def delete_face():
    """Удалить лицо из базы
    ---
    tags: [Faces]
    """
    try:
        name = request.form.get('name', '').strip().replace(' ', '_')
        username = _safe_username(request.form.get('username', 'default'))
        user_dir = os.path.join(FACES_DIR, username)
        path = os.path.join(user_dir, f"{name}.jpg")
        if os.path.exists(path):
            os.remove(path)
            clear_face_cache(user_dir)
            return success_response(message=f"{name} удалён")
        return error_response("Лицо не найдено", 404)
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# TRUSTED CONTACTS
# ═══════════════════════════════════════════════════════════════════════
@app.route('/get_contacts', methods=['GET'])
def get_contacts():
    """Список доверенных контактов
    ---
    tags: [General]
    """
    try:
        user_id = get_user_id_by_username(request.args.get('username'))
        if not user_id:
            return success_response(contacts=[])
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT id, name, phone, relation, is_primary
               FROM trusted_contacts
               WHERE user_id = %s
               ORDER BY is_primary DESC""",
            (user_id,),
        )
        contacts = [{
            "id": r[0], "name": r[1], "phone": r[2],
            "relation": r[3], "is_primary": r[4],
        } for r in cur.fetchall()]
        cur.close()
        conn.close()
        return success_response(contacts=contacts)
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/add_contact', methods=['POST'])
def add_contact():
    """Добавить контакт
    ---
    tags: [General]
    """
    try:
        user_id = get_user_id_by_username(request.form.get('username'))
        if not user_id:
            return error_response("Пользователь не найден", 404)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO trusted_contacts (user_id, name, phone, relation, is_primary)
               VALUES (%s, %s, %s, %s, %s) RETURNING id""",
            (
                user_id,
                request.form.get('name'),
                request.form.get('phone'),
                request.form.get('relation', ''),
                request.form.get('is_primary', 'false').lower() == 'true',
            ),
        )
        contact_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()
        return success_response(contact_id=contact_id)
    except Exception as e:
        return error_response(str(e), 500)


@app.route('/delete_contact', methods=['POST'])
def delete_contact():
    """Удалить контакт
    ---
    tags: [General]
    """
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM trusted_contacts WHERE id = %s",
                    (request.form.get('contact_id'),))
        conn.commit()
        cur.close()
        conn.close()
        return success_response()
    except Exception as e:
        return error_response(str(e), 500)


# ═══════════════════════════════════════════════════════════════════════
# АНОМАЛИИ ПОВЕДЕНИЯ (Autoencoder)
# ═══════════════════════════════════════════════════════════════════════
class BehaviorAutoencoder(nn.Module):
    """Автокодировщик: учится восстанавливать "обычные" паттерны.
    Большая ошибка восстановления → аномалия.
    """
    def __init__(self, input_dim=INPUT_DIM, hidden_dim=HIDDEN_DIM, bottleneck=BOTTLENECK_DIM):
        super().__init__()
        self.encoder = nn.Sequential(
            nn.Linear(input_dim, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, bottleneck), nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.Linear(bottleneck, hidden_dim), nn.ReLU(),
            nn.Linear(hidden_dim, input_dim), nn.Sigmoid(),
        )

    def forward(self, x):
        return self.decoder(self.encoder(x))


def action_to_vector(feature, hour, day_of_week, session_duration):
    vec = np.zeros(INPUT_DIM, dtype=np.float32)
    if feature in FEATURE_TO_INDEX:
        vec[FEATURE_TO_INDEX[feature]] = 1.0
    vec[N_FEATURES] = hour / 23.0
    vec[N_FEATURES + 1] = day_of_week / 6.0
    vec[N_FEATURES + 2] = min(session_duration / 600.0, 1.0)
    return vec


def _model_paths(username):
    return (os.path.join(MODELS_DIR, f"{username}.pt"),
            os.path.join(MODELS_DIR, f"{username}.meta"))


def load_user_model(username):
    model_path, meta_path = _model_paths(username)
    if not os.path.exists(model_path) or not os.path.exists(meta_path):
        return None, None
    try:
        model = BehaviorAutoencoder()
        model.load_state_dict(torch.load(model_path))
        model.eval()
        with open(meta_path, 'rb') as f:
            return model, pickle.load(f)
    except Exception as e:
        print(f"❌ Ошибка загрузки модели {username}: {e}")
        return None, None


def save_user_model(username, model, threshold, n_samples):
    model_path, meta_path = _model_paths(username)
    torch.save(model.state_dict(), model_path)
    with open(meta_path, 'wb') as f:
        pickle.dump({
            'threshold': float(threshold),
            'n_samples': int(n_samples),
            'trained_at': datetime.now(TIMEZONE).isoformat(),
        }, f)


def get_user_actions(username, limit=500):
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT feature, hour, day_of_week, session_duration
               FROM user_actions
               WHERE username = %s
               ORDER BY created_at DESC
               LIMIT %s""",
            (username, limit),
        )
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"❌ Ошибка получения действий: {e}")
        return []


def train_anomaly_model(username, epochs=50):
    actions = get_user_actions(username, limit=500)
    if len(actions) < 10:
        return False, f"Недостаточно данных: {len(actions)}/10", None

    X = np.array([action_to_vector(*a) for a in actions], dtype=np.float32)
    X_tensor = torch.from_numpy(X)

    model = BehaviorAutoencoder()
    optimizer = optim.Adam(model.parameters(), lr=0.01)
    criterion = nn.MSELoss()

    print(f"🧠 Обучение модели для {username} ({len(actions)} действий)...")
    model.train()
    for epoch in range(epochs):
        optimizer.zero_grad()
        loss = criterion(model(X_tensor), X_tensor)
        loss.backward()
        optimizer.step()
        if (epoch + 1) % 10 == 0:
            print(f"   Epoch {epoch + 1}/{epochs}, loss={loss.item():.4f}")

    model.eval()
    with torch.no_grad():
        errors = ((X_tensor - model(X_tensor)) ** 2).mean(dim=1).numpy()
    threshold = float(errors.mean() + 2 * errors.std())

    save_user_model(username, model, threshold, len(actions))
    print(f"✅ Модель обучена. Threshold: {threshold:.4f}, samples: {len(actions)}")
    return True, f"Модель обучена на {len(actions)} действиях", threshold


@app.route('/log_action', methods=['POST'])
def log_action():
    """Логирует действие пользователя для обучения нейросети
    ---
    tags: [Anomaly]
    """
    try:
        username = request.form.get('username', '').strip()
        feature = request.form.get('feature', '').strip()
        session_duration = int(request.form.get('session_duration', 0))

        if not username or not feature:
            return error_response("Необходимо username и feature")
        if feature not in TRACKED_FEATURES:
            return error_response(f"Неизвестная фича: {feature}")

        now = datetime.now(TIMEZONE)
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO user_actions (username, feature, hour, day_of_week, session_duration)
               VALUES (%s, %s, %s, %s, %s)""",
            (username, feature, now.hour, now.weekday(), session_duration),
        )
        conn.commit()
        cur.close()
        conn.close()
        return success_response()
    except Exception as e:
        print(f"❌ Ошибка log_action: {e}")
        return error_response(str(e), 500)


@app.route('/check_anomaly', methods=['POST'])
def check_anomaly():
    """Проверяет, является ли действие аномальным
    ---
    tags: [Anomaly]
    """
    try:
        username = request.form.get('username', '').strip()
        feature = request.form.get('feature', '').strip()
        session_duration = int(request.form.get('session_duration', 0))

        if not username or not feature:
            return error_response("Необходимо username и feature")

        model, meta = load_user_model(username)
        if model is None:
            return jsonify({
                "status": "no_model",
                "message": "Модель ещё не обучена. Накапливайте данные.",
            })

        now = datetime.now(TIMEZONE)
        vec = action_to_vector(feature, now.hour, now.weekday(), session_duration)
        x = torch.from_numpy(vec).unsqueeze(0)

        with torch.no_grad():
            error = ((x - model(x)) ** 2).mean().item()

        threshold = meta['threshold']
        is_anomaly = error > threshold
        anomaly_score = error / threshold if threshold > 0 else 0

        if is_anomaly:
            try:
                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute(
                    """INSERT INTO anomaly_log
                       (username, feature, session_duration, error, threshold, anomaly_score)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (username, feature, session_duration,
                     float(error), float(threshold), float(anomaly_score)),
                )
                conn.commit()
                cur.close()
                conn.close()
                print(f"💾 Аномалия сохранена в БД: {username}/{feature}")
            except Exception as e:
                print(f"⚠️ Не удалось сохранить аномалию: {e}")

        print(f"🔍 Аномалия для {username}: error={error:.4f}, "
              f"threshold={threshold:.4f}, anomaly={is_anomaly}")

        return success_response(
            is_anomaly=bool(is_anomaly),
            error=float(error),
            threshold=float(threshold),
            anomaly_score=float(anomaly_score),
            n_samples=meta.get('n_samples', 0),
            message=("Аномальное поведение обнаружено" if is_anomaly
                     else "Поведение в норме"),
        )
    except Exception as e:
        print(f"❌ Ошибка check_anomaly: {e}")
        return error_response(str(e), 500)


@app.route('/train_anomaly_model', methods=['POST'])
def train_anomaly_model_endpoint():
    """Обучить/переобучить модель аномалий
    ---
    tags: [Anomaly]
    """
    try:
        username = request.form.get('username', '').strip()
        if not username:
            return error_response("Необходимо username")

        success, message, threshold = train_anomaly_model(username)
        if not success:
            return jsonify({"status": "fail", "message": message})
        return success_response(message=message, threshold=threshold)
    except Exception as e:
        print(f"❌ Ошибка обучения: {e}")
        return error_response(str(e), 500)


@app.route('/get_anomaly_history', methods=['GET'])
def get_anomaly_history():
    """История обнаруженных аномалий
    ---
    tags: [Anomaly]
    """
    try:
        username = request.args.get('username', '').strip()
        if not username:
            return error_response("Необходим username")
        limit = int(request.args.get('limit', 50))

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT id, feature, session_duration, error, threshold,
                      anomaly_score, detected_at
               FROM anomaly_log
               WHERE username = %s
               ORDER BY detected_at DESC
               LIMIT %s""",
            (username, limit),
        )
        anomalies = [{
            "id": r[0], "feature": r[1], "session_duration": r[2],
            "error": float(r[3]), "threshold": float(r[4]),
            "anomaly_score": float(r[5]),
            "detected_at": r[6].strftime("%Y-%m-%d %H:%M:%S"),
        } for r in cur.fetchall()]
        cur.close()
        conn.close()
        return success_response(anomalies=anomalies, count=len(anomalies))
    except Exception as e:
        print(f"❌ Ошибка get_anomaly_history: {e}")
        return error_response(str(e), 500)


@app.route('/get_user_stats', methods=['GET'])
def get_user_stats():
    """Статистика использования приложения
    ---
    tags: [Anomaly]
    """
    try:
        username = request.args.get('username', '').strip()
        if not username:
            return error_response("Необходимо username")

        conn = get_db_connection()
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) FROM user_actions WHERE username = %s",
                    (username,))
        total = cur.fetchone()[0]

        cur.execute(
            """SELECT feature, COUNT(*) as cnt
               FROM user_actions
               WHERE username = %s
               GROUP BY feature
               ORDER BY cnt DESC
               LIMIT 5""",
            (username,),
        )
        top_features = [{"feature": r[0], "count": r[1]} for r in cur.fetchall()]

        cur.execute(
            """SELECT COUNT(*) FROM user_actions
               WHERE username = %s
                 AND created_at > NOW() - INTERVAL '7 days'""",
            (username,),
        )
        last_week = cur.fetchone()[0]
        cur.close()
        conn.close()

        _, meta = load_user_model(username)
        model_info = None
        if meta:
            model_info = {
                "trained_at": meta.get('trained_at'),
                "n_samples": meta.get('n_samples'),
                "threshold": meta.get('threshold'),
            }

        return success_response(
            total_actions=total,
            last_week_actions=last_week,
            top_features=top_features,
            model_info=model_info,
            ready_to_train=total >= 10,
        )
    except Exception as e:
        return error_response(str(e), 500)


print("✅ Модуль обнаружения аномалий поведения готов")


# ═══════════════════════════════════════════════════════════════════════
# ЗАПУСК
# ═══════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🚀 BLIND ASSISTANT SERVER v21")
    print("=" * 70)
    print("✅ Timezone = UTC+5 (Казахстан)")
    print("✅ YOLO детекция 600+ объектов")
    print("✅ Whisper субтитры")
    print("✅ YAMNet звуковые алерты (521 класс)")
    print("✅ OCR (EasyOCR)")
    print("✅ Распознавание лиц (Facenet)")
    print("✅ Голосовая регистрация (таблица users)")
    print("✅ Текстовая регистрация (таблица text_users)")
    print(f"✅ Swagger UI: http://localhost:5000/docs/")
    print("=" * 70)
    app.run(host='0.0.0.0', port=5000, debug=False,
            use_reloader=False, threaded=True)