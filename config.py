import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Ссылка на мини-приложение, задается после деплоя на GitHub Pages или Railway
WEBAPP_URL = os.getenv("WEBAPP_URL", "")

# Ссылка на платформу с utm меткой
PHYGITAL_URL = os.getenv(
    "PHYGITAL_URL",
    "https://phygital.plus/ru/?utm_source=telegram_bot&utm_medium=demo&utm_campaign=lead",
)

# Дневные лимиты бесплатных генераций
DAILY_IMAGE_LIMIT = int(os.getenv("DAILY_IMAGE_LIMIT", "3"))
DAILY_VIDEO_LIMIT = int(os.getenv("DAILY_VIDEO_LIMIT", "1"))

# Пакет платных генераций через Telegram Stars
STARS_PACKAGE_PRICE = int(os.getenv("STARS_PACKAGE_PRICE", "50"))
STARS_PACKAGE_IMAGES = int(os.getenv("STARS_PACKAGE_IMAGES", "10"))

DB_PATH = os.getenv("DB_PATH", "bot_data.db")
