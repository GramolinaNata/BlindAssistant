import soundfile as sf

# Путь к твоему файлу (замени на свой полный путь, если нужно)
filename = r"D:\PythonServakAPI111\5424835619480177669 (online-audio-converter.com).wav"

try:
    data, samplerate = sf.read(filename)
    print(f"Sample rate: {samplerate}")
    print(f"Data shape: {data.shape}")
except Exception as e:
    print("Ошибка при загрузке файла:", e)
