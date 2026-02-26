# # # # # import os
# # # # # import uuid
# # # # # import cv2
# # # # # import numpy as np
# # # # # import psycopg2
# # # # # from flask import Flask, request, jsonify, send_file
# # # # # from ultralytics import YOLO
# # # # # import wave
# # # # # import hashlib
# # # # # import base64
# # # # # # import pytesseract  # ЗАКОММЕНТИРОВАНО
# # # # # from gtts import gTTS
# # # # # import re
# # # # # from datetime import datetime
# # # # # from pydub import AudioSegment
# # # # # from langdetect import detect, LangDetectException

# # # # # # pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'  # ЗАКОММЕНТИРОВАНО

# # # # # # Проверка Tesseract - ЗАКОММЕНТИРОВАНО
# # # # # # try:
# # # # # #     print("🔍 Проверка Tesseract OCR...")
# # # # # #     version = pytesseract.get_tesseract_version()
# # # # # #     print(f"✅ Tesseract версия: {version}")
# # # # # # except Exception as e:
# # # # # #     print(f"❌ Ошибка Tesseract: {e}")

# # # # # # --- Конфигурация ---
# # # # # DB_NAME = "blind_app"
# # # # # DB_USER = "postgres"
# # # # # DB_PASSWORD = "12345"
# # # # # DB_HOST = "localhost"

# # # # # app = Flask(__name__)

# # # # # @app.after_request
# # # # # def after_request(response):
# # # # #     response.headers.add('Access-Control-Allow-Origin', '*')
# # # # #     response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
# # # # #     response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
# # # # #     return response

# # # # # def get_db_connection():
# # # # #     return psycopg2.connect(
# # # # #         dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
# # # # #     )

# # # # # # --- ВРЕМЯ ---
# # # # # class TimeService:
# # # # #     def get_current_time(self):
# # # # #         now = datetime.now()
# # # # #         hours = now.hour
# # # # #         minutes = now.minute
        
# # # # #         if minutes == 1:
# # # # #             min_word = "минута"
# # # # #         elif 2 <= minutes <= 4:
# # # # #             min_word = "минуты"
# # # # #         else:
# # # # #             min_word = "минут"
        
# # # # #         if hours == 1 or hours == 21:
# # # # #             hour_word = "час"
# # # # #         elif 2 <= hours <= 4 or 22 <= hours <= 24:
# # # # #             hour_word = "часа"
# # # # #         else:
# # # # #             hour_word = "часов"
        
# # # # #         time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"
# # # # #         return {'time': time_str, 'hour': hours, 'minute': minutes}

# # # # # time_service = TimeService()

# # # # # # --- АНАЛИЗ ЦВЕТОВ ---
# # # # # class ColorAnalyzer:
# # # # #     def __init__(self):
# # # # #         self.color_names = {
# # # # #             'красный': ([0, 100, 100], [10, 255, 255]),
# # # # #             'оранжевый': ([10, 100, 100], [25, 255, 255]),
# # # # #             'желтый': ([25, 100, 100], [35, 255, 255]),
# # # # #             'зеленый': ([35, 100, 100], [85, 255, 255]),
# # # # #             'голубой': ([85, 100, 100], [100, 255, 255]),
# # # # #             'синий': ([100, 100, 100], [130, 255, 255]),
# # # # #             'фиолетовый': ([130, 100, 100], [160, 255, 255]),
# # # # #             'розовый': ([160, 100, 100], [170, 255, 255]),
# # # # #             'белый': ([0, 0, 200], [180, 30, 255]),
# # # # #             'серый': ([0, 0, 50], [180, 30, 200]),
# # # # #             'черный': ([0, 0, 0], [180, 255, 50])
# # # # #         }
    
# # # # #     def analyze_colors(self, frame):
# # # # #         try:
# # # # #             hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
# # # # #             detected_colors = []
            
# # # # #             for color_name, (lower, upper) in self.color_names.items():
# # # # #                 mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
# # # # #                 percentage = (np.sum(mask > 0) / mask.size) * 100
                
# # # # #                 if percentage > 5:
# # # # #                     detected_colors.append({'color': color_name, 'percentage': round(percentage, 1)})
            
# # # # #             detected_colors.sort(key=lambda x: x['percentage'], reverse=True)
# # # # #             return detected_colors[:3]
# # # # #         except:
# # # # #             return []
    
# # # # #     def get_brightness_level(self, frame):
# # # # #         try:
# # # # #             gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
# # # # #             avg_brightness = np.mean(gray)
            
# # # # #             if avg_brightness < 50:
# # # # #                 return "очень темно"
# # # # #             elif avg_brightness < 100:
# # # # #                 return "темно"
# # # # #             elif avg_brightness < 150:
# # # # #                 return "нормальное освещение"
# # # # #             elif avg_brightness < 200:
# # # # #                 return "светло"
# # # # #             else:
# # # # #                 return "очень светло"
# # # # #         except:
# # # # #             return "не определено"

# # # # # color_analyzer = ColorAnalyzer()

# # # # # # --- ВИЗУАЛИЗАЦИЯ ---
# # # # # class ObjectVisualizer:
# # # # #     def __init__(self):
# # # # #         self.font = cv2.FONT_HERSHEY_SIMPLEX
    
# # # # #     def draw_detections(self, frame, detections, ocr_data=None):
# # # # #         try:
# # # # #             annotated_frame = frame.copy()
            
# # # # #             for det in detections:
# # # # #                 bbox = det['bbox']
# # # # #                 label_en = det['label']
# # # # #                 label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# # # # #                 distance = det.get('distance_m')
# # # # #                 priority = det.get('priority', False)
                
# # # # #                 color = (0, 255, 0)
# # # # #                 thickness = 3 if priority else 2
                
# # # # #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
                
# # # # #                 text = f"{label_ru} - {distance:.1f}м" if distance else f"{label_ru}"
                
# # # # #                 (text_width, text_height), _ = cv2.getTextSize(text, self.font, 0.7, 2)
# # # # #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - text_height - 10),
# # # # #                             (bbox[0] + text_width + 10, bbox[1]), color, -1)
                
# # # # #                 cv2.putText(annotated_frame, text, (bbox[0] + 5, bbox[1] - 5),
# # # # #                           self.font, 0.7, (0, 0, 0), 2)
            
# # # # #             # OCR визуализация закомментирована
# # # # #             # if ocr_data and ocr_data.get('has_text'):
# # # # #             #     cv2.rectangle(annotated_frame, (10, 10), (300, 55), (0, 255, 0), -1)
# # # # #             #     cv2.putText(annotated_frame, "Текст обнаружен", (15, 30), self.font, 0.7, (0, 0, 0), 2)
            
# # # # #             return annotated_frame
# # # # #         except:
# # # # #             return frame

# # # # # object_visualizer = ObjectVisualizer()

# # # # # # --- МУЛЬТИЯЗЫЧНАЯ ОЗВУЧКА ---
# # # # # class MultilingualTTS:
# # # # #     def __init__(self):
# # # # #         self.cache_dir = "audio_cache"
# # # # #         if not os.path.exists(self.cache_dir):
# # # # #             os.makedirs(self.cache_dir)
    
# # # # #     def detect_language(self, text):
# # # # #         """Определяет язык текста"""
# # # # #         try:
# # # # #             text_clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
# # # # #             if len(text_clean) < 3:
# # # # #                 return 'ru'
            
# # # # #             # Проверяем наличие кириллицы
# # # # #             cyrillic_count = len(re.findall(r'[а-яА-ЯЁё]', text_clean))
# # # # #             latin_count = len(re.findall(r'[a-zA-Z]', text_clean))
            
# # # # #             if cyrillic_count > latin_count:
# # # # #                 return 'ru'
# # # # #             elif latin_count > cyrillic_count:
# # # # #                 return 'en'
            
# # # # #             lang = detect(text_clean)
# # # # #             return 'en' if lang == 'en' else 'ru'
# # # # #         except:
# # # # #             return 'ru'
    
# # # # #     def text_to_speech(self, text, lang=None):
# # # # #         """Озвучивает текст с автоопределением языка"""
# # # # #         try:
# # # # #             if lang is None:
# # # # #                 lang = self.detect_language(text)
            
# # # # #             text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
# # # # #             audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
            
# # # # #             if os.path.exists(audio_path):
# # # # #                 return audio_path
            
# # # # #             tts = gTTS(text=text, lang=lang, slow=False)
# # # # #             tts.save(audio_path)
# # # # #             return audio_path
# # # # #         except Exception as e:
# # # # #             print(f"Ошибка озвучки: {e}")
# # # # #             return None

# # # # # tts_engine = MultilingualTTS()

# # # # # # --- ГОЛОСОВАЯ БИОМЕТРИЯ ---
# # # # # class SimpleVoiceBiometrics:
# # # # #     def extract_mfcc_features(self, audio_path):
# # # # #         try:
# # # # #             with wave.open(audio_path, 'rb') as wav_file:
# # # # #                 sample_width = wav_file.getsampwidth()
# # # # #                 frame_rate = wav_file.getframerate()
# # # # #                 n_frames = wav_file.getnframes()
# # # # #                 frames = wav_file.readframes(n_frames)
                
# # # # #                 if sample_width == 2:
# # # # #                     audio_data = np.frombuffer(frames, dtype=np.int16)
# # # # #                 else:
# # # # #                     audio_data = np.frombuffer(frames, dtype=np.uint8)
# # # # #                     audio_data = audio_data.astype(np.float32) - 128
                
# # # # #                 audio_data = audio_data.astype(np.float32) / 32768.0
# # # # #                 features = self._simple_audio_features(audio_data, frame_rate)
# # # # #                 features_bytes = features.astype(np.float32).tobytes()
# # # # #                 features_b64 = base64.b64encode(features_bytes).decode('utf-8')
# # # # #                 return features_b64
# # # # #         except Exception as e:
# # # # #             print(f"Ошибка извлечения характеристик: {e}")
# # # # #             return None
    
# # # # #     def _simple_audio_features(self, audio_data, sample_rate):
# # # # #         features = []
# # # # #         features.append(np.mean(audio_data ** 2))
# # # # #         features.append(np.std(audio_data))
# # # # #         features.append(np.max(np.abs(audio_data)))
        
# # # # #         fft = np.fft.fft(audio_data)
# # # # #         fft_magnitude = np.abs(fft[:len(fft)//2])
        
# # # # #         bands = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]
# # # # #         freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)[:len(audio_data)//2]
        
# # # # #         for low, high in bands:
# # # # #             mask = (freqs >= low) & (freqs < high)
# # # # #             if np.any(mask):
# # # # #                 features.append(np.mean(fft_magnitude[mask]))
# # # # #             else:
# # # # #                 features.append(0.0)
        
# # # # #         return np.array(features)
    
# # # # #     def compare_voice_features(self, features1_b64, features2_b64):
# # # # #         try:
# # # # #             features1_bytes = base64.b64decode(features1_b64)
# # # # #             features2_bytes = base64.b64decode(features2_b64)
            
# # # # #             features1 = np.frombuffer(features1_bytes, dtype=np.float32)
# # # # #             features2 = np.frombuffer(features2_bytes, dtype=np.float32)
            
# # # # #             min_len = min(len(features1), len(features2))
# # # # #             features1 = features1[:min_len]
# # # # #             features2 = features2[:min_len]
            
# # # # #             distance = np.linalg.norm(features1 - features2)
# # # # #             max_distance = np.linalg.norm(features1) + np.linalg.norm(features2)
# # # # #             similarity = 1.0 - (distance / (max_distance + 1e-8))
# # # # #             return float(max(0.0, min(1.0, similarity)))
# # # # #         except:
# # # # #             return 0.0

# # # # # voice_biometrics = SimpleVoiceBiometrics()

# # # # # # --- КОМАНДЫ ---
# # # # # class VoiceCommandRecognizer:
# # # # #     def __init__(self):
# # # # #         self.commands = {
# # # # #             'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
# # # # #             'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу', 'что впереди', 'анализ', 'scan'],
# # # # #             'время': ['время', 'который час', 'сколько времени', 'time'],
# # # # #             # КОМАНДЫ ЧИТАТЬ И ДЕНЬГИ ЗАКОММЕНТИРОВАНЫ
# # # # #             # 'читать': ['читать', 'читай', 'прочитай', 'текст', 'что написано', 'read'],
# # # # #             # 'деньги': ['деньги', 'распознать деньги', 'сколько денег', 'какая купюра', 'купюра', 'тенге', 'money']
# # # # #         }
    
# # # # #     def recognize_command(self, text):
# # # # #         if not text:
# # # # #             return None
        
# # # # #         text = text.lower().strip()
# # # # #         noise = ['слушаю', 'команду', 'команда', 'пожалуйста']
# # # # #         for n in noise:
# # # # #             text = text.replace(n, '')
# # # # #         text = ' '.join(text.split())
        
# # # # #         print(f"🎤 Анализ: '{text}'")
        
# # # # #         for cmd_type, keywords in self.commands.items():
# # # # #             for keyword in keywords:
# # # # #                 if keyword in text or text in keyword:
# # # # #                     print(f"✅ Команда: {cmd_type}")
# # # # #                     return cmd_type
        
# # # # #         print(f"❌ Не распознано")
# # # # #         return None

# # # # # voice_command_recognizer = VoiceCommandRecognizer()

# # # # # # --- КОНВЕРТЕР АУДИО ---
# # # # # class AudioConverter:
# # # # #     def convert_aac_to_wav(self, aac_path):
# # # # #         try:
# # # # #             audio = AudioSegment.from_file(aac_path, format="aac")
# # # # #             wav_path = aac_path.replace('.aac', '.wav')
# # # # #             audio.export(wav_path, format="wav")
# # # # #             return wav_path
# # # # #         except Exception as e:
# # # # #             print(f"Ошибка конвертации: {e}")
# # # # #             return None

# # # # # audio_converter = AudioConverter()

# # # # # # --- OCR КЛАСС ЗАКОММЕНТИРОВАН ---
# # # # # # class MultilingualTextRecognizer:
# # # # # #     def __init__(self):
# # # # # #         print("🔍 Инициализация простого OCR...")
# # # # # #     
# # # # # #     def extract_text(self, frame):
# # # # # #         # Весь код OCR закомментирован
# # # # # #         return {'text': '', 'language': 'ru', 'phones': [], 'has_text': False, 'length': 0}

# # # # # # text_recognizer = MultilingualTextRecognizer()

# # # # # # --- РАСПОЗНАВАНИЕ ДЕНЕГ ЗАКОММЕНТИРОВАНО ---
# # # # # # class FastMoneyRecognizer:
# # # # # #     def __init__(self):
# # # # # #         print("💰 Инициализация быстрого распознавателя тенге...")
# # # # # #         # Код закомментирован
# # # # # #     
# # # # # #     def recognize(self, frame):
# # # # # #         return {'has_money': False, 'description': 'Функция временно отключена'}

# # # # # # money_recognizer = FastMoneyRecognizer()

# # # # # # --- YOLO ---
# # # # # OBJECT_HEIGHTS = {
# # # # #     'person': 1.7, 'car': 1.5, 'chair': 1.0, 'bottle': 0.25,
# # # # #     'cup': 0.12, 'dog': 0.5, 'cat': 0.3, 'tv': 0.6, 'laptop': 0.02,
# # # # #     'traffic light': 5.0, 'stop sign': 2.0, 'bench': 0.8, 'book': 0.3,
# # # # #     'bicycle': 1.0, 'motorcycle': 1.2, 'bus': 3.0, 'truck': 3.0,
# # # # #     'table': 0.8, 'bed': 0.5, 'refrigerator': 1.8
# # # # # }

# # # # # OBJECT_TRANSLATIONS = {
# # # # #     # Люди и части тела
# # # # #     'person': 'человек', 'man': 'мужчина', 'woman': 'женщина', 'boy': 'мальчик', 'girl': 'девочка',
# # # # #     'human face': 'лицо человека', 'human hand': 'рука', 'human foot': 'нога', 'human ear': 'ухо',
# # # # #     'human nose': 'нос', 'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
    
# # # # #     # Транспорт
# # # # #     'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл', 'bus': 'автобус',
# # # # #     'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси', 'ambulance': 'скорая помощь',
# # # # #     'fire truck': 'пожарная машина', 'police car': 'полицейская машина',
# # # # #     'airplane': 'самолет', 'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
# # # # #     'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина', 'vehicle registration plate': 'номерной знак',
    
# # # # #     # Дорожные объекты
# # # # #     'traffic light': 'светофор', 'stop sign': 'знак стоп', 'parking meter': 'парковочный счетчик',
# # # # #     'street light': 'уличный фонарь', 'traffic sign': 'дорожный знак',
    
# # # # #     # Животные
# # # # #     'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь', 'cow': 'корова',
# # # # #     'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь', 'zebra': 'зебра', 'giraffe': 'жираф',
# # # # #     'rabbit': 'кролик', 'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
# # # # #     'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук', 'fish': 'рыба', 'chicken': 'курица',
    
# # # # #     # Еда и напитки
# # # # #     'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин', 'lemon': 'лимон',
# # # # #     'strawberry': 'клубника', 'grape': 'виноград', 'watermelon': 'арбуз', 'pear': 'груша',
# # # # #     'pineapple': 'ананас', 'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
# # # # #     'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца', 'hot dog': 'хот-дог',
# # # # #     'hamburger': 'гамбургер', 'cake': 'торт', 'cookie': 'печенье', 'donut': 'пончик',
# # # # #     'ice cream': 'мороженое', 'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино',
# # # # #     'beer': 'пиво', 'juice': 'сок', 'milk': 'молоко', 'bottle': 'бутылка',
    
# # # # #     # Посуда и кухня
# # # # #     'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка', 'fork': 'вилка',
# # # # #     'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан', 'wine glass': 'бокал',
# # # # #     'mug': 'кружка', 'pitcher': 'кувшин', 'microwave': 'микроволновка',
# # # # #     'oven': 'духовка', 'toaster': 'тостер', 'sink': 'раковина', 'refrigerator': 'холодильник',
# # # # #     'blender': 'блендер', 'kettle': 'чайник',
    
# # # # #     # Мебель
# # # # #     'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
# # # # #     'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
# # # # #     'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
    
# # # # #     # Электроника
# # # # #     'tv': 'телевизор', 'laptop': 'ноутбук', 'computer': 'компьютер',
# # # # #     'keyboard': 'клавиатура', 'mouse': 'мышь', 'remote': 'пульт',
# # # # #     'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
# # # # #     'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
    
# # # # #     # Одежда и аксессуары
# # # # #     'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
# # # # #     'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
# # # # #     'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
# # # # #     'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
    
# # # # #     # Спорт
# # # # #     'ball': 'мяч', 'football': 'футбольный мяч', 'basketball': 'баскетбольный мяч',
# # # # #     'tennis racket': 'теннисная ракетка', 'baseball bat': 'бейсбольная бита',
# # # # #     'baseball glove': 'бейсбольная перчатка', 'skateboard': 'скейтборд',
# # # # #     'surfboard': 'доска для серфинга', 'ski': 'лыжи', 'snowboard': 'сноуборд',
    
