from urllib.parse import quote

import httpx


class GenerationError(Exception):
    pass


async def generate_image(prompt: str) -> str:
    """
    Генерация через Pollinations, бесплатно, без ключа и без карты.
    Возвращает прямую ссылку на картинку.
    """
    encoded = quote(prompt)
    url = f"https://image.pollinations.ai/prompt/{encoded}?nologo=true&width=1024&height=1024"

    async with httpx.AsyncClient(timeout=60, follow_redirects=True) as client:
        resp = await client.get(url)
        if resp.status_code != 200:
            raise GenerationError(f"Ошибка генерации, код {resp.status_code}")
        return url


async def generate_video(prompt: str) -> str:
    """
    Видео пока не подключено. Бесплатные видео модели без карты
    менее стабильны, подключим отдельно когда будет ключ с Pollen.
    """
    raise GenerationError("Генерация видео пока в разработке, скоро добавим")

