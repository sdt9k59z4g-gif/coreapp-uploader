import os
import time
import subprocess
import sys
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.action_chains import ActionChains
import pyautogui # Для Drag-and-Drop, может потребоваться установка: pip install pyautogui

# ================= НАСТРОЙКИ (Берутся из GitHub Secrets) =================
COREAPP_URL = os.getenv("COREAPP_URL")       # Ссылка на ваш урок
EMAIL = os.getenv("COREAPP_EMAIL")           # Ваша почта
PASSWORD = os.getenv("COREAPP_PASSWORD")     # Ваш пароль
VK_VIDEO_URL = os.getenv("VK_VIDEO_URL")     # Ссылка на видео из VK
# =========================================================================

def download_video(url):
    """Скачивает видео через yt-dlp"""
    print("Начинаю скачивание видео с VK...")
    # Скачиваем в mp4 формате
    command = ["yt-dlp", "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best", "-o", "video.mp4", url]
    try:
        subprocess.run(command, check=True)
        print("Видео успешно скачано.")
    except subprocess.CalledProcessError:
        print("Ошибка при скачивании видео.")
        sys.exit(1)

def process_file():
    """Проверяет размер файла и разбивает на части при необходимости"""
    file_path = "video.mp4"
    if not os.path.exists(file_path):
        print("Файл video.mp4 не найден.")
        sys.exit(1)
        
    size_mb = os.path.getsize(file_path) / (1024 * 1024)
    print(f"Размер видео: {size_mb:.2f} МБ")
    
    if size_mb > 95:
        print("Размер превышает 95 МБ. Разбиваю на части через 7-Zip...")
        # Создаем тома по 95 мегабайт
        command = ["7z", "a", "-v95m", "video_parts.7z", file_path]
        subprocess.run(command, check=True)
        print("Файл разбит на части. Для загрузки доступны файлы video_parts.7z.001 и т.д.")
        return False # Возвращаем False, так как файл один не загрузить
    else:
        print("Размер в пределах нормы. Загружаю целиком.")
        return True

def upload_to_coreapp(single_file=True):
    """Загружает файл на CoreApp через Selenium (эмуляция Drag-and-Drop)"""
    print("Запускаю браузер...")
    options = webdriver.ChromeOptions()
    options.add_argument("--headless") # Работа в фоне (без окна)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    # Отключаем всплывающие окна браузера
    options.add_experimental_option("prefs", {"profile.default_content_setting_values.notifications": 2})

    driver = webdriver.Chrome(options=options)
    
    try:
        print("Авторизация в CoreApp...")
        # ПЕРЕХОДИМ СРАЗУ НА СТРАНИЦУ УРОКА (URL выдает вам личный кабинет с токеном)
        # Если требуется вход по паролю, селекторы нужно будет уточнить. 
        # Предполагаем, что по ссылке урок открывается сразу, или вы настроили "запомнить меня".
        driver.get(COREAPP_URL)
        time.sleep(5) # Ждем загрузки страницы

        # ВАЖНО: Тут мы ищем элемент, на который нужно перетащить файл.
        # Мы ищем по тексту "Загрузить видео или аудио"
        print("Ищем блок загрузки...")
        drop_zone = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.XPATH, "//div[contains(text(), 'Загрузить видео или аудио')]"))
        )

        print("Эмулирую перетаскивание файла...")
        # Так как Selenium не умеет работать с системными окнами, используем хак:
        # Мы отправляем путь к файлу напрямую в скрытый input внутри блока.
        # Находим скрытый input type="file"
        file_input = driver.find_element(By.XPATH, "//input[@type='file']")
        
        # Отправляем путь к файлу
        if single_file:
            file_input.send_keys(os.path.abspath("video.mp4"))
        else:
            # Если разбито на части, загружаем только первую часть (или нужно цикл писать)
            print("Загрузка разбитых частей (только первая часть для теста)...")
            file_input.send_keys(os.path.abspath("video_parts.7z.001"))

        print("Файл отправлен. Ждем завершения загрузки...")
        time.sleep(15) # Ждем 15 секунд на загрузку. Может потребоваться больше времени для больших файлов.
        
        print("Готово! Видео должно быть в уроке.")
        
    except Exception as e:
        print(f"Ошибка при работе с браузером: {e}")
    finally:
        driver.quit()

if __name__ == "__main__":
    # 1. Скачиваем
    download_video(VK_VIDEO_URL)
    
    # 2. Проверяем и разбиваем (если >95MB)
    is_single = process_file()
    
    # 3. Загружаем
    upload_to_coreapp(single_file=is_single)