# # # # #     # Растения и природа
# # # # #     'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение', 'grass': 'трава',
# # # # #     'rose': 'роза', 'mushroom': 'гриб', 'fountain': 'фонтан',
    
# # # # #     # Здания и архитектура
# # # # #     'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
# # # # #     'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',
    
# # # # #     # Инструменты и предметы
# # # # #     'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
# # # # #     'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток', 'screwdriver': 'отвертка',
# # # # #     'wrench': 'гаечный ключ', 'toolbox': 'ящик для инструментов',
    
# # # # #     # Разное
# # # # #     'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
# # # # #     'basket': 'корзина', 'pillow': 'подушка', 'blanket': 'одеяло',
# # # # #     'towel': 'полотенце', 'candle': 'свеча', 'lamp': 'лампа',
# # # # #     'light': 'свет', 'mirror': 'зеркало', 'picture frame': 'рамка для фото',
# # # # #     'vase': 'ваза', 'curtain': 'штора', 'rug': 'ковер', 'carpet': 'ковер',
# # # # #     'ceiling': 'потолок', 'floor': 'пол', 'wall': 'стена',
# # # # #     'flag': 'флаг', 'balloon': 'воздушный шар', 'toy': 'игрушка',
# # # # #     'kite': 'воздушный змей', 'fireworks': 'фейерверк'
# # # # # }

# # # # # PRIORITY_OBJECTS = {
# # # # #     'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck', 
# # # # #     'traffic light', 'stop sign', 'dog', 'cat'
# # # # # }

# # # # # def estimate_distance(bbox, frame_height, object_label):
# # # # #     bbox_height_pixels = bbox[3] - bbox[1]
# # # # #     if bbox_height_pixels <= 0:
# # # # #         return None
# # # # #     FOCAL_LENGTH_PIXELS = 700
# # # # #     real_height = OBJECT_HEIGHTS.get(object_label, 1.0)
# # # # #     distance = (real_height * FOCAL_LENGTH_PIXELS) / bbox_height_pixels
# # # # #     return round(distance, 2)

# # # # # print("🔄 Загрузка YOLO...")
# # # # # model = YOLO('yolov5x-oiv7-fixed.pt')
# # # # # print("✅ YOLO готов")

# # # # # def detect_objects(frame):
# # # # #     try:
# # # # #         img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
# # # # #         # Используем максимальные параметры для 600+ объектов
# # # # #         results = model.predict(img_rgb, conf=0.25, iou=0.45, verbose=False, imgsz=640, max_det=100)[0]
        
# # # # #         detections = []
# # # # #         frame_height, frame_width = frame.shape[:2]

# # # # #         for r in results.boxes:
# # # # #             bbox = r.xyxy[0].cpu().numpy()
# # # # #             conf = float(r.conf[0])
# # # # #             cls_id = int(r.cls[0])
# # # # #             label = model.names[cls_id]
# # # # #             distance = estimate_distance(bbox, frame_height, label)
            
# # # # #             x_center = (bbox[0] + bbox[2]) / 2
# # # # #             y_center = (bbox[1] + bbox[3]) / 2
            
# # # # #             detections.append({
# # # # #                 "label": label,
# # # # #                 "confidence": conf,
# # # # #                 "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
# # # # #                 "distance_m": float(distance) if distance else None,
# # # # #                 "priority": label in PRIORITY_OBJECTS,
# # # # #                 "x_center": float(x_center),
# # # # #                 "y_center": float(y_center)
# # # # #             })
        
# # # # #         detections.sort(key=lambda x: (not x['priority'], x['distance_m'] if x['distance_m'] else 999))
# # # # #         print(f"🔍 Обнаружено: {len(detections)} объектов из 600+ классов")
# # # # #         return detections
# # # # #     except Exception as e:
# # # # #         print(f"❌ Ошибка YOLO: {e}")
# # # # #         return []

# # # # # def generate_obstacle_description(obstacles, ocr_data=None, colors=None, brightness=None):
# # # # #     descriptions = []
    
# # # # #     if brightness:
# # # # #         descriptions.append(f"{brightness}")
    
# # # # #     if colors and len(colors) > 0:
# # # # #         color_desc = " и ".join([c['color'] for c in colors[:2]])
# # # # #         descriptions.append(f"Основные цвета: {color_desc}")
    
# # # # #     # OCR описание закомментировано
# # # # #     # if ocr_data and ocr_data.get('has_text'):
# # # # #     #     text = ocr_data['text']
# # # # #     #     if text:
# # # # #     #         text_clean = ' '.join(text.split())
# # # # #     #         if len(text_clean) > 150:
# # # # #     #             descriptions.append(f"Текст: {text_clean[:150]}")
# # # # #     #         else:
# # # # #     #             descriptions.append(f"Текст: {text_clean}")
# # # # #     #     
# # # # #     #     if ocr_data.get('phones'):
# # # # #     #         descriptions.append(f"Телефоны: {', '.join(ocr_data['phones'])}")
    
# # # # #     if obstacles:
# # # # #         descriptions.append(f"Объектов: {len(obstacles)}")
        
# # # # #         for obs in obstacles[:10]:  # Показываем больше объектов
# # # # #             label_en = obs['label']
# # # # #             label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# # # # #             distance = obs.get('distance_m')
            
# # # # #             if distance:
# # # # #                 if distance < 1.0:
# # # # #                     dist_text = f"очень близко"
# # # # #                 elif distance < 2.0:
# # # # #                     dist_text = f"близко"
# # # # #                 else:
# # # # #                     dist_text = f"{int(distance)} метров"
# # # # #             else:
# # # # #                 dist_text = "расстояние неизвестно"
            
# # # # #             priority = "Внимание! " if obs.get('priority') else ""
# # # # #             descriptions.append(f"{priority}{label_ru}, {dist_text}")
        
# # # # #         if len(obstacles) > 10:
# # # # #             descriptions.append(f"и еще {len(obstacles) - 10} объектов")
# # # # #     else:
# # # # #         descriptions.append("Препятствий не обнаружено")
    
# # # # #     return ". ".join(descriptions)

# # # # # # --- ЭНДПОИНТЫ ---

# # # # # @app.route('/')
# # # # # def index():
# # # # #     return jsonify({
# # # # #         "status": "Blind Assistant Server v15 - ТОЛЬКО РАСПОЗНАВАНИЕ ОБЪЕКТОВ",
# # # # #         "features": [
# # # # #             "✅ Детекция 600+ объектов YOLO",
# # # # #             "✅ Голосовые команды",
# # # # #             "✅ Анализ цветов и яркости",
# # # # #             "⏸️ OCR временно отключен",
# # # # #             "⏸️ Распознавание денег временно отключено"
# # # # #         ]
# # # # #     })

# # # # # @app.route('/register_voice', methods=['POST'])
# # # # # def register_voice():
# # # # #     temp_audio = temp_wav = None
# # # # #     try:
# # # # #         if 'audio' not in request.files or 'username' not in request.form:
# # # # #             return jsonify({"error": "Необходимо аудио и имя"}), 400

# # # # #         username = request.form['username'].strip()
# # # # #         audio_file = request.files['audio']
        
# # # # #         temp_audio = f"temp_register_{uuid.uuid4()}.aac"
# # # # #         audio_file.save(temp_audio)
        
# # # # #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# # # # #         if not temp_wav:
# # # # #             return jsonify({"error": "Ошибка конвертации"}), 400
        
# # # # #         voice_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# # # # #         conn = get_db_connection()
# # # # #         cur = conn.cursor()
        
# # # # #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# # # # #         existing = cur.fetchone()
        
# # # # #         if existing:
# # # # #             cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s", (voice_features, username))
# # # # #             message = "Профиль обновлен"
# # # # #         else:
# # # # #             cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)", (username, voice_features))
# # # # #             message = "Профиль создан"
        
# # # # #         conn.commit()
# # # # #         cur.close()
# # # # #         conn.close()
        
# # # # #         return jsonify({"status": "success", "message": message, "username": username})
# # # # #     except Exception as e:
# # # # #         return jsonify({"error": str(e)}), 500
# # # # #     finally:
# # # # #         for f in [temp_audio, temp_wav]:
# # # # #             if f and os.path.exists(f):
# # # # #                 try: os.remove(f)
# # # # #                 except: pass

# # # # # @app.route('/login_voice', methods=['POST'])
# # # # # def login_voice():
# # # # #     temp_audio = temp_wav = None
# # # # #     try:
# # # # #         username = request.form['username'].strip()
# # # # #         audio_file = request.files['audio']
        
# # # # #         temp_audio = f"temp_login_{uuid.uuid4()}.aac"
# # # # #         audio_file.save(temp_audio)
        
# # # # #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# # # # #         current_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# # # # #         conn = get_db_connection()
# # # # #         cur = conn.cursor()
        
# # # # #         cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
# # # # #         result = cur.fetchone()
        
# # # # #         if not result:
# # # # #             return jsonify({"error": "Пользователь не найден"}), 404
        
# # # # #         similarity = voice_biometrics.compare_voice_features(result[0], current_features)
        
# # # # #         cur.close()
# # # # #         conn.close()
        
# # # # #         if similarity > 0.7:
# # # # #             welcome_text = f"Добро пожаловать, {username}! Камера готова."
# # # # #             return jsonify({
# # # # #                 "status": "success",
# # # # #                 "message": "Вход выполнен",
# # # # #                 "username": username,
# # # # #                 "similarity": float(similarity),
# # # # #                 "welcome_text": welcome_text,
# # # # #                 "skippable": True
# # # # #             })
# # # # #         else:
# # # # #             return jsonify({"status": "fail", "message": "Голос не распознан"})
# # # # #     except Exception as e:
# # # # #         return jsonify({"error": str(e)}), 500
# # # # #     finally:
# # # # #         for f in [temp_audio, temp_wav]:
# # # # #             if f and os.path.exists(f):
# # # # #                 try: os.remove(f)
# # # # #                 except: pass

# # # # # @app.route('/voice_command', methods=['POST'])
# # # # # def voice_command():
# # # # #     try:
# # # # #         text = request.form.get('text', '').lower().strip()
# # # # #         print(f"🎤 Голосовая команда: '{text}'")
        
# # # # #         if not text:
# # # # #             return jsonify({"error": "Текст не распознан"}), 400
        
# # # # #         command = voice_command_recognizer.recognize_command(text)
        
# # # # #         if command == 'время':
# # # # #             time_data = time_service.get_current_time()
# # # # #             return jsonify({"status": "success", "command": "время", "data": time_data})
# # # # #         elif command in ['сканировать', 'выйти']:  # Убраны команды 'читать' и 'деньги'
# # # # #             return jsonify({"status": "success", "command": command})
# # # # #         else:
# # # # #             return jsonify({
# # # # #                 "status": "unknown",
# # # # #                 "message": "Команда не распознана",
# # # # #                 "available_commands": ["сканировать", "время", "выйти"]
# # # # #             })
# # # # #     except Exception as e:
# # # # #         return jsonify({"error": str(e)}), 500

# # # # # @app.route('/process_frame', methods=['POST'])
# # # # # def process_frame():
# # # # #     try:
# # # # #         print("\n🔵 Обработка кадра...")
# # # # #         if 'frame' not in request.files:
# # # # #             return jsonify({"error": "Кадр не предоставлен"}), 400

# # # # #         frame_bytes = request.files['frame'].read()
# # # # #         nparr = np.frombuffer(frame_bytes, np.uint8)
# # # # #         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

# # # # #         if frame is None:
# # # # #             return jsonify({"error": "Неверное изображение"}), 400

# # # # #         print(f"✅ Изображение: {frame.shape}")

# # # # #         # Только распознавание объектов
# # # # #         obstacles = detect_objects(frame)
# # # # #         colors = color_analyzer.analyze_colors(frame)
# # # # #         brightness = color_analyzer.get_brightness_level(frame)
        
# # # # #         annotated_frame = object_visualizer.draw_detections(frame, obstacles, None)
# # # # #         description = generate_obstacle_description(obstacles, None, colors, brightness)
        
# # # # #         lang = 'ru'
# # # # #         audio_path = tts_engine.text_to_speech(description, lang=lang)
        
# # # # #         annotated_path = f"annotated_{uuid.uuid4()}.jpg"
# # # # #         cv2.imwrite(annotated_path, annotated_frame)
        
# # # # #         with open(annotated_path, 'rb') as f:
# # # # #             annotated_base64 = base64.b64encode(f.read()).decode('utf-8')
        
# # # # #         os.remove(annotated_path)

# # # # #         print(f"✅ Готово")

# # # # #         return jsonify({
# # # # #             "obstacles": obstacles,
# # # # #             "colors": colors,
# # # # #             "brightness": brightness,
# # # # #             "description": description,
# # # # #             "count": len(obstacles),
# # # # #             "audio_available": audio_path is not None,
# # # # #             "annotated_frame": annotated_base64,
# # # # #             "message": "Кадр обработан"
# # # # #         })
# # # # #     except Exception as e:
# # # # #         print(f"❌ Ошибка: {e}")
# # # # #         return jsonify({"error": str(e)}), 500

# # # # # # ЭНДПОИНТЫ /read_text И /recognize_money ЗАКОММЕНТИРОВАНЫ
# # # # # # @app.route('/read_text', methods=['POST'])
# # # # # # def read_text():
# # # # # #     return jsonify({"error": "Функция временно отключена"}), 503

# # # # # # @app.route('/recognize_money', methods=['POST'])
# # # # # # def recognize_money():
# # # # # #     return jsonify({"error": "Функция временно отключена"}), 503

# # # # # @app.route('/get_time', methods=['GET'])
# # # # # def get_time():
# # # # #     try:
# # # # #         time_data = time_service.get_current_time()
# # # # #         return jsonify(time_data)
# # # # #     except Exception as e:
# # # # #         return jsonify({"error": str(e)}), 500

# # # # # @app.route('/test_connection', methods=['GET'])
# # # # # def test_connection():
# # # # #     return jsonify({"status": "ok", "message": "Сервер работает"})

# # # # # if __name__ == '__main__':
# # # # #     print("\n" + "="*70)
# # # # #     print("🚀 BLIND ASSISTANT SERVER v15 - ТОЛЬКО ОБЪЕКТЫ")
# # # # #     print("="*70)
# # # # #     print("✅ Детекция 600+ объектов YOLO")
# # # # #     print("✅ Анализ цветов и освещения")
# # # # #     print("✅ Голосовые команды и биометрия")
# # # # #     print("⏸️ OCR временно отключен")
# # # # #     print("⏸️ Распознавание денег временно отключено")
# # # # #     print("="*70)
# # # # #     print("\n🎯 АКТИВНЫЕ ФУНКЦИИ:")
# # # # #     print("   🔍 YOLO (600+ объектов):")
# # # # #     print("      - Люди и части тела: лицо, руки, ноги")
# # # # #     print("      - Транспорт: все виды машин, самолеты, корабли")
# # # # #     print("      - Животные: 20+ видов животных")
# # # # #     print("      - Еда: 40+ видов еды и напитков")
# # # # #     print("      - Посуда: тарелки, чашки, столовые приборы")
# # # # #     print("      - Мебель: столы, стулья, кровати, шкафы")
# # # # #     print("      - Электроника: компьютеры, телефоны, камеры")
# # # # #     print("      - Одежда: обувь, сумки, шляпы, очки")
# # # # #     print("      - Спорт: мячи, ракетки, скейтборды")
# # # # #     print("      - И МНОГОЕ ДРУГОЕ!")
# # # # #     print()
# # # # #     print("   🎨 Анализ цветов:")
# # # # #     print("      - Определение основных цветов в кадре")
# # # # #     print("      - Оценка уровня освещения")
# # # # #     print()
# # # # #     print("   🎤 Голосовые команды:")
# # # # #     print("      - 'сканировать' - анализ объектов")
# # # # #     print("      - 'время' - узнать текущее время")
# # # # #     print("      - 'выйти' - выход из приложения")
# # # # #     print("="*70)
# # # # #     print("\n⚡ СКОРОСТЬ:")
# # # # #     print("   - Распознавание объектов: ~0.5-1 секунда")
# # # # #     print("   - Анализ цветов: мгновенно")
# # # # #     print("   - Озвучивание: ~0.3 секунды")
# # # # #     print("="*70)
# # # # #     print("\n💡 ДОСТУПНЫЕ КОМАНДЫ:")
# # # # #     print("   🔹 'сканировать' - полный анализ сцены")
# # # # #     print("   🔹 'время' - текущее время")
# # # # #     print("   🔹 'выйти' - закрыть приложение")
# # # # #     print("="*70)
# # # # #     print("\n🌐 Сервер: http://10.201.4.84:5000")
# # # # #     print("="*70 + "\n")
    
# # # # #     app.run(host='10.59.29.73', port=5000, debug=True)











# # # # import os
# # # # import uuid
# # # # import cv2
# # # # import numpy as np
# # # # import psycopg2
# # # # from flask import Flask, request, jsonify
# # # # from ultralytics import YOLO
# # # # import wave
# # # # import hashlib
# # # # import base64
# # # # from gtts import gTTS
# # # # import re
# # # # from datetime import datetime
# # # # from pydub import AudioSegment
# # # # from langdetect import detect, LangDetectException

# # # # # --- Конфигурация ---
# # # # DB_NAME = "blind_app"
# # # # DB_USER = "postgres"
# # # # DB_PASSWORD = "12345"
# # # # DB_HOST = "localhost"

# # # # app = Flask(__name__)

# # # # @app.after_request
# # # # def after_request(response):
# # # #     response.headers.add('Access-Control-Allow-Origin', '*')
# # # #     response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
# # # #     response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
# # # #     return response

# # # # def get_db_connection():
# # # #     return psycopg2.connect(
# # # #         dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
# # # #     )

# # # # # --- СОХРАНЕНИЕ В БД ---
# # # # def save_obstacles_to_db(obstacles, username=None):
# # # #     """Сохраняет обнаруженные препятствия в базу данных"""
# # # #     if not obstacles:
# # # #         return False
    
# # # #     try:
# # # #         conn = get_db_connection()
# # # #         cur = conn.cursor()
        
# # # #         # Получаем user_id если передано имя пользователя
# # # #         user_id = None
# # # #         if username:
# # # #             cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# # # #             result = cur.fetchone()
# # # #             if result:
# # # #                 user_id = result[0]
        
# # # #         # Сохраняем каждое препятствие
# # # #         saved_count = 0
# # # #         for obs in obstacles:
# # # #             label = obs.get('label', 'unknown')
# # # #             confidence = obs.get('confidence', 0.0)
# # # #             bbox = str(obs.get('bbox', []))
# # # #             distance = obs.get('distance_m')
            
# # # #             cur.execute(
# # # #                 """INSERT INTO obstacles (label, confidence, bbox, distance, user_id, detected_at) 
# # # #                    VALUES (%s, %s, %s, %s, %s, NOW())""",
# # # #                 (label, confidence, bbox, distance, user_id)
# # # #             )
# # # #             saved_count += 1
        
