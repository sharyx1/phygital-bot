import sqlite3
from datetime import date

from config import DB_PATH


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS usage (
            user_id INTEGER,
            usage_date TEXT,
            image_count INTEGER DEFAULT 0,
            video_count INTEGER DEFAULT 0,
            PRIMARY KEY (user_id, usage_date)
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS credits (
            user_id INTEGER PRIMARY KEY,
            bonus_images INTEGER DEFAULT 0
        )
        """
    )
    conn.commit()
    conn.close()


def _today():
    return date.today().isoformat()


def get_usage(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "SELECT image_count, video_count FROM usage WHERE user_id=? AND usage_date=?",
        (user_id, _today()),
    )
    row = cur.fetchone()
    conn.close()
    if row is None:
        return 0, 0
    return row[0], row[1]


def increment_usage(user_id: int, kind: str):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    today = _today()
    cur.execute(
        "INSERT OR IGNORE INTO usage (user_id, usage_date, image_count, video_count) VALUES (?, ?, 0, 0)",
        (user_id, today),
    )
    column = "image_count" if kind == "image" else "video_count"
    cur.execute(
        f"UPDATE usage SET {column} = {column} + 1 WHERE user_id=? AND usage_date=?",
        (user_id, today),
    )
    conn.commit()
    conn.close()


def get_bonus_images(user_id: int) -> int:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT bonus_images FROM credits WHERE user_id=?", (user_id,))
    row = cur.fetchone()
    conn.close()
    return row[0] if row else 0


def add_bonus_images(user_id: int, amount: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO credits (user_id, bonus_images) VALUES (?, ?) "
        "ON CONFLICT(user_id) DO UPDATE SET bonus_images = bonus_images + excluded.bonus_images",
        (user_id, amount),
    )
    conn.commit()
    conn.close()


def spend_bonus_image(user_id: int):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        "UPDATE credits SET bonus_images = bonus_images - 1 WHERE user_id=? AND bonus_images > 0",
        (user_id,),
    )
    conn.commit()
    conn.close()
