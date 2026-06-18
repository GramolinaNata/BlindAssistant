import requests
import random
from datetime import datetime, timedelta
import psycopg2

SERVER_URL = "http://localhost:5000"
USERNAME = "demo_user"

USER_HABITS = {
    'camera': 35, 'navigation': 25, 'notes': 20, 'face': 15,
    'clothing': 10, 'sos': 1, 'alerts': 0, 'subtitles': 0,
}


def log_action_with_time(username, feature, session_duration, days_ago):
    conn = psycopg2.connect(dbname="blind_app", user="postgres",
                            password="12345", host="localhost")
    cur = conn.cursor()
    created_at = datetime.now() - timedelta(days=days_ago, hours=random.randint(0, 23))
    cur.execute(
        """INSERT INTO user_actions
           (username, feature, hour, day_of_week, session_duration, created_at)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (username, feature, created_at.hour, created_at.weekday(),
         session_duration, created_at)
    )
    conn.commit()
    cur.close()
    conn.close()


def clear_user_data(username):
    conn = psycopg2.connect(dbname="blind_app", user="postgres",
                            password="12345", host="localhost")
    cur = conn.cursor()
    cur.execute("DELETE FROM user_actions WHERE username = %s", (username,))
    conn.commit()
    cur.close()
    conn.close()


def generate_history(username, days=30):
    print(f"\nГенерирую {days} дней истории для '{username}'...")
    feature_pool = []
    for feature, count in USER_HABITS.items():
        feature_pool.extend([feature] * count)
    total = 0
    for day_ago in range(days, 0, -1):
        n = random.randint(4, 8)
        for _ in range(n):
            feature = random.choice(feature_pool)
            if feature == 'sos':
                duration = random.randint(5, 30)
            elif feature in ['navigation', 'subtitles']:
                duration = random.randint(120, 600)
            else:
                duration = random.randint(30, 300)
            log_action_with_time(username, feature, duration, day_ago)
            total += 1
    print(f"OK Сгенерировано {total} действий")
    return total


def train_model(username):
    print(f"\nОбучаю нейросеть для '{username}'...")
    r = requests.post(f"{SERVER_URL}/train_anomaly_model",
                      data={'username': username})
    result = r.json()
    if result.get('status') == 'success':
        print(f"OK {result.get('message')}")
        print(f"   Threshold: {result.get('threshold'):.4f}")
        return True
    print(f"FAIL: {result}")
    return False


def check(username, feature, session_duration, description):
    r = requests.post(
        f"{SERVER_URL}/check_anomaly",
        data={'username': username, 'feature': feature,
              'session_duration': session_duration}
    )
    result = r.json()
    is_anomaly = result.get('is_anomaly', False)
    error = result.get('error', 0)
    threshold = result.get('threshold', 0)
    score = result.get('anomaly_score', 0)
    icon = "[!]" if is_anomaly else "[OK]"
    verdict = "АНОМАЛИЯ!" if is_anomaly else "норма"
    print(f"\n{icon} {description}")
    print(f"   {feature}, {session_duration}с")
    print(f"   Error: {error:.4f}, Threshold: {threshold:.4f}, Score: {score:.2f}x")
    print(f"   Вердикт: {verdict}")


if __name__ == '__main__':
    print("=" * 60)
    print("ДЕМО НЕЙРОСЕТИ — Implicit Anomaly Detection")
    print("=" * 60)

    try:
        r = requests.get(f"{SERVER_URL}/test_connection", timeout=2)
        print(f"\nСервер доступен: {r.json()}")
    except Exception as e:
        print(f"\nFAIL Сервер не отвечает: {e}")
        print("Запустите его: python app.py")
        exit(1)

    print(f"\nОчищаю старые данные '{USERNAME}'...")
    clear_user_data(USERNAME)

    generate_history(USERNAME, days=30)

    if not train_model(USERNAME):
        exit(1)

    print("\n" + "=" * 60)
    print("ТЕСТЫ — нормальные vs аномальные действия")
    print("=" * 60)

    check(USERNAME, 'camera', 60, "ТЕСТ 1: камера 1 минута (часто делает)")
    check(USERNAME, 'navigation', 200, "ТЕСТ 2: навигация 3 минуты (часто делает)")
    check(USERNAME, 'notes', 90, "ТЕСТ 3: заметка (средне)")
    check(USERNAME, 'subtitles', 600, "ТЕСТ 4: субтитры (НЕ использовал)")
    check(USERNAME, 'sos', 5, "ТЕСТ 5: SOS (только 1 раз за месяц)")
    check(USERNAME, 'alerts', 1200, "ТЕСТ 6: алерты 20 минут (не использовал)")
    check(USERNAME, 'camera', 3000, "ТЕСТ 7: камера 50 МИНУТ подряд (необычно)")

    print("\n" + "=" * 60)
    print("ГОТОВО")
    print("=" * 60) 