# # # #         conn.commit()
# # # #         cur.close()
# # # #         conn.close()
# # # #         print(f"✅ Сохранено {saved_count} препятствий в БД")
# # # #         return True
# # # #     except Exception as e:
# # # #         print(f"❌ Ошибка сохранения препятствий: {e}")
# # # #         return False

# # # # def save_voice_sample_to_db(username, audio_path, sample_type='login'):
# # # #     """Сохраняет голосовой образец в таблицу voice_samples"""
# # # #     try:
# # # #         conn = get_db_connection()
# # # #         cur = conn.cursor()
        
# # # #         # Получаем user_id
# # # #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# # # #         result = cur.fetchone()
        
# # # #         if not result:
# # # #             print(f"❌ Пользователь {username} не найден")
# # # #             cur.close()
# # # #             conn.close()
# # # #             return False
        
# # # #         user_id = result[0]
        
# # # #         # Читаем аудиофайл
# # # #         with open(audio_path, 'rb') as f:
# # # #             audio_data = f.read()
        
# # # #         # Сохраняем в БД
# # # #         cur.execute(
# # # #             """INSERT INTO voice_samples (user_id, audio_data, sample_type, created_at) 
# # # #                VALUES (%s, %s, %s, NOW())""",
# # # #             (user_id, audio_data, sample_type)
# # # #         )
        
# # # #         conn.commit()
# # # #         cur.close()
# # # #         conn.close()
# # # #         print(f"✅ Голосовой образец '{sample_type}' сохранен для {username}")
# # # #         return True
# # # #     except Exception as e:
# # # #         print(f"❌ Ошибка сохранения голосового образца: {e}")
# # # #         return False

# # # # # --- ВРЕМЯ ---
# # # # class TimeService:
# # # #     def get_current_time(self):
# # # #         now = datetime.now()
# # # #         hours = now.hour
# # # #         minutes = now.minute
        
# # # #         if minutes == 1:
# # # #             min_word = "минута"
# # # #         elif 2 <= minutes <= 4:
# # # #             min_word = "минуты"
# # # #         else:
# # # #             min_word = "минут"
        
# # # #         if hours == 1 or hours == 21:
# # # #             hour_word = "час"
# # # #         elif 2 <= hours <= 4 or 22 <= hours <= 24:
# # # #             hour_word = "часа"
# # # #         else:
# # # #             hour_word = "часов"
        
# # # #         time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"
# # # #         return {'time': time_str, 'hour': hours, 'minute': minutes}

# # # # time_service = TimeService()

# # # # # --- АНАЛИЗ ЦВЕТОВ ---
# # # # class ColorAnalyzer:
# # # #     def __init__(self):
# # # #         self.color_names = {
# # # #             'красный': ([0, 100, 100], [10, 255, 255]),
# # # #             'оранжевый': ([10, 100, 100], [25, 255, 255]),
# # # #             'желтый': ([25, 100, 100], [35, 255, 255]),
# # # #             'зеленый': ([35, 100, 100], [85, 255, 255]),
# # # #             'голубой': ([85, 100, 100], [100, 255, 255]),
# # # #             'синий': ([100, 100, 100], [130, 255, 255]),
# # # #             'фиолетовый': ([130, 100, 100], [160, 255, 255]),
# # # #             'розовый': ([160, 100, 100], [170, 255, 255]),
# # # #             'белый': ([0, 0, 200], [180, 30, 255]),
# # # #             'серый': ([0, 0, 50], [180, 30, 200]),
# # # #             'черный': ([0, 0, 0], [180, 255, 50])
# # # #         }
    
# # # #     def analyze_colors(self, frame):
# # # #         try:
# # # #             hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
# # # #             detected_colors = []
            
# # # #             for color_name, (lower, upper) in self.color_names.items():
# # # #                 mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
# # # #                 percentage = (np.sum(mask > 0) / mask.size) * 100
                
# # # #                 if percentage > 5:
# # # #                     detected_colors.append({'color': color_name, 'percentage': round(percentage, 1)})
            
# # # #             detected_colors.sort(key=lambda x: x['percentage'], reverse=True)
# # # #             return detected_colors[:3]
# # # #         except:
# # # #             return []
    
# # # #     def get_brightness_level(self, frame):
# # # #         try:
# # # #             gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
# # # #             avg_brightness = np.mean(gray)
            
# # # #             if avg_brightness < 50:
# # # #                 return "очень темно"
# # # #             elif avg_brightness < 100:
# # # #                 return "темно"
# # # #             elif avg_brightness < 150:
# # # #                 return "нормальное освещение"
# # # #             elif avg_brightness < 200:
# # # #                 return "светло"
# # # #             else:
# # # #                 return "очень светло"
# # # #         except:
# # # #             return "не определено"

# # # # color_analyzer = ColorAnalyzer()

# # # # # --- ВИЗУАЛИЗАЦИЯ ---
# # # # class ObjectVisualizer:
# # # #     def __init__(self):
# # # #         self.font = cv2.FONT_HERSHEY_SIMPLEX
    
# # # #     def draw_detections(self, frame, detections):
# # # #         try:
# # # #             annotated_frame = frame.copy()
            
# # # #             for det in detections:
# # # #                 bbox = det['bbox']
# # # #                 label_en = det['label']
# # # #                 label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# # # #                 distance = det.get('distance_m')
# # # #                 priority = det.get('priority', False)
                
# # # #                 color = (0, 255, 0)
# # # #                 thickness = 3 if priority else 2
                
# # # #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
                
# # # #                 text = f"{label_ru} - {distance:.1f}м" if distance else f"{label_ru}"
                
# # # #                 (text_width, text_height), _ = cv2.getTextSize(text, self.font, 0.7, 2)
# # # #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - text_height - 10),
# # # #                             (bbox[0] + text_width + 10, bbox[1]), color, -1)
                
# # # #                 cv2.putText(annotated_frame, text, (bbox[0] + 5, bbox[1] - 5),
# # # #                           self.font, 0.7, (0, 0, 0), 2)
            
# # # #             return annotated_frame
# # # #         except:
# # # #             return frame

# # # # object_visualizer = ObjectVisualizer()

# # # # # --- МУЛЬТИЯЗЫЧНАЯ ОЗВУЧКА ---
# # # # class MultilingualTTS:
# # # #     def __init__(self):
# # # #         self.cache_dir = "audio_cache"
# # # #         if not os.path.exists(self.cache_dir):
# # # #             os.makedirs(self.cache_dir)
    
# # # #     def detect_language(self, text):
# # # #         try:
# # # #             text_clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
# # # #             if len(text_clean) < 3:
# # # #                 return 'ru'
            
# # # #             cyrillic_count = len(re.findall(r'[а-яА-ЯЁё]', text_clean))
# # # #             latin_count = len(re.findall(r'[a-zA-Z]', text_clean))
            
# # # #             if cyrillic_count > latin_count:
# # # #                 return 'ru'
# # # #             elif latin_count > cyrillic_count:
# # # #                 return 'en'
            
# # # #             lang = detect(text_clean)
# # # #             return 'en' if lang == 'en' else 'ru'
# # # #         except:
# # # #             return 'ru'
    
# # # #     def text_to_speech(self, text, lang=None):
# # # #         try:
# # # #             if lang is None:
# # # #                 lang = self.detect_language(text)
            
# # # #             text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
# # # #             audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
            
# # # #             if os.path.exists(audio_path):
# # # #                 return audio_path
            
# # # #             tts = gTTS(text=text, lang=lang, slow=False)
# # # #             tts.save(audio_path)
# # # #             return audio_path
# # # #         except Exception as e:
# # # #             print(f"Ошибка озвучки: {e}")
# # # #             return None

# # # # tts_engine = MultilingualTTS()

# # # # # --- ГОЛОСОВАЯ БИОМЕТРИЯ ---
# # # # class SimpleVoiceBiometrics:
# # # #     def extract_mfcc_features(self, audio_path):
# # # #         try:
# # # #             with wave.open(audio_path, 'rb') as wav_file:
# # # #                 sample_width = wav_file.getsampwidth()
# # # #                 frame_rate = wav_file.getframerate()
# # # #                 n_frames = wav_file.getnframes()
# # # #                 frames = wav_file.readframes(n_frames)
                
# # # #                 if sample_width == 2:
# # # #                     audio_data = np.frombuffer(frames, dtype=np.int16)
# # # #                 else:
# # # #                     audio_data = np.frombuffer(frames, dtype=np.uint8)
# # # #                     audio_data = audio_data.astype(np.float32) - 128
                
# # # #                 audio_data = audio_data.astype(np.float32) / 32768.0
# # # #                 features = self._simple_audio_features(audio_data, frame_rate)
# # # #                 features_bytes = features.astype(np.float32).tobytes()
# # # #                 features_b64 = base64.b64encode(features_bytes).decode('utf-8')
# # # #                 return features_b64
# # # #         except Exception as e:
# # # #             print(f"Ошибка извлечения характеристик: {e}")
# # # #             return None
    
# # # #     def _simple_audio_features(self, audio_data, sample_rate):
# # # #         features = []
# # # #         features.append(np.mean(audio_data ** 2))
# # # #         features.append(np.std(audio_data))
# # # #         features.append(np.max(np.abs(audio_data)))
        
# # # #         fft = np.fft.fft(audio_data)
# # # #         fft_magnitude = np.abs(fft[:len(fft)//2])
        
# # # #         bands = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]
# # # #         freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)[:len(audio_data)//2]
        
# # # #         for low, high in bands:
# # # #             mask = (freqs >= low) & (freqs < high)
# # # #             if np.any(mask):
# # # #                 features.append(np.mean(fft_magnitude[mask]))
# # # #             else:
# # # #                 features.append(0.0)
        
# # # #         return np.array(features)
    
# # # #     def compare_voice_features(self, features1_b64, features2_b64):
# # # #         try:
# # # #             features1_bytes = base64.b64decode(features1_b64)
# # # #             features2_bytes = base64.b64decode(features2_b64)
            
# # # #             features1 = np.frombuffer(features1_bytes, dtype=np.float32)
# # # #             features2 = np.frombuffer(features2_bytes, dtype=np.float32)
            
# # # #             min_len = min(len(features1), len(features2))
# # # #             features1 = features1[:min_len]
# # # #             features2 = features2[:min_len]
            
# # # #             distance = np.linalg.norm(features1 - features2)
# # # #             max_distance = np.linalg.norm(features1) + np.linalg.norm(features2)
# # # #             similarity = 1.0 - (distance / (max_distance + 1e-8))
# # # #             return float(max(0.0, min(1.0, similarity)))
# # # #         except:
# # # #             return 0.0

# # # # voice_biometrics = SimpleVoiceBiometrics()

# # # # # --- КОМАНДЫ ---
# # # # class VoiceCommandRecognizer:
# # # #     def __init__(self):
# # # #         self.commands = {
# # # #             'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
# # # #             'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу', 'что впереди', 'анализ', 'scan'],
# # # #             'время': ['время', 'который час', 'сколько времени', 'time'],
# # # #         }
    
# # # #     def recognize_command(self, text):
# # # #         if not text:
# # # #             return None
        
# # # #         text = text.lower().strip()
# # # #         noise = ['слушаю', 'команду', 'команда', 'пожалуйста']
# # # #         for n in noise:
# # # #             text = text.replace(n, '')
# # # #         text = ' '.join(text.split())
        
# # # #         print(f"🎤 Анализ: '{text}'")
        
# # # #         for cmd_type, keywords in self.commands.items():
# # # #             for keyword in keywords:
# # # #                 if keyword in text or text in keyword:
# # # #                     print(f"✅ Команда: {cmd_type}")
# # # #                     return cmd_type
        
# # # #         print(f"❌ Не распознано")
# # # #         return None

# # # # voice_command_recognizer = VoiceCommandRecognizer()

# # # # # --- КОНВЕРТЕР АУДИО ---
# # # # class AudioConverter:
# # # #     def convert_aac_to_wav(self, aac_path):
# # # #         try:
# # # #             audio = AudioSegment.from_file(aac_path, format="aac")
# # # #             wav_path = aac_path.replace('.aac', '.wav')
# # # #             audio.export(wav_path, format="wav")
# # # #             return wav_path
# # # #         except Exception as e:
# # # #             print(f"Ошибка конвертации: {e}")
# # # #             return None

# # # # audio_converter = AudioConverter()

# # # # # --- YOLO ---
# # # # OBJECT_HEIGHTS = {
# # # #     'person': 1.7, 'car': 1.5, 'chair': 1.0, 'bottle': 0.25,
# # # #     'cup': 0.12, 'dog': 0.5, 'cat': 0.3, 'tv': 0.6, 'laptop': 0.02,
# # # #     'traffic light': 5.0, 'stop sign': 2.0, 'bench': 0.8, 'book': 0.3,
# # # #     'bicycle': 1.0, 'motorcycle': 1.2, 'bus': 3.0, 'truck': 3.0,
# # # #     'table': 0.8, 'bed': 0.5, 'refrigerator': 1.8
# # # # }

# # # # OBJECT_TRANSLATIONS = {
# # # #     'person': 'человек', 'man': 'мужчина', 'woman': 'женщина', 'boy': 'мальчик', 'girl': 'девочка',
# # # #     'human face': 'лицо человека', 'human hand': 'рука', 'human foot': 'нога', 'human ear': 'ухо',
# # # #     'human nose': 'нос', 'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
# # # #     'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл', 'bus': 'автобус',
# # # #     'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси', 'ambulance': 'скорая помощь',
# # # #     'fire truck': 'пожарная машина', 'police car': 'полицейская машина',
# # # #     'airplane': 'самолет', 'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
# # # #     'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина', 'vehicle registration plate': 'номерной знак',
# # # #     'traffic light': 'светофор', 'stop sign': 'знак стоп', 'parking meter': 'парковочный счетчик',
# # # #     'street light': 'уличный фонарь', 'traffic sign': 'дорожный знак',
# # # #     'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь', 'cow': 'корова',
# # # #     'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь', 'zebra': 'зебра', 'giraffe': 'жираф',
# # # #     'rabbit': 'кролик', 'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
# # # #     'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук', 'fish': 'рыба', 'chicken': 'курица',
# # # #     'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин', 'lemon': 'лимон',
# # # #     'strawberry': 'клубника', 'grape': 'виноград', 'watermelon': 'арбуз', 'pear': 'груша',
# # # #     'pineapple': 'ананас', 'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
# # # #     'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца', 'hot dog': 'хот-дог',
# # # #     'hamburger': 'гамбургер', 'cake': 'торт', 'cookie': 'печенье', 'donut': 'пончик',
# # # #     'ice cream': 'мороженое', 'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино',
# # # #     'beer': 'пиво', 'juice': 'сок', 'milk': 'молоко', 'bottle': 'бутылка',
# # # #     'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка', 'fork': 'вилка',
# # # #     'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан', 'wine glass': 'бокал',
# # # #     'mug': 'кружка', 'pitcher': 'кувшин', 'microwave': 'микроволновка',
# # # #     'oven': 'духовка', 'toaster': 'тостер', 'sink': 'раковина', 'refrigerator': 'холодильник',
# # # #     'blender': 'блендер', 'kettle': 'чайник',
# # # #     'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
# # # #     'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
# # # #     'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
# # # #     'tv': 'телевизор', 'laptop': 'ноутбук', 'computer': 'компьютер',
# # # #     'keyboard': 'клавиатура', 'mouse': 'мышь', 'remote': 'пульт',
# # # #     'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
# # # #     'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
# # # #     'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
# # # #     'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
# # # #     'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
# # # #     'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
# # # #     'ball': 'мяч', 'football': 'футбольный мяч', 'basketball': 'баскетбольный мяч',
# # # #     'tennis racket': 'теннисная ракетка', 'baseball bat': 'бейсбольная бита',
# # # #     'baseball glove': 'бейсбольная перчатка', 'skateboard': 'скейтборд',
# # # #     'surfboard': 'доска для серфинга', 'ski': 'лыжи', 'snowboard': 'сноуборд',
# # # #     'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение', 'grass': 'трава',
# # # #     'rose': 'роза', 'mushroom': 'гриб', 'fountain': 'фонтан',
# # # #     'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
# # # #     'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',
# # # #     'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
# # # #     'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток', 'screwdriver': 'отвертка',
# # # #     'wrench': 'гаечный ключ', 'toolbox': 'ящик для инструментов',
# # # #     'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
# # # #     'basket': 'корзина', 'pillow': 'подушка', 'blanket': 'одеяло',
# # # #     'towel': 'полотенце', 'candle': 'свеча', 'lamp': 'лампа',
# # # #     'light': 'свет', 'mirror': 'зеркало', 'picture frame': 'рамка для фото',
# # # #     'vase': 'ваза', 'curtain': 'штора', 'rug': 'ковер', 'carpet': 'ковер',
# # # #     'ceiling': 'потолок', 'floor': 'пол', 'wall': 'стена',
# # # #     'flag': 'флаг', 'balloon': 'воздушный шар', 'toy': 'игрушка',
# # # #     'kite': 'воздушный змей', 'fireworks': 'фейерверк'
# # # # }

# # # # PRIORITY_OBJECTS = {
# # # #     'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck', 
# # # #     'traffic light', 'stop sign', 'dog', 'cat'
# # # # }

# # # # def estimate_distance(bbox, frame_height, object_label):
# # # #     bbox_height_pixels = bbox[3] - bbox[1]
# # # #     if bbox_height_pixels <= 0:
# # # #         return None
# # # #     FOCAL_LENGTH_PIXELS = 700
# # # #     real_height = OBJECT_HEIGHTS.get(object_label, 1.0)
# # # #     distance = (real_height * FOCAL_LENGTH_PIXELS) / bbox_height_pixels
# # # #     return round(distance, 2)

# # # # print("🔄 Загрузка YOLO...")
# # # # model = YOLO('yolov5x-oiv7-fixed.pt')
# # # # print("✅ YOLO готов")

# # # # def detect_objects(frame):
# # # #     try:
# # # #         img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
# # # #         results = model.predict(img_rgb, conf=0.25, iou=0.45, verbose=False, imgsz=640, max_det=100)[0]
        
# # # #         detections = []
# # # #         frame_height, frame_width = frame.shape[:2]

# # # #         for r in results.boxes:
# # # #             bbox = r.xyxy[0].cpu().numpy()
# # # #             conf = float(r.conf[0])
# # # #             cls_id = int(r.cls[0])
# # # #             label = model.names[cls_id]
# # # #             distance = estimate_distance(bbox, frame_height, label)
            
# # # #             x_center = (bbox[0] + bbox[2]) / 2
# # # #             y_center = (bbox[1] + bbox[3]) / 2
            
# # # #             detections.append({
# # # #                 "label": label,
# # # #                 "confidence": conf,
# # # #                 "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
# # # #                 "distance_m": float(distance) if distance else None,
# # # #                 "priority": label in PRIORITY_OBJECTS,
# # # #                 "x_center": float(x_center),
# # # #                 "y_center": float(y_center)
# # # #             })
        
# # # #         detections.sort(key=lambda x: (not x['priority'], x['distance_m'] if x['distance_m'] else 999))
# # # #         print(f"🔍 Обнаружено: {len(detections)} объектов из 600+ классов")
        
# # # #         # Сохранение объектов в базу данных
# # # #         save_obstacles_to_db(detections)
        
# # # #         return detections
# # # #     except Exception as e:
# # # #         print(f"❌ Ошибка YOLO: {e}")
# # # #         return []

# # # # def generate_obstacle_description(obstacles, colors=None, brightness=None):
# # # #     descriptions = []
    
# # # #     if brightness:
# # # #         descriptions.append(f"{brightness}")
    
# # # #     if colors and len(colors) > 0:
# # # #         color_desc = " и ".join([c['color'] for c in colors[:2]])
# # # #         descriptions.append(f"Основные цвета: {color_desc}")
    
# # # #     if obstacles:
# # # #         descriptions.append(f"Объектов: {len(obstacles)}")
        
# # # #         for obs in obstacles[:10]:
# # # #             label_en = obs['label']
# # # #             label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# # # #             distance = obs.get('distance_m')
            
# # # #             if distance:
# # # #                 if distance < 1.0:
# # # #                     dist_text = f"очень близко"
# # # #                 elif distance < 2.0:
# # # #                     dist_text = f"близко"
# # # #                 else:
# # # #                     dist_text = f"{int(distance)} метров"
# # # #             else:
# # # #                 dist_text = "расстояние неизвестно"
            
# # # #             priority = "Внимание! " if obs.get('priority') else ""
# # # #             descriptions.append(f"{priority}{label_ru}, {dist_text}")
        
# # # #         if len(obstacles) > 10:
# # # #             descriptions.append(f"и еще {len(obstacles) - 10} объектов")
# # # #     else:
# # # #         descriptions.append("Препятствий не обнаружено")
    
# # # #     return ". ".join(descriptions)

# # # # # --- ЭНДПОИНТЫ ---

# # # # @app.route('/')
# # # # def index():
# # # #     return jsonify({
# # # #         "status": "Blind Assistant Server v15 - ТОЛЬКО РАСПОЗНАВАНИЕ ОБЪЕКТОВ",
# # # #         "features": [
# # # #             "✅ Детекция 600+ объектов YOLO",
# # # #             "✅ Голосовые команды",
# # # #             "✅ Анализ цветов и яркости",
# # # #             "✅ Сохранение объектов в базу данных",
# # # #             "⏸️ OCR временно отключен",
# # # #             "⏸️ Распознавание денег временно отключено"
# # # #         ]
# # # #     })

# # # # @app.route('/register_voice', methods=['POST'])
# # # # def register_voice():
# # # #     temp_audio = temp_wav = None
# # # #     try:
# # # #         if 'audio' not in request.files or 'username' not in request.form:
# # # #             return jsonify({"error": "Необходимо аудио и имя"}), 400

# # # #         username = request.form['username'].strip()
# # # #         audio_file = request.files['audio']
        
# # # #         temp_audio = f"temp_register_{uuid.uuid4()}.aac"
# # # #         audio_file.save(temp_audio)
        
# # # #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# # # #         if not temp_wav:
# # # #             return jsonify({"error": "Ошибка конвертации"}), 400
        
# # # #         voice_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# # # #         conn = get_db_connection()
# # # #         cur = conn.cursor()
        
# # # #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# # # #         existing = cur.fetchone()
        
# # # #         if existing:
# # # #             cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s", (voice_features, username))
# # # #             message = "Профиль обновлен"
# # # #         else:
# # # #             cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)", (username, voice_features))
# # # #             message = "Профиль создан"
        
# # # #         conn.commit()
# # # #         cur.close()
# # # #         conn.close()
        
# # # #         return jsonify({"status": "success", "message": message, "username": username})
# # # #     except Exception as e:
# # # #         return jsonify({"error": str(e)}), 500
# # # #     finally:
# # # #         for f in [temp_audio, temp_wav]:
# # # #             if f and os.path.exists(f):
# # # #                 try: os.remove(f)
# # # #                 except: pass

# # # # @app.route('/login_voice', methods=['POST'])
# # # # def login_voice():
# # # #     temp_audio = temp_wav = None
# # # #     try:
# # # #         username = request.form['username'].strip()
# # # #         audio_file = request.files['audio']
        
# # # #         temp_audio = f"temp_login_{uuid.uuid4()}.aac"
# # # #         audio_file.save(temp_audio)
        
# # # #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# # # #         current_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# # # #         conn = get_db_connection()
# # # #         cur = conn.cursor()
        
# # # #         cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
# # # #         result = cur.fetchone()
        
# # # #         if not result:
# # # #             return jsonify({"error": "Пользователь не найден"}), 404
        
# # # #         similarity = voice_biometrics.compare_voice_features(result[0], current_features)
        
# # # #         cur.close()
# # # #         conn.close()
        
# # # #         if similarity > 0.7:
# # # #             welcome_text = f"Добро пожаловать, {username}! Камера готова."
# # # #             return jsonify({
# # # #                 "status": "success",
# # # #                 "message": "Вход выполнен",
# # # #                 "username": username,
# # # #                 "similarity": float(similarity),
# # # #                 "welcome_text": welcome_text,
# # # #                 "skippable": True
# # # #             })
# # # #         else:
# # # #             return jsonify({"status": "fail", "message": "Голос не распознан"})
# # # #     except Exception as e:
# # # #         return jsonify({"error": str(e)}), 500
# # # #     finally:
# # # #         for f in [temp_audio, temp_wav]:
# # # #             if f and os.path.exists(f):
# # # #                 try: os.remove(f)
# # # #                 except: pass

# # # # @app.route('/voice_command', methods=['POST'])
# # # # def voice_command():
# # # #     try:
# # # #         text = request.form.get('text', '').lower().strip()
# # # #         print(f"🎤 Голосовая команда: '{text}'")
        
# # # #         if not text:
# # # #             return jsonify({"error": "Текст не распознан"}), 400
        
# # # #         command = voice_command_recognizer.recognize_command(text)
        
# # # #         if command == 'время':
# # # #             time_data = time_service.get_current_time()
# # # #             return jsonify({"status": "success", "command": "время", "data": time_data})
# # # #         elif command in ['сканировать', 'выйти']:
# # # #             return jsonify({"status": "success", "command": command})
# # # #         else:
# # # #             return jsonify({
# # # #                 "status": "unknown",
# # # #                 "message": "Команда не распознана",
# # # #                 "available_commands": ["сканировать", "время", "выйти"]
# # # #             })
# # # #     except Exception as e:
# # # #         return jsonify({"error": str(e)}), 500

# # # # @app.route('/process_frame', methods=['POST'])
# # # # def process_frame():
# # # #     try:
# # # #         print("\n🔵 Обработка кадра...")
# # # #         if 'frame' not in request.files:
# # # #             return jsonify({"error": "Кадр не предоставлен"}), 400

# # # #         frame_bytes = request.files['frame'].read()
# # # #         nparr = np.frombuffer(frame_bytes, np.uint8)
# # # #         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

# # # #         if frame is None:
# # # #             return jsonify({"error": "Неверное изображение"}), 400

# # # #         print(f"✅ Изображение: {frame.shape}")

# # # #         # Только распознавание объектов
# # # #         obstacles = detect_objects(frame)
# # # #         colors = color_analyzer.analyze_colors(frame)
# # # #         brightness = color_analyzer.get_brightness_level(frame)
        
# # # #         # ИСПРАВЛЕННЫЙ ВЫЗОВ - убран лишний аргумент
# # # #         annotated_frame = object_visualizer.draw_detections(frame, obstacles)
        
# # # #         # ИСПРАВЛЕННЫЙ ВЫЗОВ - убран лишний аргумент
# # # #         description = generate_obstacle_description(obstacles, colors, brightness)
        
# # # #         lang = 'ru'
# # # #         audio_path = tts_engine.text_to_speech(description, lang=lang)
        
# # # #         annotated_path = f"annotated_{uuid.uuid4()}.jpg"
# # # #         cv2.imwrite(annotated_path, annotated_frame)
        
# # # #         with open(annotated_path, 'rb') as f:
# # # #             annotated_base64 = base64.b64encode(f.read()).decode('utf-8')
        
# # # #         os.remove(annotated_path)

# # # #         print(f"✅ Готово")

# # # #         return jsonify({
# # # #             "obstacles": obstacles,
# # # #             "colors": colors,
# # # #             "brightness": brightness,
# # # #             "description": description,
# # # #             "count": len(obstacles),
# # # #             "audio_available": audio_path is not None,
# # # #             "annotated_frame": annotated_base64,
# # # #             "message": "Кадр обработан"
# # # #         })
# # # #     except Exception as e:
# # # #         print(f"❌ Ошибка: {e}")
# # # #         return jsonify({"error": str(e)}), 500

# # # # @app.route('/get_time', methods=['GET'])
# # # # def get_time():
# # # #     try:
# # # #         time_data = time_service.get_current_time()
# # # #         return jsonify(time_data)
# # # #     except Exception as e:
# # # #         return jsonify({"error": str(e)}), 500

# # # # @app.route('/test_connection', methods=['GET'])
# # # # def test_connection():
# # # #     return jsonify({"status": "ok", "message": "Сервер работает"})

# # # # if __name__ == '__main__':
# # # #     print("\n" + "="*70)
# # # #     print("🚀 BLIND ASSISTANT SERVER v15 - ТОЛЬКО ОБЪЕКТЫ")
# # # #     print("="*70)
# # # #     print("✅ Детекция 600+ объектов YOLO")
# # # #     print("✅ Анализ цветов и освещения")
# # # #     print("✅ Голосовые команды и биометрия")
# # # #     print("✅ Сохранение объектов в базу данных")
# # # #     print("⏸️ OCR временно отключен")
# # # #     print("⏸️ Распознавание денег временно отключено")
# # # #     print("="*70)
# # # #     print("\n🎯 АКТИВНЫЕ ФУНКЦИИ:")
# # # #     print("   🔍 YOLO (600+ объектов):")
# # # #     print("      - Люди и части тела: лицо, руки, ноги")
# # # #     print("      - Транспорт: все виды машин, самолеты, корабли")
# # # #     print("      - Животные: 20+ видов животных")
# # # #     print("      - Еда: 40+ видов еды и напитков")
# # # #     print("      - Посуда: тарелки, чашки, столовые приборы")
# # # #     print("      - Мебель: столы, стулья, кровати, шкафы")
# # # #     print("      - Электроника: компьютеры, телефоны, камеры")
# # # #     print("      - Одежда: обувь, сумки, шляпы, очки")
# # # #     print("      - Спорт: мячи, ракетки, скейтборды")
# # # #     print("      - И МНОГОЕ ДРУГОЕ!")
# # # #     print()
# # # #     print("   🎨 Анализ цветов:")
# # # #     print("      - Определение основных цветов в кадре")
# # # #     print("      - Оценка уровня освещения")
# # # #     print()
# # # #     print("   💾 База данных:")
# # # #     print("      - Автоматическое сохранение всех обнаруженных объектов")
# # # #     print()
# # # #     print("   🎤 Голосовые команды:")
# # # #     print("      - 'сканировать' - анализ объектов")
# # # #     print("      - 'время' - узнать текущее время")
# # # #     print("      - 'выйти' - выход из приложения")
# # # #     print("="*70)
# # # #     print("\n⚡ СКОРОСТЬ:")
# # # #     print("   - Распознавание объектов: ~0.5-1 секунда")
# # # #     print("   - Анализ цветов: мгновенно")
# # # #     print("   - Озвучивание: ~0.3 секунды")
# # # #     print("   - Сохранение в БД: мгновенно")
# # # #     print("="*70)
# # # #     print("\n💡 ДОСТУПНЫЕ КОМАНДЫ:")
# # # #     print("   🔹 'сканировать' - полный анализ сцены")
# # # #     print("   🔹 'время' - текущее время")
# # # #     print("   🔹 'выйти' - закрыть приложение")
# # # #     print("="*70)
# # # #     print("\n🌐 Сервер: http://10.59.29.73:5000")
# # # #     print("="*70 + "\n")
    
# # # #     app.run(host='10.59.29.73', port=5000, debug=True)







# # import os
# # import uuid
# # import cv2
# # import numpy as np
# # import psycopg2
# # from flask import Flask, request, jsonify
# # from ultralytics import YOLO
# # import wave
# # import hashlib
# # import base64
# # from gtts import gTTS
# # import re
# # from datetime import datetime, timedelta
# # import threading
# # import time
# # from pydub import AudioSegment
# # from langdetect import detect, LangDetectException

# # # --- Конфигурация ---
# # DB_NAME = "blind_app"
# # DB_USER = "postgres"
# # DB_PASSWORD = "12345"
# # DB_HOST = "localhost"

# # app = Flask(__name__)

# # @app.after_request
# # def after_request(response):
# #     response.headers.add('Access-Control-Allow-Origin', '*')
# #     response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
# #     response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
# #     return response

# # def get_db_connection():
# #     return psycopg2.connect(
# #         dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
# #     )

# # # --- ФУНКЦИИ ДЛЯ РАБОТЫ С ЗАМЕТКАМИ ---

# # def get_user_id_by_username(username):
# #     """Получить ID пользователя по имени"""
# #     try:
# #         conn = get_db_connection()
# #         cur = conn.cursor()
# #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# #         result = cur.fetchone()
# #         cur.close()
# #         conn.close()
# #         return result[0] if result else None
# #     except Exception as e:
# #         print(f"Ошибка получения user_id: {e}")
# #         return None

# # # --- СОХРАНЕНИЕ В БД ---
# # def save_obstacles_to_db(obstacles, username=None):
# #     """Сохраняет обнаруженные препятствия в базу данных"""
# #     if not obstacles:
# #         return False
    
# #     try:
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         # Получаем user_id если передано имя пользователя
# #         user_id = None
# #         if username:
# #             cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# #             result = cur.fetchone()
# #             if result:
# #                 user_id = result[0]
        
# #         # Сохраняем каждое препятствие
# #         saved_count = 0
# #         for obs in obstacles:
# #             label = obs.get('label', 'unknown')
# #             confidence = obs.get('confidence', 0.0)
# #             bbox = str(obs.get('bbox', []))
# #             distance = obs.get('distance_m')
            
# #             cur.execute(
# #                 """INSERT INTO obstacles (label, confidence, bbox, distance, user_id, detected_at) 
# #                    VALUES (%s, %s, %s, %s, %s, NOW())""",
# #                 (label, confidence, bbox, distance, user_id)
# #             )
# #             saved_count += 1
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
# #         print(f"✅ Сохранено {saved_count} препятствий в БД")
# #         return True
# #     except Exception as e:
# #         print(f"❌ Ошибка сохранения препятствий: {e}")
# #         return False

# # def save_voice_sample_to_db(username, audio_path, sample_type='login'):
# #     """Сохраняет голосовой образец в таблицу voice_samples"""
# #     try:
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         # Получаем user_id
# #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# #         result = cur.fetchone()
        
# #         if not result:
# #             print(f"❌ Пользователь {username} не найден")
# #             cur.close()
# #             conn.close()
# #             return False
        
# #         user_id = result[0]
        
# #         # Читаем аудиофайл
# #         with open(audio_path, 'rb') as f:
# #             audio_data = f.read()
        
# #         # Сохраняем в БД
# #         cur.execute(
# #             """INSERT INTO voice_samples (user_id, audio_data, sample_type, created_at) 
# #                VALUES (%s, %s, %s, NOW())""",
# #             (user_id, audio_data, sample_type)
# #         )
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
# #         print(f"✅ Голосовой образец '{sample_type}' сохранен для {username}")
# #         return True
# #     except Exception as e:
# #         print(f"❌ Ошибка сохранения голосового образца: {e}")
# #         return False

# # # --- ВРЕМЯ ---
# # class TimeService:
# #     def get_current_time(self):
# #         now = datetime.now()
# #         hours = now.hour
# #         minutes = now.minute
        
# #         if minutes == 1:
# #             min_word = "минута"
# #         elif 2 <= minutes <= 4:
# #             min_word = "минуты"
# #         else:
# #             min_word = "минут"
        
# #         if hours == 1 or hours == 21:
# #             hour_word = "час"
# #         elif 2 <= hours <= 4 or 22 <= hours <= 24:
# #             hour_word = "часа"
# #         else:
# #             hour_word = "часов"
        
# #         time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"
# #         return {'time': time_str, 'hour': hours, 'minute': minutes}

# # time_service = TimeService()

# # # --- АНАЛИЗ ЦВЕТОВ ---
# # class ColorAnalyzer:
# #     def __init__(self):
# #         self.color_names = {
# #             'красный': ([0, 100, 100], [10, 255, 255]),
# #             'оранжевый': ([10, 100, 100], [25, 255, 255]),
# #             'желтый': ([25, 100, 100], [35, 255, 255]),
# #             'зеленый': ([35, 100, 100], [85, 255, 255]),
# #             'голубой': ([85, 100, 100], [100, 255, 255]),
# #             'синий': ([100, 100, 100], [130, 255, 255]),
# #             'фиолетовый': ([130, 100, 100], [160, 255, 255]),
# #             'розовый': ([160, 100, 100], [170, 255, 255]),
# #             'белый': ([0, 0, 200], [180, 30, 255]),
# #             'серый': ([0, 0, 50], [180, 30, 200]),
# #             'черный': ([0, 0, 0], [180, 255, 50])
# #         }
    
# #     def analyze_colors(self, frame):
# #         try:
# #             hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
# #             detected_colors = []
            
# #             for color_name, (lower, upper) in self.color_names.items():
# #                 mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
# #                 percentage = (np.sum(mask > 0) / mask.size) * 100
                
# #                 if percentage > 5:
# #                     detected_colors.append({'color': color_name, 'percentage': round(percentage, 1)})
            
# #             detected_colors.sort(key=lambda x: x['percentage'], reverse=True)
# #             return detected_colors[:3]
# #         except:
# #             return []
    
# #     def get_brightness_level(self, frame):
# #         try:
# #             gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
# #             avg_brightness = np.mean(gray)
            
# #             if avg_brightness < 50:
# #                 return "очень темно"
# #             elif avg_brightness < 100:
# #                 return "темно"
# #             elif avg_brightness < 150:
# #                 return "нормальное освещение"
# #             elif avg_brightness < 200:
# #                 return "светло"
# #             else:
# #                 return "очень светло"
# #         except:
# #             return "не определено"

# # color_analyzer = ColorAnalyzer()

# # # --- ВИЗУАЛИЗАЦИЯ ---
# # class ObjectVisualizer:
# #     def __init__(self):
# #         self.font = cv2.FONT_HERSHEY_SIMPLEX
    
# #     def draw_detections(self, frame, detections):
# #         try:
# #             annotated_frame = frame.copy()
            
# #             for det in detections:
# #                 bbox = det['bbox']
# #                 label_en = det['label']
# #                 label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# #                 distance = det.get('distance_m')
# #                 priority = det.get('priority', False)
                
# #                 color = (0, 255, 0)
# #                 thickness = 3 if priority else 2
                
# #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
                
# #                 text = f"{label_ru} - {distance:.1f}м" if distance else f"{label_ru}"
                
# #                 (text_width, text_height), _ = cv2.getTextSize(text, self.font, 0.7, 2)
# #                 cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - text_height - 10),
# #                             (bbox[0] + text_width + 10, bbox[1]), color, -1)
                
# #                 cv2.putText(annotated_frame, text, (bbox[0] + 5, bbox[1] - 5),
# #                           self.font, 0.7, (0, 0, 0), 2)
            
# #             return annotated_frame
# #         except:
# #             return frame

# # object_visualizer = ObjectVisualizer()

# # # --- МУЛЬТИЯЗЫЧНАЯ ОЗВУЧКА ---
# # class MultilingualTTS:
# #     def __init__(self):
# #         self.cache_dir = "audio_cache"
# #         if not os.path.exists(self.cache_dir):
# #             os.makedirs(self.cache_dir)
    
# #     def detect_language(self, text):
# #         try:
# #             text_clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
# #             if len(text_clean) < 3:
# #                 return 'ru'
            
# #             cyrillic_count = len(re.findall(r'[а-яА-ЯЁё]', text_clean))
# #             latin_count = len(re.findall(r'[a-zA-Z]', text_clean))
            
# #             if cyrillic_count > latin_count:
# #                 return 'ru'
# #             elif latin_count > cyrillic_count:
# #                 return 'en'
            
# #             lang = detect(text_clean)
# #             return 'en' if lang == 'en' else 'ru'
# #         except:
# #             return 'ru'
    
# #     def text_to_speech(self, text, lang=None):
# #         try:
# #             if lang is None:
# #                 lang = self.detect_language(text)
            
# #             text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
# #             audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
            
# #             if os.path.exists(audio_path):
# #                 return audio_path
            
# #             tts = gTTS(text=text, lang=lang, slow=False)
# #             tts.save(audio_path)
# #             return audio_path
# #         except Exception as e:
# #             print(f"Ошибка озвучки: {e}")
# #             return None

# # tts_engine = MultilingualTTS()

# # # --- ГОЛОСОВАЯ БИОМЕТРИЯ ---
# # class SimpleVoiceBiometrics:
# #     def extract_mfcc_features(self, audio_path):
# #         try:
# #             with wave.open(audio_path, 'rb') as wav_file:
# #                 sample_width = wav_file.getsampwidth()
# #                 frame_rate = wav_file.getframerate()
# #                 n_frames = wav_file.getnframes()
# #                 frames = wav_file.readframes(n_frames)
                
# #                 if sample_width == 2:
# #                     audio_data = np.frombuffer(frames, dtype=np.int16)
# #                 else:
# #                     audio_data = np.frombuffer(frames, dtype=np.uint8)
# #                     audio_data = audio_data.astype(np.float32) - 128
                
# #                 audio_data = audio_data.astype(np.float32) / 32768.0
# #                 features = self._simple_audio_features(audio_data, frame_rate)
# #                 features_bytes = features.astype(np.float32).tobytes()
# #                 features_b64 = base64.b64encode(features_bytes).decode('utf-8')
# #                 return features_b64
# #         except Exception as e:
# #             print(f"Ошибка извлечения характеристик: {e}")
# #             return None
    
# #     def _simple_audio_features(self, audio_data, sample_rate):
# #         features = []
# #         features.append(np.mean(audio_data ** 2))
# #         features.append(np.std(audio_data))
# #         features.append(np.max(np.abs(audio_data)))
        
# #         fft = np.fft.fft(audio_data)
# #         fft_magnitude = np.abs(fft[:len(fft)//2])
        
# #         bands = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]
# #         freqs = np.fft.fftfreq(len(audio_data), 1/sample_rate)[:len(audio_data)//2]
        
# #         for low, high in bands:
# #             mask = (freqs >= low) & (freqs < high)
# #             if np.any(mask):
# #                 features.append(np.mean(fft_magnitude[mask]))
# #             else:
# #                 features.append(0.0)
        
# #         return np.array(features)
    
# #     def compare_voice_features(self, features1_b64, features2_b64):
# #         try:
# #             features1_bytes = base64.b64decode(features1_b64)
# #             features2_bytes = base64.b64decode(features2_b64)
            
# #             features1 = np.frombuffer(features1_bytes, dtype=np.float32)
# #             features2 = np.frombuffer(features2_bytes, dtype=np.float32)
            
# #             min_len = min(len(features1), len(features2))
# #             features1 = features1[:min_len]
# #             features2 = features2[:min_len]
            
# #             distance = np.linalg.norm(features1 - features2)
# #             max_distance = np.linalg.norm(features1) + np.linalg.norm(features2)
# #             similarity = 1.0 - (distance / (max_distance + 1e-8))
# #             return float(max(0.0, min(1.0, similarity)))
# #         except:
# #             return 0.0

# # voice_biometrics = SimpleVoiceBiometrics()

# # # --- КОМАНДЫ ---
# # class VoiceCommandRecognizer:
# #     def __init__(self):
# #         self.commands = {
# #             'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
# #             'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу', 'что впереди', 'анализ', 'scan'],
# #             'время': ['время', 'который час', 'сколько времени', 'time'],
# #             'заметка': ['заметка', 'заметки', 'записать', 'запись', 'напоминание', 'note'],
# #         }
    
# #     def recognize_command(self, text):
# #         if not text:
# #             return None
        
# #         text = text.lower().strip()
# #         noise = ['слушаю', 'команду', 'команда', 'пожалуйста']
# #         for n in noise:
# #             text = text.replace(n, '')
# #         text = ' '.join(text.split())
        
# #         print(f"🎤 Анализ: '{text}'")
        
# #         for cmd_type, keywords in self.commands.items():
# #             for keyword in keywords:
# #                 if keyword in text or text in keyword:
# #                     print(f"✅ Команда: {cmd_type}")
# #                     return cmd_type
        
# #         print(f"❌ Не распознано")
# #         return None

# # voice_command_recognizer = VoiceCommandRecognizer()

# # # --- КОНВЕРТЕР АУДИО ---
# # class AudioConverter:
# #     def convert_aac_to_wav(self, aac_path):
# #         try:
# #             audio = AudioSegment.from_file(aac_path, format="aac")
# #             wav_path = aac_path.replace('.aac', '.wav')
# #             audio.export(wav_path, format="wav")
# #             return wav_path
# #         except Exception as e:
# #             print(f"Ошибка конвертации: {e}")
# #             return None

# # audio_converter = AudioConverter()

# # # --- YOLO ---
# # OBJECT_HEIGHTS = {
# #     'person': 1.7, 'car': 1.5, 'chair': 1.0, 'bottle': 0.25,
# #     'cup': 0.12, 'dog': 0.5, 'cat': 0.3, 'tv': 0.6, 'laptop': 0.02,
# #     'traffic light': 5.0, 'stop sign': 2.0, 'bench': 0.8, 'book': 0.3,
# #     'bicycle': 1.0, 'motorcycle': 1.2, 'bus': 3.0, 'truck': 3.0,
# #     'table': 0.8, 'bed': 0.5, 'refrigerator': 1.8
# # }

# # OBJECT_TRANSLATIONS = {
# #     'person': 'человек', 'man': 'мужчина', 'woman': 'женщина', 'boy': 'мальчик', 'girl': 'девочка',
# #     'human face': 'лицо человека', 'human hand': 'рука', 'human foot': 'нога', 'human ear': 'ухо',
# #     'human nose': 'нос', 'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
# #     'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл', 'bus': 'автобус',
# #     'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси', 'ambulance': 'скорая помощь',
# #     'fire truck': 'пожарная машина', 'police car': 'полицейская машина',
# #     'airplane': 'самолет', 'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
# #     'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина', 'vehicle registration plate': 'номерной знак',
# #     'traffic light': 'светофор', 'stop sign': 'знак стоп', 'parking meter': 'парковочный счетчик',
# #     'street light': 'уличный фонарь', 'traffic sign': 'дорожный знак',
# #     'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь', 'cow': 'корова',
# #     'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь', 'zebra': 'зебра', 'giraffe': 'жираф',
# #     'rabbit': 'кролик', 'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
# #     'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук', 'fish': 'рыба', 'chicken': 'курица',
# #     'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин', 'lemon': 'лимон',
# #     'strawberry': 'клубника', 'grape': 'виноград', 'watermelon': 'арбуз', 'pear': 'груша',
# #     'pineapple': 'ананас', 'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
# #     'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца', 'hot dog': 'хот-дог',
# #     'hamburger': 'гамбургер', 'cake': 'торт', 'cookie': 'печенье', 'donut': 'пончик',
# #     'ice cream': 'мороженое', 'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино',
# #     'beer': 'пиво', 'juice': 'сок', 'milk': 'молоко', 'bottle': 'бутылка',
# #     'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка', 'fork': 'вилка',
# #     'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан', 'wine glass': 'бокал',
# #     'mug': 'кружка', 'pitcher': 'кувшин', 'microwave': 'микроволновка',
# #     'oven': 'духовка', 'toaster': 'тостер', 'sink': 'раковина', 'refrigerator': 'холодильник',
# #     'blender': 'блендер', 'kettle': 'чайник',
# #     'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
# #     'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
# #     'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
# #     'tv': 'телевизор', 'laptop': 'ноутбук', 'computer': 'компьютер',
# #     'keyboard': 'клавиатура', 'mouse': 'мышь', 'remote': 'пульт',
# #     'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
# #     'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
# #     'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
# #     'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
# #     'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
# #     'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
# #     'ball': 'мяч', 'football': 'футбольный мяч', 'basketball': 'баскетбольный мяч',
# #     'tennis racket': 'теннисная ракетка', 'baseball bat': 'бейсбольная бита',
# #     'baseball glove': 'бейсбольная перчатка', 'skateboard': 'скейтборд',
# #     'surfboard': 'доска для серфинга', 'ski': 'лыжи', 'snowboard': 'сноуборд',
# #     'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение', 'grass': 'трава',
# #     'rose': 'роза', 'mushroom': ' гриб', 'fountain': 'фонтан',
# #     'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
# #     'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',
# #     'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
# #     'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток', 'screwdriver': 'отвертка',
# #     'wrench': 'гаечный ключ', 'toolbox': 'ящик для инструментов',
# #     'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
# #     'basket': 'корзина', 'pillow': 'подушка', 'blanket': 'одеяло',
# #     'towel': 'полотенце', 'candle': 'свеча', 'lamp': 'лампа',
# #     'light': 'свет', 'mirror': 'зеркало', 'picture frame': 'рамка для фото',
# #     'vase': 'ваза', 'curtain': 'штора', 'rug': 'ковер', 'carpet': 'ковер',
# #     'ceiling': 'потолок', 'floor': 'пол', 'wall': 'стена',
# #     'flag': 'флаг', 'balloon': 'воздушный шар', 'toy': 'игрушка',
# #     'kite': 'воздушный змей', 'fireworks': 'фейерверк'
# # }

# # PRIORITY_OBJECTS = {
# #     'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck', 
# #     'traffic light', 'stop sign', 'dog', 'cat'
# # }

# # def estimate_distance(bbox, frame_height, object_label):
# #     bbox_height_pixels = bbox[3] - bbox[1]
# #     if bbox_height_pixels <= 0:
# #         return None
# #     FOCAL_LENGTH_PIXELS = 700
# #     real_height = OBJECT_HEIGHTS.get(object_label, 1.0)
# #     distance = (real_height * FOCAL_LENGTH_PIXELS) / bbox_height_pixels
# #     return round(distance, 2)

# # print("🔄 Загрузка YOLO...")
# # model = YOLO('yolov5x-oiv7-fixed.pt')
# # print("✅ YOLO готов")

# # def detect_objects(frame):
# #     try:
# #         img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
# #         results = model.predict(img_rgb, conf=0.25, iou=0.45, verbose=False, imgsz=640, max_det=100)[0]
        
# #         detections = []
# #         frame_height, frame_width = frame.shape[:2]

# #         for r in results.boxes:
# #             bbox = r.xyxy[0].cpu().numpy()
# #             conf = float(r.conf[0])
# #             cls_id = int(r.cls[0])
# #             label = model.names[cls_id]
# #             distance = estimate_distance(bbox, frame_height, label)
            
# #             x_center = (bbox[0] + bbox[2]) / 2
# #             y_center = (bbox[1] + bbox[3]) / 2
            
# #             detections.append({
# #                 "label": label,
# #                 "confidence": conf,
# #                 "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
# #                 "distance_m": float(distance) if distance else None,
# #                 "priority": label in PRIORITY_OBJECTS,
# #                 "x_center": float(x_center),
# #                 "y_center": float(y_center)
# #             })
        
# #         detections.sort(key=lambda x: (not x['priority'], x['distance_m'] if x['distance_m'] else 999))
# #         print(f"🔍 Обнаружено: {len(detections)} объектов из 600+ классов")
        
# #         # Сохранение объектов в базу данных
# #         save_obstacles_to_db(detections)
        
# #         return detections
# #     except Exception as e:
# #         print(f"❌ Ошибка YOLO: {e}")
# #         return []

# # def generate_obstacle_description(obstacles, colors=None, brightness=None):
# #     descriptions = []
    
# #     if brightness:
# #         descriptions.append(f"{brightness}")
    
# #     if colors and len(colors) > 0:
# #         color_desc = " и ".join([c['color'] for c in colors[:2]])
# #         descriptions.append(f"Основные цвета: {color_desc}")
    
# #     if obstacles:
# #         descriptions.append(f"Объектов: {len(obstacles)}")
        
# #         for obs in obstacles[:10]:
# #             label_en = obs['label']
# #             label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
# #             distance = obs.get('distance_m')
            
# #             if distance:
# #                 if distance < 1.0:
# #                     dist_text = f"очень близко"
# #                 elif distance < 2.0:
# #                     dist_text = f"близко"
# #                 else:
# #                     dist_text = f"{int(distance)} метров"
# #             else:
# #                 dist_text = "расстояние неизвестно"
            
# #             priority = "Внимание! " if obs.get('priority') else ""
# #             descriptions.append(f"{priority}{label_ru}, {dist_text}")
        
# #         if len(obstacles) > 10:
# #             descriptions.append(f"и еще {len(obstacles) - 10} объектов")
# #     else:
# #         descriptions.append("Препятствий не обнаружено")
    
# #     return ". ".join(descriptions)

# # # --- ЭНДПОИНТЫ ДЛЯ ЗАМЕТОК ---

# # @app.route('/add_note', methods=['POST'])
# # def add_note():
# #     """Добавить голосовую заметку"""
# #     try:
# #         username = request.form.get('username')
# #         note_text = request.form.get('note_text')
# #         remind_at_str = request.form.get('remind_at')  # формат: "2025-11-04 15:30:00"
        
# #         if not username or not note_text:
# #             return jsonify({"error": "Необходимо имя пользователя и текст заметки"}), 400
        
# #         user_id = get_user_id_by_username(username)
# #         if not user_id:
# #             return jsonify({"error": "Пользователь не найден"}), 404
        
# #         # Парсим время напоминания
# #         remind_at = None
# #         if remind_at_str:
# #             try:
# #                 remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
# #             except:
# #                 return jsonify({"error": "Неверный формат времени"}), 400
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute(
# #             """INSERT INTO voice_notes (user_id, note_text, remind_at, created_at) 
# #                VALUES (%s, %s, %s, NOW()) RETURNING id""",
# #             (user_id, note_text, remind_at)
# #         )
        
# #         note_id = cur.fetchone()[0]
# #         conn.commit()
# #         cur.close()
# #         conn.close()
        
# #         print(f"✅ Заметка #{note_id} создана для {username}")
        
# #         return jsonify({
# #             "status": "success",
# #             "message": "Заметка создана",
# #             "note_id": note_id,
# #             "note_text": note_text,
# #             "remind_at": remind_at_str
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка создания заметки: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/get_notes', methods=['GET'])
# # def get_notes():
# #     """Получить все заметки пользователя"""
# #     try:
# #         username = request.args.get('username')
        
# #         if not username:
# #             return jsonify({"error": "Необходимо имя пользователя"}), 400
        
# #         user_id = get_user_id_by_username(username)
# #         if not user_id:
# #             return jsonify({"error": "Пользователь не найден"}), 404
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute(
# #             """SELECT id, note_text, remind_at, created_at, is_completed 
# #                FROM voice_notes 
# #                WHERE user_id = %s AND is_completed = FALSE
# #                ORDER BY created_at DESC""",
# #             (user_id,)
# #         )
        
# #         notes = []
# #         for row in cur.fetchall():
# #             notes.append({
# #                 "id": row[0],
# #                 "note_text": row[1],
# #                 "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S") if row[2] else None,
# #                 "created_at": row[3].strftime("%Y-%m-%d %H:%M:%S"),
# #                 "is_completed": row[4]
# #             })
        
# #         cur.close()
# #         conn.close()
        
# #         return jsonify({
# #             "status": "success",
# #             "notes": notes,
# #             "count": len(notes)
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка получения заметок: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/update_note', methods=['POST'])
# # def update_note():
# #     """Обновить заметку"""
# #     try:
# #         note_id = request.form.get('note_id')
# #         note_text = request.form.get('note_text')
# #         remind_at_str = request.form.get('remind_at')
        
# #         if not note_id:
# #             return jsonify({"error": "Необходим ID заметки"}), 400
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         # Обновляем текст если указан
# #         if note_text:
# #             cur.execute(
# #                 "UPDATE voice_notes SET note_text = %s WHERE id = %s",
# #                 (note_text, note_id)
# #             )
        
# #         # Обновляем время напоминания если указано
# #         if remind_at_str:
# #             try:
# #                 remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
# #                 cur.execute(
# #                     "UPDATE voice_notes SET remind_at = %s WHERE id = %s",
# #                     (remind_at, note_id)
# #                 )
# #             except:
# #                 return jsonify({"error": "Неверный формат времени"}), 400
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
        
# #         print(f"✅ Заметка #{note_id} обновлена")
        
# #         return jsonify({
# #             "status": "success",
# #             "message": "Заметка обновлена"
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка обновления заметки: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/delete_note', methods=['POST'])
# # def delete_note():
# #     """Удалить заметку"""
# #     try:
# #         note_id = request.form.get('note_id')
        
# #         if not note_id:
# #             return jsonify({"error": "Необходим ID заметки"}), 400
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute("DELETE FROM voice_notes WHERE id = %s", (note_id,))
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
        
# #         print(f"✅ Заметка #{note_id} удалена")
        
# #         return jsonify({
# #             "status": "success",
# #             "message": "Заметка удалена"
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка удаления заметки: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/complete_note', methods=['POST'])
# # def complete_note():
# #     """Отметить заметку как выполненную"""
# #     try:
# #         note_id = request.form.get('note_id')
        
# #         if not note_id:
# #             return jsonify({"error": "Необходим ID заметки"}), 400
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute(
# #             "UPDATE voice_notes SET is_completed = TRUE WHERE id = %s",
# #             (note_id,)
# #         )
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
        
# #         print(f"✅ Заметка #{note_id} выполнена")
        
# #         return jsonify({
# #             "status": "success",
# #             "message": "Заметка отмечена как выполненная"
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка завершения заметки: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/check_reminders', methods=['GET'])
# # def check_reminders():
# #     """Проверить напоминания (для фонового процесса)"""
# #     try:
# #         username = request.args.get('username')
        
# #         if not username:
# #             return jsonify({"error": "Необходимо имя пользователя"}), 400
        
# #         user_id = get_user_id_by_username(username)
# #         if not user_id:
# #             return jsonify({"error": "Пользователь не найден"}), 404
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         # Ищем напоминания на ближайшую минуту
# #         now = datetime.now()
# #         one_minute_later = now + timedelta(minutes=1)
        
# #         cur.execute(
# #             """SELECT id, note_text, remind_at 
# #                FROM voice_notes 
# #                WHERE user_id = %s 
# #                AND remind_at IS NOT NULL 
# #                AND remind_at <= %s 
# #                AND is_completed = FALSE
# #                ORDER BY remind_at ASC""",
# #             (user_id, one_minute_later)
# #         )
        
# #         reminders = []
# #         for row in cur.fetchall():
# #             reminders.append({
# #                 "id": row[0],
# #                 "note_text": row[1],
# #                 "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S")
# #             })
        
# #         cur.close()
# #         conn.close()
        
# #         return jsonify({
# #             "status": "success",
# #             "reminders": reminders,
# #             "count": len(reminders)
# #         })
        
# #     except Exception as e:
# #         print(f"❌ Ошибка проверки напоминаний: {e}")
# #         return jsonify({"error": str(e)}), 500

# # # --- ОСНОВНЫЕ ЭНДПОИНТЫ ---

# # @app.route('/')
# # def index():
# #     return jsonify({
# #         "status": "Blind Assistant Server v16 - С ЗАМЕТКАМИ",
# #         "features": [
# #             "✅ Детекция 600+ объектов YOLO",
# #             "✅ Голосовые команды",
# #             "✅ Анализ цветов и яркости",
# #             "✅ Сохранение объектов в базу данных",
# #             "✅ Голосовые заметки и напоминания",
# #             "⏸️ OCR временно отключен",
# #             "⏸️ Распознавание денег временно отключено"
# #         ],
# #         "notes_endpoints": [
# #             "POST /add_note - добавить заметку",
# #             "GET /get_notes - получить заметки",
# #             "POST /update_note - обновить заметку",
# #             "POST /delete_note - удалить заметку",
# #             "POST /complete_note - завершить заметку",
# #             "GET /check_reminders - проверить напоминания"
# #         ]
# #     })

# # @app.route('/register_voice', methods=['POST'])
# # def register_voice():
# #     temp_audio = temp_wav = None
# #     try:
# #         if 'audio' not in request.files or 'username' not in request.form:
# #             return jsonify({"error": "Необходимо аудио и имя"}), 400

# #         username = request.form['username'].strip()
# #         audio_file = request.files['audio']
        
# #         temp_audio = f"temp_register_{uuid.uuid4()}.aac"
# #         audio_file.save(temp_audio)
        
# #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# #         if not temp_wav:
# #             return jsonify({"error": "Ошибка конвертации"}), 400
        
# #         voice_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute("SELECT id FROM users WHERE username = %s", (username,))
# #         existing = cur.fetchone()
        
# #         if existing:
# #             cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s", (voice_features, username))
# #             message = "Профиль обновлен"
# #         else:
# #             cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)", (username, voice_features))
# #             message = "Профиль создан"
        
# #         conn.commit()
# #         cur.close()
# #         conn.close()
        
# #         return jsonify({"status": "success", "message": message, "username": username})
# #     except Exception as e:
# #         return jsonify({"error": str(e)}), 500
# #     finally:
# #         for f in [temp_audio, temp_wav]:
# #             if f and os.path.exists(f):
# #                 try: os.remove(f)
# #                 except: pass

# # @app.route('/login_voice', methods=['POST'])
# # def login_voice():
# #     temp_audio = temp_wav = None
# #     try:
# #         username = request.form['username'].strip()
# #         audio_file = request.files['audio']
        
# #         temp_audio = f"temp_login_{uuid.uuid4()}.aac"
# #         audio_file.save(temp_audio)
        
# #         temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
# #         current_features = voice_biometrics.extract_mfcc_features(temp_wav)
        
# #         conn = get_db_connection()
# #         cur = conn.cursor()
        
# #         cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
# #         result = cur.fetchone()
        
# #         if not result:
# #             return jsonify({"error": "Пользователь не найден"}), 404
        
# #         similarity = voice_biometrics.compare_voice_features(result[0], current_features)
        
# #         cur.close()
# #         conn.close()
        
# #         if similarity > 0.7:
# #             welcome_text = f"Добро пожаловать, {username}! Камера готова."
# #             return jsonify({
# #                 "status": "success",
# #                 "message": "Вход выполнен",
# #                 "username": username,
# #                 "similarity": float(similarity),
# #                 "welcome_text": welcome_text,
# #                 "skippable": True
# #             })
# #         else:
# #             return jsonify({"status": "fail", "message": "Голос не распознан"})
# #     except Exception as e:
# #         return jsonify({"error": str(e)}), 500
# #     finally:
# #         for f in [temp_audio, temp_wav]:
# #             if f and os.path.exists(f):
# #                 try: os.remove(f)
# #                 except: pass

# # @app.route('/voice_command', methods=['POST'])
# # def voice_command():
# #     try:
# #         text = request.form.get('text', '').lower().strip()
# #         print(f"🎤 Голосовая команда: '{text}'")
        
# #         if not text:
# #             return jsonify({"error": "Текст не распознан"}), 400
        
# #         command = voice_command_recognizer.recognize_command(text)
        
# #         if command == 'время':
# #             time_data = time_service.get_current_time()
# #             return jsonify({"status": "success", "command": "время", "data": time_data})
# #         elif command == 'заметка':
# #             return jsonify({
# #                 "status": "success", 
# #                 "command": "заметка",
# #                 "message": "Режим заметок активирован",
# #                 "available_actions": [
# #                     "добавить заметку",
# #                     "показать заметки", 
# #                     "удалить заметку",
# #                     "напоминание"
# #                 ]
# #             })
# #         elif command in ['сканировать', 'выйти']:
# #             return jsonify({"status": "success", "command": command})
# #         else:
# #             return jsonify({
# #                 "status": "unknown",
# #                 "message": "Команда не распознана",
# #                 "available_commands": ["сканировать", "время", "заметка", "выйти"]
# #             })
# #     except Exception as e:
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/process_frame', methods=['POST'])
# # def process_frame():
# #     try:
# #         print("\n🔵 Обработка кадра...")
# #         if 'frame' not in request.files:
# #             return jsonify({"error": "Кадр не предоставлен"}), 400

# #         frame_bytes = request.files['frame'].read()
# #         nparr = np.frombuffer(frame_bytes, np.uint8)
# #         frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

# #         if frame is None:
# #             return jsonify({"error": "Неверное изображение"}), 400

# #         print(f"✅ Изображение: {frame.shape}")

# #         # Только распознавание объектов
# #         obstacles = detect_objects(frame)
# #         colors = color_analyzer.analyze_colors(frame)
# #         brightness = color_analyzer.get_brightness_level(frame)
        
# #         # ИСПРАВЛЕННЫЙ ВЫЗОВ - убран лишний аргумент
# #         annotated_frame = object_visualizer.draw_detections(frame, obstacles)
        
# #         # ИСПРАВЛЕННЫЙ ВЫЗОВ - убран лишний аргумент
# #         description = generate_obstacle_description(obstacles, colors, brightness)
        
# #         lang = 'ru'
# #         audio_path = tts_engine.text_to_speech(description, lang=lang)
        
# #         annotated_path = f"annotated_{uuid.uuid4()}.jpg"
# #         cv2.imwrite(annotated_path, annotated_frame)
        
# #         with open(annotated_path, 'rb') as f:
# #             annotated_base64 = base64.b64encode(f.read()).decode('utf-8')
        
# #         os.remove(annotated_path)

# #         print(f"✅ Готово")

# #         return jsonify({
# #             "obstacles": obstacles,
# #             "colors": colors,
# #             "brightness": brightness,
# #             "description": description,
# #             "count": len(obstacles),
# #             "audio_available": audio_path is not None,
# #             "annotated_frame": annotated_base64,
# #             "message": "Кадр обработан"
# #         })
# #     except Exception as e:
# #         print(f"❌ Ошибка: {e}")
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/get_time', methods=['GET'])
# # def get_time():
# #     try:
# #         time_data = time_service.get_current_time()
# #         return jsonify(time_data)
# #     except Exception as e:
# #         return jsonify({"error": str(e)}), 500

# # @app.route('/test_connection', methods=['GET'])
# # def test_connection():
# #     return jsonify({"status": "ok", "message": "Сервер работает"})

# # if __name__ == '__main__':
# #     print("\n" + "="*70)
# #     print("🚀 BLIND ASSISTANT SERVER v16 - С ЗАМЕТКАМИ")
# #     print("="*70)
# #     print("✅ Детекция 600+ объектов YOLO")
# #     print("✅ Анализ цветов и освещения")
# #     print("✅ Голосовые команды и биометрия")
# #     print("✅ Сохранение объектов в базу данных")
# #     print("✅ Голосовые заметки и напоминания")
# #     print("⏸️ OCR временно отключен")
# #     print("⏸️ Распознавание денег временно отключено")
# #     print("="*70)
# #     print("\n🎯 АКТИВНЫЕ ФУНКЦИИ:")
# #     print("   🔍 YOLO (600+ объектов):")
# #     print("      - Люди и части тела: лицо, руки, ноги")
# #     print("      - Транспорт: все виды машин, самолеты, корабли")
# #     print("      - Животные: 20+ видов животных")
# #     print("      - Еда: 40+ видов еды и напитков")
# #     print("      - Посуда: тарелки, чашки, столовые приборы")
# #     print("      - Мебель: столы, стулья, кровати, шкафы")
# #     print("      - Электроника: компьютеры, телефоны, камеры")
# #     print("      - Одежда: обувь, сумки, шляпы, очки")
# #     print("      - Спорт: мячи, ракетки, скейтборды")
# #     print("      - И МНОГОЕ ДРУГОЕ!")
# #     print()
# #     print("   📝 Система заметок:")
# #     print("      - Добавление голосовых заметок")
# #     print("      - Напоминания по времени")
# #     print("      - Просмотр и управление заметками")
# #     print("      - Отметка о выполнении")
# #     print()
# #     print("   🎨 Анализ цветов:")
# #     print("      - Определение основных цветов в кадре")
# #     print("      - Оценка уровня освещения")
# #     print()
# #     print("   💾 База данных:")
# #     print("      - Автоматическое сохранение всех обнаруженных объектов")
# #     print("      - Хранение голосовых заметок")
# #     print()
# #     print("   🎤 Голосовые команды:")
# #     print("      - 'сканировать' - анализ объектов")
# #     print("      - 'время' - узнать текущее время")
# #     print("      - 'заметка' - управление заметками")
# #     print("      - 'выйти' - выход из приложения")
# #     print("="*70)
# #     print("\n⚡ СКОРОСТЬ:")
# #     print("   - Распознавание объектов: ~0.5-1 секунда")
# #     print("   - Анализ цветов: мгновенно")
# #     print("   - Озвучивание: ~0.3 секунды")
# #     print("   - Сохранение в БД: мгновенно")
# #     print("   - Работа с заметками: мгновенно")
# #     print("="*70)
# #     print("\n💡 ДОСТУПНЫЕ КОМАНДЫ:")
# #     print("   🔹 'сканировать' - полный анализ сцены")
# #     print("   🔹 'время' - текущее время")
# #     print("   🔹 'заметка' - управление заметками")
# #     print("   🔹 'выйти' - закрыть приложение")
# #     print("="*70)
# #     print("\n📝 КОМАНДЫ ДЛЯ ЗАМЕТОК:")
# #     print("   🔸 'добавить заметку' - создать новую заметку")
# #     print("   🔸 'показать заметки' - просмотреть все заметки")
# #     print("   🔸 'удалить заметку' - удалить заметку")
# #     print("   🔸 'напоминание' - установить напоминание")
# #     print("="*70)
# #     print("\n🌐 Сервер: http://10.202.9.85:5000")
# #     print("="*70 + "\n")
    
# #     app.run(host='0.0.0.0', port=5000, debug=True)





import os
import uuid
import cv2
import numpy as np
import psycopg2
from flask import Flask, request, jsonify
from flasgger import Swagger, swag_from
from ultralytics import YOLO
import wave
import hashlib
import base64
from gtts import gTTS
import re
from datetime import datetime, timedelta
import threading
import time
from pydub import AudioSegment
from langdetect import detect, LangDetectException

DB_NAME = "blind_app"
DB_USER = "postgres"
DB_PASSWORD = "12345"
DB_HOST = os.environ.get("DB_HOST", "localhost")

app = Flask(__name__)

# SWAGGER 
swagger_config = {
    "headers": [],
    "specs": [
        {
            "endpoint": "apispec",
            "route": "/apispec.json",
            "rule_filter": lambda rule: True,
            "model_filter": lambda tag: True,
        }
    ],
    "static_url_path": "/flasgger_static",
    "swagger_ui": True,
    "specs_route": "/docs/",
}

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "Blind Assistant API",
        "description": (
            "Backend сервер для приложения помощника незрячих людей.\n\n"
            "## Возможности\n"
            "- Детекция 600+ объектов через YOLO\n"
            "- Голосовая биометрия (регистрация / вход)\n"
            "- Анализ цветов и яркости кадра\n"
            "- Голосовые заметки и напоминания\n"
            "- TTS озвучивание на русском / английском"
        ),
        "version": "16.0.0",
        "contact": {"name": "Blind Assistant Team"},
    },
    "basePath": "/",
    "schemes": ["http"],
    "consumes": ["multipart/form-data", "application/json"],
    "produces": ["application/json"],
    "tags": [
        {"name": "General", "description": "Общие эндпоинты"},
        {"name": "Auth", "description": "Регистрация и вход по голосу"},
        {"name": "Detection", "description": "Распознавание объектов на кадре"},
        {"name": "Commands", "description": "Голосовые команды"},
        {"name": "Notes", "description": "Голосовые заметки и напоминания"},
        {"name": "Time", "description": "Текущее время"},
    ],
}

swagger = Swagger(app, config=swagger_config, template=swagger_template)


@app.after_request
def after_request(response):
    response.headers.add('Access-Control-Allow-Origin', '*')
    response.headers.add('Access-Control-Allow-Headers', 'Content-Type,Authorization')
    response.headers.add('Access-Control-Allow-Methods', 'GET,PUT,POST,DELETE,OPTIONS')
    return response


def get_db_connection():
    return psycopg2.connect(
        dbname=DB_NAME, user=DB_USER, password=DB_PASSWORD, host=DB_HOST
    )


# --- ФУНКЦИИ ДЛЯ РАБОТЫ С ЗАМЕТКАМИ ---

def get_user_id_by_username(username):
    """Получить ID пользователя по имени"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        result = cur.fetchone()
        cur.close()
        conn.close()
        return result[0] if result else None
    except Exception as e:
        print(f"Ошибка получения user_id: {e}")
        return None


# --- СОХРАНЕНИЕ В БД ---
def save_obstacles_to_db(obstacles, username=None):
    """Сохраняет обнаруженные препятствия в базу данных"""
    if not obstacles:
        return False
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        user_id = None
        if username:
            cur.execute("SELECT id FROM users WHERE username = %s", (username,))
            result = cur.fetchone()
            if result:
                user_id = result[0]
        saved_count = 0
        for obs in obstacles:
            label = obs.get('label', 'unknown')
            confidence = obs.get('confidence', 0.0)
            bbox = str(obs.get('bbox', []))
            distance = obs.get('distance_m')
            cur.execute(
                """INSERT INTO obstacles (label, confidence, bbox, distance, user_id, detected_at)
                   VALUES (%s, %s, %s, %s, %s, NOW())""",
                (label, confidence, bbox, distance, user_id)
            )
            saved_count += 1
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ Сохранено {saved_count} препятствий в БД")
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения препятствий: {e}")
        return False


def save_voice_sample_to_db(username, audio_path, sample_type='login'):
    """Сохраняет голосовой образец в таблицу voice_samples"""
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        result = cur.fetchone()
        if not result:
            print(f"❌ Пользователь {username} не найден")
            cur.close()
            conn.close()
            return False
        user_id = result[0]
        with open(audio_path, 'rb') as f:
            audio_data = f.read()
        cur.execute(
            """INSERT INTO voice_samples (user_id, audio_data, sample_type, created_at)
               VALUES (%s, %s, %s, NOW())""",
            (user_id, audio_data, sample_type)
        )
        conn.commit()
        cur.close()
        conn.close()
        print(f"✅ Голосовой образец '{sample_type}' сохранен для {username}")
        return True
    except Exception as e:
        print(f"❌ Ошибка сохранения голосового образца: {e}")
        return False


# --- ВРЕМЯ ---
class TimeService:
    def get_current_time(self):
        now = datetime.now()
        hours = now.hour
        minutes = now.minute

        if minutes == 1:
            min_word = "минута"
        elif 2 <= minutes <= 4:
            min_word = "минуты"
        else:
            min_word = "минут"

        if hours == 1 or hours == 21:
            hour_word = "час"
        elif 2 <= hours <= 4 or 22 <= hours <= 24:
            hour_word = "часа"
        else:
            hour_word = "часов"

        time_str = f"Сейчас {hours} {hour_word} {minutes} {min_word}"
        return {'time': time_str, 'hour': hours, 'minute': minutes}


time_service = TimeService()


# --- АНАЛИЗ ЦВЕТОВ ---
class ColorAnalyzer:
    def __init__(self):
        self.color_names = {
            'красный': ([0, 100, 100], [10, 255, 255]),
            'оранжевый': ([10, 100, 100], [25, 255, 255]),
            'желтый': ([25, 100, 100], [35, 255, 255]),
            'зеленый': ([35, 100, 100], [85, 255, 255]),
            'голубой': ([85, 100, 100], [100, 255, 255]),
            'синий': ([100, 100, 100], [130, 255, 255]),
            'фиолетовый': ([130, 100, 100], [160, 255, 255]),
            'розовый': ([160, 100, 100], [170, 255, 255]),
            'белый': ([0, 0, 200], [180, 30, 255]),
            'серый': ([0, 0, 50], [180, 30, 200]),
            'черный': ([0, 0, 0], [180, 255, 50])
        }

    def analyze_colors(self, frame):
        try:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            detected_colors = []
            for color_name, (lower, upper) in self.color_names.items():
                mask = cv2.inRange(hsv, np.array(lower), np.array(upper))
                percentage = (np.sum(mask > 0) / mask.size) * 100
                if percentage > 5:
                    detected_colors.append({'color': color_name, 'percentage': round(percentage, 1)})
            detected_colors.sort(key=lambda x: x['percentage'], reverse=True)
            return detected_colors[:3]
        except:
            return []

    def get_brightness_level(self, frame):
        try:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            avg_brightness = np.mean(gray)
            if avg_brightness < 50:
                return "очень темно"
            elif avg_brightness < 100:
                return "темно"
            elif avg_brightness < 150:
                return "нормальное освещение"
            elif avg_brightness < 200:
                return "светло"
            else:
                return "очень светло"
        except:
            return "не определено"


color_analyzer = ColorAnalyzer()


# --- ВИЗУАЛИЗАЦИЯ ---
class ObjectVisualizer:
    def __init__(self):
        self.font = cv2.FONT_HERSHEY_SIMPLEX

    def draw_detections(self, frame, detections):
        try:
            annotated_frame = frame.copy()
            for det in detections:
                bbox = det['bbox']
                label_en = det['label']
                label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
                distance = det.get('distance_m')
                priority = det.get('priority', False)
                color = (0, 255, 0)
                thickness = 3 if priority else 2
                cv2.rectangle(annotated_frame, (bbox[0], bbox[1]), (bbox[2], bbox[3]), color, thickness)
                text = f"{label_ru} - {distance:.1f}м" if distance else f"{label_ru}"
                (text_width, text_height), _ = cv2.getTextSize(text, self.font, 0.7, 2)
                cv2.rectangle(annotated_frame, (bbox[0], bbox[1] - text_height - 10),
                              (bbox[0] + text_width + 10, bbox[1]), color, -1)
                cv2.putText(annotated_frame, text, (bbox[0] + 5, bbox[1] - 5),
                            self.font, 0.7, (0, 0, 0), 2)
            return annotated_frame
        except:
            return frame


object_visualizer = ObjectVisualizer()


# --- МУЛЬТИЯЗЫЧНАЯ ОЗВУЧКА ---
class MultilingualTTS:
    def __init__(self):
        self.cache_dir = "audio_cache"
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)

    def detect_language(self, text):
        try:
            text_clean = re.sub(r'[0-9\s\.,!?;:]', '', text)
            if len(text_clean) < 3:
                return 'ru'
            cyrillic_count = len(re.findall(r'[а-яА-ЯЁё]', text_clean))
            latin_count = len(re.findall(r'[a-zA-Z]', text_clean))
            if cyrillic_count > latin_count:
                return 'ru'
            elif latin_count > cyrillic_count:
                return 'en'
            lang = detect(text_clean)
            return 'en' if lang == 'en' else 'ru'
        except:
            return 'ru'

    def text_to_speech(self, text, lang=None):
        try:
            if lang is None:
                lang = self.detect_language(text)
            text_hash = hashlib.md5(f"{text}_{lang}".encode()).hexdigest()
            audio_path = os.path.join(self.cache_dir, f"{text_hash}.mp3")
            if os.path.exists(audio_path):
                return audio_path
            tts = gTTS(text=text, lang=lang, slow=False)
            tts.save(audio_path)
            return audio_path
        except Exception as e:
            print(f"Ошибка озвучки: {e}")
            return None


tts_engine = MultilingualTTS()


# --- ГОЛОСОВАЯ БИОМЕТРИЯ ---
class SimpleVoiceBiometrics:
    def extract_mfcc_features(self, audio_path):
        try:
            with wave.open(audio_path, 'rb') as wav_file:
                sample_width = wav_file.getsampwidth()
                frame_rate = wav_file.getframerate()
                n_frames = wav_file.getnframes()
                frames = wav_file.readframes(n_frames)
                if sample_width == 2:
                    audio_data = np.frombuffer(frames, dtype=np.int16)
                else:
                    audio_data = np.frombuffer(frames, dtype=np.uint8)
                    audio_data = audio_data.astype(np.float32) - 128
                audio_data = audio_data.astype(np.float32) / 32768.0
                features = self._simple_audio_features(audio_data, frame_rate)
                features_bytes = features.astype(np.float32).tobytes()
                features_b64 = base64.b64encode(features_bytes).decode('utf-8')
                return features_b64
        except Exception as e:
            print(f"Ошибка извлечения характеристик: {e}")
            return None

    def _simple_audio_features(self, audio_data, sample_rate):
        features = []
        features.append(np.mean(audio_data ** 2))
        features.append(np.std(audio_data))
        features.append(np.max(np.abs(audio_data)))
        fft = np.fft.fft(audio_data)
        fft_magnitude = np.abs(fft[:len(fft) // 2])
        bands = [(0, 100), (100, 500), (500, 1500), (1500, 4000)]
        freqs = np.fft.fftfreq(len(audio_data), 1 / sample_rate)[:len(audio_data) // 2]
        for low, high in bands:
            mask = (freqs >= low) & (freqs < high)
            if np.any(mask):
                features.append(np.mean(fft_magnitude[mask]))
            else:
                features.append(0.0)
        return np.array(features)

    def compare_voice_features(self, features1_b64, features2_b64):
        try:
            features1_bytes = base64.b64decode(features1_b64)
            features2_bytes = base64.b64decode(features2_b64)
            features1 = np.frombuffer(features1_bytes, dtype=np.float32)
            features2 = np.frombuffer(features2_bytes, dtype=np.float32)
            min_len = min(len(features1), len(features2))
            features1 = features1[:min_len]
            features2 = features2[:min_len]
            distance = np.linalg.norm(features1 - features2)
            max_distance = np.linalg.norm(features1) + np.linalg.norm(features2)
            similarity = 1.0 - (distance / (max_distance + 1e-8))
            return float(max(0.0, min(1.0, similarity)))
        except:
            return 0.0


voice_biometrics = SimpleVoiceBiometrics()


# --- КОМАНДЫ ---
class VoiceCommandRecognizer:
    def __init__(self):
        self.commands = {
            'выйти': ['выйти', 'выход', 'выхожу', 'закрыть', 'exit'],
            'сканировать': ['сканировать', 'скан', 'сканируй', 'что вижу', 'что впереди', 'анализ', 'scan'],
            'время': ['время', 'который час', 'сколько времени', 'time'],
            'заметка': ['заметка', 'заметки', 'записать', 'запись', 'напоминание', 'note'],
        }

    def recognize_command(self, text):
        if not text:
            return None
        text = text.lower().strip()
        noise = ['слушаю', 'команду', 'команда', 'пожалуйста']
        for n in noise:
            text = text.replace(n, '')
        text = ' '.join(text.split())
        print(f"🎤 Анализ: '{text}'")
        for cmd_type, keywords in self.commands.items():
            for keyword in keywords:
                if keyword in text or text in keyword:
                    print(f"✅ Команда: {cmd_type}")
                    return cmd_type
        print(f"❌ Не распознано")
        return None


voice_command_recognizer = VoiceCommandRecognizer()


# --- КОНВЕРТЕР АУДИО ---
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


# --- YOLO ---
OBJECT_HEIGHTS = {
    'person': 1.7, 'car': 1.5, 'chair': 1.0, 'bottle': 0.25,
    'cup': 0.12, 'dog': 0.5, 'cat': 0.3, 'tv': 0.6, 'laptop': 0.02,
    'traffic light': 5.0, 'stop sign': 2.0, 'bench': 0.8, 'book': 0.3,
    'bicycle': 1.0, 'motorcycle': 1.2, 'bus': 3.0, 'truck': 3.0,
    'table': 0.8, 'bed': 0.5, 'refrigerator': 1.8
}

OBJECT_TRANSLATIONS = {
    'person': 'человек', 'man': 'мужчина', 'woman': 'женщина', 'boy': 'мальчик', 'girl': 'девочка',
    'human face': 'лицо человека', 'human hand': 'рука', 'human foot': 'нога', 'human ear': 'ухо',
    'human nose': 'нос', 'human mouth': 'рот', 'human eye': 'глаз', 'human head': 'голова',
    'car': 'машина', 'bicycle': 'велосипед', 'motorcycle': 'мотоцикл', 'bus': 'автобус',
    'truck': 'грузовик', 'van': 'фургон', 'taxi': 'такси', 'ambulance': 'скорая помощь',
    'fire truck': 'пожарная машина', 'police car': 'полицейская машина',
    'airplane': 'самолет', 'helicopter': 'вертолет', 'boat': 'лодка', 'ship': 'корабль',
    'train': 'поезд', 'wheel': 'колесо', 'tire': 'шина', 'vehicle registration plate': 'номерной знак',
    'traffic light': 'светофор', 'stop sign': 'знак стоп', 'parking meter': 'парковочный счетчик',
    'street light': 'уличный фонарь', 'traffic sign': 'дорожный знак',
    'dog': 'собака', 'cat': 'кошка', 'bird': 'птица', 'horse': 'лошадь', 'cow': 'корова',
    'sheep': 'овца', 'elephant': 'слон', 'bear': 'медведь', 'zebra': 'зебра', 'giraffe': 'жираф',
    'rabbit': 'кролик', 'mouse': 'мышь', 'snake': 'змея', 'lion': 'лев', 'tiger': 'тигр',
    'butterfly': 'бабочка', 'bee': 'пчела', 'spider': 'паук', 'fish': 'рыба', 'chicken': 'курица',
    'banana': 'банан', 'apple': 'яблоко', 'orange': 'апельсин', 'lemon': 'лимон',
    'strawberry': 'клубника', 'grape': 'виноград', 'watermelon': 'арбуз', 'pear': 'груша',
    'pineapple': 'ананас', 'carrot': 'морковь', 'tomato': 'помидор', 'potato': 'картофель',
    'bread': 'хлеб', 'sandwich': 'сандвич', 'pizza': 'пицца', 'hot dog': 'хот-дог',
    'hamburger': 'гамбургер', 'cake': 'торт', 'cookie': 'печенье', 'donut': 'пончик',
    'ice cream': 'мороженое', 'coffee': 'кофе', 'tea': 'чай', 'wine': 'вино',
    'beer': 'пиво', 'juice': 'сок', 'milk': 'молоко', 'bottle': 'бутылка',
    'cup': 'чашка', 'bowl': 'миска', 'plate': 'тарелка', 'fork': 'вилка',
    'knife': 'нож', 'spoon': 'ложка', 'glass': 'стакан', 'wine glass': 'бокал',
    'mug': 'кружка', 'pitcher': 'кувшин', 'microwave': 'микроволновка',
    'oven': 'духовка', 'toaster': 'тостер', 'sink': 'раковина', 'refrigerator': 'холодильник',
    'blender': 'блендер', 'kettle': 'чайник',
    'chair': 'стул', 'table': 'стол', 'couch': 'диван', 'sofa': 'диван',
    'bed': 'кровать', 'bench': 'скамейка', 'desk': 'письменный стол',
    'cabinet': 'шкаф', 'shelf': 'полка', 'door': 'дверь', 'window': 'окно',
    'tv': 'телевизор', 'laptop': 'ноутбук', 'computer': 'компьютер',
    'keyboard': 'клавиатура', 'remote': 'пульт',
    'cell phone': 'телефон', 'telephone': 'телефон', 'clock': 'часы',
    'camera': 'камера', 'microphone': 'микрофон', 'headphones': 'наушники',
    'backpack': 'рюкзак', 'handbag': 'сумка', 'suitcase': 'чемодан',
    'umbrella': 'зонт', 'tie': 'галстук', 'hat': 'шляпа', 'cap': 'кепка',
    'glasses': 'очки', 'sunglasses': 'солнечные очки', 'shoe': 'обувь',
    'boot': 'ботинок', 'belt': 'ремень', 'jacket': 'куртка', 'coat': 'пальто',
    'ball': 'мяч', 'football': 'футбольный мяч', 'basketball': 'баскетбольный мяч',
    'tennis racket': 'теннисная ракетка', 'baseball bat': 'бейсбольная бита',
    'baseball glove': 'бейсбольная перчатка', 'skateboard': 'скейтборд',
    'surfboard': 'доска для серфинга', 'ski': 'лыжи', 'snowboard': 'сноуборд',
    'tree': 'дерево', 'flower': 'цветок', 'plant': 'растение', 'grass': 'трава',
    'rose': 'роза', 'mushroom': 'гриб', 'fountain': 'фонтан',
    'building': 'здание', 'house': 'дом', 'skyscraper': 'небоскреб',
    'tower': 'башня', 'bridge': 'мост', 'stairs': 'лестница', 'ladder': 'лестница',
    'book': 'книга', 'pen': 'ручка', 'pencil': 'карандаш', 'scissors': 'ножницы',
    'key': 'ключ', 'lock': 'замок', 'hammer': 'молоток', 'screwdriver': 'отвертка',
    'wrench': 'гаечный ключ', 'toolbox': 'ящик для инструментов',
    'trash can': 'мусорное ведро', 'box': 'коробка', 'bag': 'сумка',
    'basket': 'корзина', 'pillow': 'подушка', 'blanket': 'одеяло',
    'towel': 'полотенце', 'candle': 'свеча', 'lamp': 'лампа',
    'light': 'свет', 'mirror': 'зеркало', 'picture frame': 'рамка для фото',
    'vase': 'ваза', 'curtain': 'штора', 'rug': 'ковер', 'carpet': 'ковер',
    'ceiling': 'потолок', 'floor': 'пол', 'wall': 'стена',
    'flag': 'флаг', 'balloon': 'воздушный шар', 'toy': 'игрушка',
    'kite': 'воздушный змей', 'fireworks': 'фейерверк'
}

PRIORITY_OBJECTS = {
    'person', 'car', 'bicycle', 'motorcycle', 'bus', 'truck',
    'traffic light', 'stop sign', 'dog', 'cat'
}


def estimate_distance(bbox, frame_height, object_label):
    bbox_height_pixels = bbox[3] - bbox[1]
    if bbox_height_pixels <= 0:
        return None
    FOCAL_LENGTH_PIXELS = 700
    real_height = OBJECT_HEIGHTS.get(object_label, 1.0)
    distance = (real_height * FOCAL_LENGTH_PIXELS) / bbox_height_pixels
    return round(distance, 2)


print("🔄 Загрузка YOLO...")
model = YOLO('yolov5x-oiv7-fixed.pt')
print("✅ YOLO готов")


def detect_objects(frame):
    try:
        img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = model.predict(img_rgb, conf=0.25, iou=0.45, verbose=False, imgsz=640, max_det=100)[0]
        detections = []
        frame_height, frame_width = frame.shape[:2]
        for r in results.boxes:
            bbox = r.xyxy[0].cpu().numpy()
            conf = float(r.conf[0])
            cls_id = int(r.cls[0])
            label = model.names[cls_id]
            distance = estimate_distance(bbox, frame_height, label)
            x_center = (bbox[0] + bbox[2]) / 2
            y_center = (bbox[1] + bbox[3]) / 2
            detections.append({
                "label": label,
                "confidence": conf,
                "bbox": [int(bbox[0]), int(bbox[1]), int(bbox[2]), int(bbox[3])],
                "distance_m": float(distance) if distance else None,
                "priority": label in PRIORITY_OBJECTS,
                "x_center": float(x_center),
                "y_center": float(y_center)
            })
        detections.sort(key=lambda x: (not x['priority'], x['distance_m'] if x['distance_m'] else 999))
        print(f"🔍 Обнаружено: {len(detections)} объектов из 600+ классов")
        save_obstacles_to_db(detections)
        return detections
    except Exception as e:
        print(f"❌ Ошибка YOLO: {e}")
        return []


def generate_obstacle_description(obstacles, colors=None, brightness=None):
    descriptions = []
    if brightness:
        descriptions.append(f"{brightness}")
    if colors and len(colors) > 0:
        color_desc = " и ".join([c['color'] for c in colors[:2]])
        descriptions.append(f"Основные цвета: {color_desc}")
    if obstacles:
        descriptions.append(f"Объектов: {len(obstacles)}")
        for obs in obstacles[:10]:
            label_en = obs['label']
            label_ru = OBJECT_TRANSLATIONS.get(label_en, label_en)
            distance = obs.get('distance_m')
            if distance:
                if distance < 1.0:
                    dist_text = "очень близко"
                elif distance < 2.0:
                    dist_text = "близко"
                else:
                    dist_text = f"{int(distance)} метров"
            else:
                dist_text = "расстояние неизвестно"
            priority = "Внимание! " if obs.get('priority') else ""
            descriptions.append(f"{priority}{label_ru}, {dist_text}")
        if len(obstacles) > 10:
            descriptions.append(f"и еще {len(obstacles) - 10} объектов")
    else:
        descriptions.append("Препятствий не обнаружено")
    return ". ".join(descriptions)


# ═══════════════════════════════════════════════════════════════════════════════
#  ЭНДПОИНТЫ
# ═══════════════════════════════════════════════════════════════════════════════

@app.route('/')
def index():
    """
    Статус сервера
    ---
    tags:
      - General
    summary: Проверка статуса и список возможностей сервера
    responses:
      200:
        description: Информация о сервере
        schema:
          type: object
          properties:
            status:
              type: string
              example: "Blind Assistant Server v16 - С ЗАМЕТКАМИ"
            features:
              type: array
              items:
                type: string
            notes_endpoints:
              type: array
              items:
                type: string
    """
    return jsonify({
        "status": "Blind Assistant Server v16 - С ЗАМЕТКАМИ",
        "features": [
            "✅ Детекция 600+ объектов YOLO",
            "✅ Голосовые команды",
            "✅ Анализ цветов и яркости",
            "✅ Сохранение объектов в базу данных",
            "✅ Голосовые заметки и напоминания",
            "⏸️ OCR временно отключен",
            "⏸️ Распознавание денег временно отключено"
        ],
        "notes_endpoints": [
            "POST /add_note - добавить заметку",
            "GET /get_notes - получить заметки",
            "POST /update_note - обновить заметку",
            "POST /delete_note - удалить заметку",
            "POST /complete_note - завершить заметку",
            "GET /check_reminders - проверить напоминания"
        ]
    })


@app.route('/test_connection', methods=['GET'])
def test_connection():
    """
    Проверка соединения
    ---
    tags:
      - General
    summary: Пинг сервера
    responses:
      200:
        description: Сервер работает
        schema:
          type: object
          properties:
            status:
              type: string
              example: ok
            message:
              type: string
              example: Сервер работает
    """
    return jsonify({"status": "ok", "message": "Сервер работает"})


# ─── AUTH ────────────────────────────────────────────────────────────────────

@app.route('/register_voice', methods=['POST'])
def register_voice():
    """
    Регистрация голосового профиля
    ---
    tags:
      - Auth
    summary: Создать или обновить голосовой профиль пользователя
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: username
        type: string
        required: true
        description: Имя пользователя (уникальное)
        example: ivan
      - in: formData
        name: audio
        type: file
        required: true
        description: Аудиофайл с голосом пользователя (AAC формат)
    responses:
      200:
        description: Профиль создан или обновлён
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Профиль создан
            username:
              type: string
              example: ivan
      400:
        description: Ошибка входных данных
        schema:
          type: object
          properties:
            error:
              type: string
      500:
        description: Внутренняя ошибка сервера
    """
    temp_audio = temp_wav = None
    try:
        if 'audio' not in request.files or 'username' not in request.form:
            return jsonify({"error": "Необходимо аудио и имя"}), 400

        username = request.form['username'].strip()
        audio_file = request.files['audio']

        temp_audio = f"temp_register_{uuid.uuid4()}.aac"
        audio_file.save(temp_audio)

        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        if not temp_wav:
            return jsonify({"error": "Ошибка конвертации"}), 400

        voice_features = voice_biometrics.extract_mfcc_features(temp_wav)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        existing = cur.fetchone()

        if existing:
            cur.execute("UPDATE users SET voice_embedding = %s WHERE username = %s", (voice_features, username))
            message = "Профиль обновлен"
        else:
            cur.execute("INSERT INTO users (username, voice_embedding) VALUES (%s, %s)", (username, voice_features))
            message = "Профиль создан"

        conn.commit()
        cur.close()
        conn.close()

        return jsonify({"status": "success", "message": message, "username": username})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        for f in [temp_audio, temp_wav]:
            if f and os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass


@app.route('/login_voice', methods=['POST'])
def login_voice():
    """
    Вход по голосу
    ---
    tags:
      - Auth
    summary: Аутентификация пользователя по голосовому образцу
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: username
        type: string
        required: true
        description: Имя пользователя
        example: ivan
      - in: formData
        name: audio
        type: file
        required: true
        description: Аудиофайл для верификации (AAC формат)
    responses:
      200:
        description: Результат верификации
        schema:
          type: object
          properties:
            status:
              type: string
              enum: [success, fail]
              example: success
            message:
              type: string
              example: Вход выполнен
            username:
              type: string
              example: ivan
            similarity:
              type: number
              format: float
              description: Схожесть голоса (0.0 – 1.0). Порог 0.7
              example: 0.87
            welcome_text:
              type: string
              example: "Добро пожаловать, ivan! Камера готова."
            skippable:
              type: boolean
              example: true
      404:
        description: Пользователь не найден
      500:
        description: Внутренняя ошибка сервера
    """
    temp_audio = temp_wav = None
    try:
        username = request.form['username'].strip()
        audio_file = request.files['audio']

        temp_audio = f"temp_login_{uuid.uuid4()}.aac"
        audio_file.save(temp_audio)

        temp_wav = audio_converter.convert_aac_to_wav(temp_audio)
        current_features = voice_biometrics.extract_mfcc_features(temp_wav)

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT voice_embedding FROM users WHERE username = %s", (username,))
        result = cur.fetchone()

        if not result:
            return jsonify({"error": "Пользователь не найден"}), 404

        similarity = voice_biometrics.compare_voice_features(result[0], current_features)
        cur.close()
        conn.close()

        if similarity > 0.7:
            welcome_text = f"Добро пожаловать, {username}! Камера готова."
            return jsonify({
                "status": "success",
                "message": "Вход выполнен",
                "username": username,
                "similarity": float(similarity),
                "welcome_text": welcome_text,
                "skippable": True
            })
        else:
            return jsonify({"status": "fail", "message": "Голос не распознан"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        for f in [temp_audio, temp_wav]:
            if f and os.path.exists(f):
                try:
                    os.remove(f)
                except:
                    pass


# ─── DETECTION ───────────────────────────────────────────────────────────────

@app.route('/process_frame', methods=['POST'])
def process_frame():
    """
    Обработка кадра с камеры
    ---
    tags:
      - Detection
    summary: Детекция объектов, анализ цветов и яркости на переданном изображении
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: frame
        type: file
        required: true
        description: JPEG/PNG изображение с камеры
    responses:
      200:
        description: Результаты обработки кадра
        schema:
          type: object
          properties:
            obstacles:
              type: array
              description: Список обнаруженных объектов
              items:
                type: object
                properties:
                  label:
                    type: string
                    example: person
                  confidence:
                    type: number
                    format: float
                    example: 0.92
                  bbox:
                    type: array
                    items:
                      type: integer
                    description: "[x1, y1, x2, y2]"
                    example: [100, 50, 300, 400]
                  distance_m:
                    type: number
                    format: float
                    description: Оценочное расстояние до объекта в метрах
                    example: 2.5
                  priority:
                    type: boolean
                    description: Приоритетный объект (опасность)
                    example: true
                  x_center:
                    type: number
                    format: float
                    example: 200.0
                  y_center:
                    type: number
                    format: float
                    example: 225.0
            colors:
              type: array
              description: Топ-3 цвета в кадре
              items:
                type: object
                properties:
                  color:
                    type: string
                    example: синий
                  percentage:
                    type: number
                    format: float
                    example: 34.5
            brightness:
              type: string
              description: Уровень освещения
              example: нормальное освещение
            description:
              type: string
              description: Текстовое описание сцены на русском
              example: "нормальное освещение. Объектов: 2. Внимание! человек, близко."
            count:
              type: integer
              description: Количество обнаруженных объектов
              example: 3
            audio_available:
              type: boolean
              description: Доступен ли аудио-файл с озвучкой
              example: true
            annotated_frame:
              type: string
              description: Base64-encoded JPEG с нанесёнными bbox
            message:
              type: string
              example: Кадр обработан
      400:
        description: Кадр не передан или некорректное изображение
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        print("\n🔵 Обработка кадра...")
        if 'frame' not in request.files:
            return jsonify({"error": "Кадр не предоставлен"}), 400

        frame_bytes = request.files['frame'].read()
        nparr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if frame is None:
            return jsonify({"error": "Неверное изображение"}), 400

        print(f"✅ Изображение: {frame.shape}")

        obstacles = detect_objects(frame)
        colors = color_analyzer.analyze_colors(frame)
        brightness = color_analyzer.get_brightness_level(frame)
        annotated_frame = object_visualizer.draw_detections(frame, obstacles)
        description = generate_obstacle_description(obstacles, colors, brightness)

        lang = 'ru'
        audio_path = tts_engine.text_to_speech(description, lang=lang)

        annotated_path = f"annotated_{uuid.uuid4()}.jpg"
        cv2.imwrite(annotated_path, annotated_frame)

        with open(annotated_path, 'rb') as f:
            annotated_base64 = base64.b64encode(f.read()).decode('utf-8')

        os.remove(annotated_path)
        print("✅ Готово")

        return jsonify({
            "obstacles": obstacles,
            "colors": colors,
            "brightness": brightness,
            "description": description,
            "count": len(obstacles),
            "audio_available": audio_path is not None,
            "annotated_frame": annotated_base64,
            "message": "Кадр обработан"
        })
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return jsonify({"error": str(e)}), 500


# ─── COMMANDS ────────────────────────────────────────────────────────────────

@app.route('/voice_command', methods=['POST'])
def voice_command():
    """
    Распознавание голосовой команды
    ---
    tags:
      - Commands
    summary: Принять распознанный текст и вернуть тип команды
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: text
        type: string
        required: true
        description: Распознанный текст голосовой команды
        example: "сканировать"
    responses:
      200:
        description: Результат распознавания команды
        schema:
          type: object
          properties:
            status:
              type: string
              enum: [success, unknown]
              example: success
            command:
              type: string
              description: Тип команды
              enum: [сканировать, время, заметка, выйти]
              example: время
            data:
              type: object
              description: Дополнительные данные (для команды 'время')
              properties:
                time:
                  type: string
                  example: "Сейчас 14 часов 35 минут"
                hour:
                  type: integer
                  example: 14
                minute:
                  type: integer
                  example: 35
            message:
              type: string
            available_commands:
              type: array
              items:
                type: string
      400:
        description: Текст не передан
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        text = request.form.get('text', '').lower().strip()
        print(f"🎤 Голосовая команда: '{text}'")

        if not text:
            return jsonify({"error": "Текст не распознан"}), 400

        command = voice_command_recognizer.recognize_command(text)

        if command == 'время':
            time_data = time_service.get_current_time()
            return jsonify({"status": "success", "command": "время", "data": time_data})
        elif command == 'заметка':
            return jsonify({
                "status": "success",
                "command": "заметка",
                "message": "Режим заметок активирован",
                "available_actions": [
                    "добавить заметку",
                    "показать заметки",
                    "удалить заметку",
                    "напоминание"
                ]
            })
        elif command in ['сканировать', 'выйти']:
            return jsonify({"status": "success", "command": command})
        else:
            return jsonify({
                "status": "unknown",
                "message": "Команда не распознана",
                "available_commands": ["сканировать", "время", "заметка", "выйти"]
            })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── TIME ────────────────────────────────────────────────────────────────────

@app.route('/get_time', methods=['GET'])
def get_time():
    """
    Получить текущее время
    ---
    tags:
      - Time
    summary: Возвращает текущее время в текстовом виде на русском языке
    responses:
      200:
        description: Текущее время
        schema:
          type: object
          properties:
            time:
              type: string
              description: Человекочитаемое время
              example: "Сейчас 14 часов 35 минут"
            hour:
              type: integer
              description: Текущий час (0-23)
              example: 14
            minute:
              type: integer
              description: Текущие минуты (0-59)
              example: 35
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        time_data = time_service.get_current_time()
        return jsonify(time_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


# ─── NOTES ───────────────────────────────────────────────────────────────────

@app.route('/add_note', methods=['POST'])
def add_note():
    """
    Добавить голосовую заметку
    ---
    tags:
      - Notes
    summary: Создать новую заметку для пользователя с опциональным напоминанием
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: username
        type: string
        required: true
        description: Имя пользователя
        example: ivan
      - in: formData
        name: note_text
        type: string
        required: true
        description: Текст заметки
        example: "Купить молоко"
      - in: formData
        name: remind_at
        type: string
        required: false
        description: "Время напоминания в формате: YYYY-MM-DD HH:MM:SS"
        example: "2025-11-04 15:30:00"
    responses:
      200:
        description: Заметка успешно создана
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Заметка создана
            note_id:
              type: integer
              example: 42
            note_text:
              type: string
              example: "Купить молоко"
            remind_at:
              type: string
              nullable: true
              example: "2025-11-04 15:30:00"
      400:
        description: Отсутствуют обязательные поля
      404:
        description: Пользователь не найден
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        username = request.form.get('username')
        note_text = request.form.get('note_text')
        remind_at_str = request.form.get('remind_at')

        if not username or not note_text:
            return jsonify({"error": "Необходимо имя пользователя и текст заметки"}), 400

        user_id = get_user_id_by_username(username)
        if not user_id:
            return jsonify({"error": "Пользователь не найден"}), 404

        remind_at = None
        if remind_at_str:
            try:
                remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
            except:
                return jsonify({"error": "Неверный формат времени"}), 400

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO voice_notes (user_id, note_text, remind_at, created_at)
               VALUES (%s, %s, %s, NOW()) RETURNING id""",
            (user_id, note_text, remind_at)
        )
        note_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        conn.close()

        print(f"✅ Заметка #{note_id} создана для {username}")
        return jsonify({
            "status": "success",
            "message": "Заметка создана",
            "note_id": note_id,
            "note_text": note_text,
            "remind_at": remind_at_str
        })
    except Exception as e:
        print(f"❌ Ошибка создания заметки: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/get_notes', methods=['GET'])
def get_notes():
    """
    Получить заметки пользователя
    ---
    tags:
      - Notes
    summary: Вернуть список всех активных (не выполненных) заметок пользователя
    parameters:
      - in: query
        name: username
        type: string
        required: true
        description: Имя пользователя
        example: ivan
    responses:
      200:
        description: Список заметок
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            notes:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                    example: 1
                  note_text:
                    type: string
                    example: "Купить молоко"
                  remind_at:
                    type: string
                    nullable: true
                    example: "2025-11-04 15:30:00"
                  created_at:
                    type: string
                    example: "2025-11-03 10:00:00"
                  is_completed:
                    type: boolean
                    example: false
            count:
              type: integer
              example: 3
      400:
        description: Не указан username
      404:
        description: Пользователь не найден
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        username = request.args.get('username')
        if not username:
            return jsonify({"error": "Необходимо имя пользователя"}), 400

        user_id = get_user_id_by_username(username)
        if not user_id:
            return jsonify({"error": "Пользователь не найден"}), 404

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT id, note_text, remind_at, created_at, is_completed
               FROM voice_notes
               WHERE user_id = %s AND is_completed = FALSE
               ORDER BY created_at DESC""",
            (user_id,)
        )
        notes = []
        for row in cur.fetchall():
            notes.append({
                "id": row[0],
                "note_text": row[1],
                "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S") if row[2] else None,
                "created_at": row[3].strftime("%Y-%m-%d %H:%M:%S"),
                "is_completed": row[4]
            })
        cur.close()
        conn.close()

        return jsonify({"status": "success", "notes": notes, "count": len(notes)})
    except Exception as e:
        print(f"❌ Ошибка получения заметок: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/update_note', methods=['POST'])
def update_note():
    """
    Обновить заметку
    ---
    tags:
      - Notes
    summary: Изменить текст или время напоминания существующей заметки
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: note_id
        type: integer
        required: true
        description: ID заметки
        example: 42
      - in: formData
        name: note_text
        type: string
        required: false
        description: Новый текст заметки
        example: "Купить хлеб и молоко"
      - in: formData
        name: remind_at
        type: string
        required: false
        description: "Новое время напоминания: YYYY-MM-DD HH:MM:SS"
        example: "2025-11-05 09:00:00"
    responses:
      200:
        description: Заметка обновлена
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Заметка обновлена
      400:
        description: Не указан note_id или неверный формат времени
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        note_id = request.form.get('note_id')
        note_text = request.form.get('note_text')
        remind_at_str = request.form.get('remind_at')

        if not note_id:
            return jsonify({"error": "Необходим ID заметки"}), 400

        conn = get_db_connection()
        cur = conn.cursor()

        if note_text:
            cur.execute("UPDATE voice_notes SET note_text = %s WHERE id = %s", (note_text, note_id))

        if remind_at_str:
            try:
                remind_at = datetime.strptime(remind_at_str, "%Y-%m-%d %H:%M:%S")
                cur.execute("UPDATE voice_notes SET remind_at = %s WHERE id = %s", (remind_at, note_id))
            except:
                return jsonify({"error": "Неверный формат времени"}), 400

        conn.commit()
        cur.close()
        conn.close()

        print(f"✅ Заметка #{note_id} обновлена")
        return jsonify({"status": "success", "message": "Заметка обновлена"})
    except Exception as e:
        print(f"❌ Ошибка обновления заметки: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/delete_note', methods=['POST'])
def delete_note():
    """
    Удалить заметку
    ---
    tags:
      - Notes
    summary: Полностью удалить заметку из базы данных
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: note_id
        type: integer
        required: true
        description: ID заметки для удаления
        example: 42
    responses:
      200:
        description: Заметка удалена
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Заметка удалена
      400:
        description: Не указан note_id
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        note_id = request.form.get('note_id')
        if not note_id:
            return jsonify({"error": "Необходим ID заметки"}), 400

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM voice_notes WHERE id = %s", (note_id,))
        conn.commit()
        cur.close()
        conn.close()

        print(f"✅ Заметка #{note_id} удалена")
        return jsonify({"status": "success", "message": "Заметка удалена"})
    except Exception as e:
        print(f"❌ Ошибка удаления заметки: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/complete_note', methods=['POST'])
def complete_note():
    """
    Отметить заметку как выполненную
    ---
    tags:
      - Notes
    summary: Установить флаг is_completed = TRUE для заметки
    consumes:
      - multipart/form-data
    parameters:
      - in: formData
        name: note_id
        type: integer
        required: true
        description: ID заметки
        example: 42
    responses:
      200:
        description: Заметка помечена выполненной
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            message:
              type: string
              example: Заметка отмечена как выполненная
      400:
        description: Не указан note_id
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        note_id = request.form.get('note_id')
        if not note_id:
            return jsonify({"error": "Необходим ID заметки"}), 400

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("UPDATE voice_notes SET is_completed = TRUE WHERE id = %s", (note_id,))
        conn.commit()
        cur.close()
        conn.close()

        print(f"✅ Заметка #{note_id} выполнена")
        return jsonify({"status": "success", "message": "Заметка отмечена как выполненная"})
    except Exception as e:
        print(f"❌ Ошибка завершения заметки: {e}")
        return jsonify({"error": str(e)}), 500


@app.route('/check_reminders', methods=['GET'])
def check_reminders():
    """
    Проверить напоминания
    ---
    tags:
      - Notes
    summary: Вернуть все напоминания, срок которых наступает в течение ближайшей минуты
    parameters:
      - in: query
        name: username
        type: string
        required: true
        description: Имя пользователя
        example: ivan
    responses:
      200:
        description: Список актуальных напоминаний
        schema:
          type: object
          properties:
            status:
              type: string
              example: success
            reminders:
              type: array
              items:
                type: object
                properties:
                  id:
                    type: integer
                    example: 5
                  note_text:
                    type: string
                    example: "Позвонить врачу"
                  remind_at:
                    type: string
                    example: "2025-11-04 15:30:00"
            count:
              type: integer
              example: 1
      400:
        description: Не указан username
      404:
        description: Пользователь не найден
      500:
        description: Внутренняя ошибка сервера
    """
    try:
        username = request.args.get('username')
        if not username:
            return jsonify({"error": "Необходимо имя пользователя"}), 400

        user_id = get_user_id_by_username(username)
        if not user_id:
            return jsonify({"error": "Пользователь не найден"}), 404

        conn = get_db_connection()
        cur = conn.cursor()

        now = datetime.now()
        one_minute_later = now + timedelta(minutes=1)

        cur.execute(
            """SELECT id, note_text, remind_at
               FROM voice_notes
               WHERE user_id = %s
               AND remind_at IS NOT NULL
               AND remind_at <= %s
               AND is_completed = FALSE
               ORDER BY remind_at ASC""",
            (user_id, one_minute_later)
        )
        reminders = []
        for row in cur.fetchall():
            reminders.append({
                "id": row[0],
                "note_text": row[1],
                "remind_at": row[2].strftime("%Y-%m-%d %H:%M:%S")
            })

        cur.close()
        conn.close()

        return jsonify({"status": "success", "reminders": reminders, "count": len(reminders)})
    except Exception as e:
        print(f"❌ Ошибка проверки напоминаний: {e}")
        return jsonify({"error": str(e)}), 500



if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🚀 BLIND ASSISTANT SERVER v16 - С ЗАМЕТКАМИ + SWAGGER")
    print("=" * 70)
    print("✅ Детекция 600+ объектов YOLO")
    print("✅ Анализ цветов и освещения")
    print("✅ Голосовые команды и биометрия")
    print("✅ Сохранение объектов в базу данных")
    print("✅ Голосовые заметки и напоминания")
    print("✅ Swagger UI: http://10.16.168.73:5000/docs")
    print("⏸️ OCR временно отключен")
    print("⏸️ Распознавание денег временно отключено")
    print("=" * 70)

    app.run(host='0.0.0.0', port=5000, debug=True)