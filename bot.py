import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
    WebAppInfo,
)
from aiohttp import web

import config
from generation import GenerationError, generate_image, generate_video
from storage import (
    add_bonus_images,
    get_bonus_images,
    get_usage,
    increment_usage,
    init_db,
    spend_bonus_image,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=config.BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())


class GenStates(StatesGroup):
    waiting_image_prompt = State()
    waiting_video_prompt = State()


def main_menu_keyboard() -> InlineKeyboardMarkup:
    buttons = []
    if config.WEBAPP_URL:
        buttons.append([InlineKeyboardButton(
            text="Открыть приложение",
            web_app=WebAppInfo(url=config.WEBAPP_URL),
        )])
    buttons += [
        [InlineKeyboardButton(text="Сгенерировать картинку", callback_data="gen_image")],
        [InlineKeyboardButton(text="Сгенерировать видео", callback_data="gen_video")],
        [InlineKeyboardButton(text="Что внутри Phygital+", callback_data="cases")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def limit_reached_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(
                text=f"Купить {config.STARS_PACKAGE_IMAGES} генераций за {config.STARS_PACKAGE_PRICE} Stars",
                callback_data="buy_stars",
            )],
            [InlineKeyboardButton(text="Попробовать полную версию", url=config.PHYGITAL_URL)],
        ]
    )


def full_version_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Попробовать полную версию", url=config.PHYGITAL_URL)]
        ]
    )


@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    text = (
        "Привет. Это демо Phygital+, рабочей среды для AI дизайна.\n\n"
        "Здесь можно быстро сгенерировать картинку или видео и посмотреть, "
        "что умеет платформа. Полная версия дает контроль над стилем, "
        "консистентных персонажей и готовые пайплайны для брендов.\n\n"
        "Выбери действие."
    )
    await message.answer(text, reply_markup=main_menu_keyboard())


@dp.callback_query(F.data == "gen_image")
async def cb_gen_image(callback: CallbackQuery, state: FSMContext):
    used, _ = get_usage(callback.from_user.id)
    bonus = get_bonus_images(callback.from_user.id)
    if used >= config.DAILY_IMAGE_LIMIT and bonus <= 0:
        await callback.message.answer(
            "На сегодня бесплатные генерации картинок закончились. "
            "Можно докупить пакет за Stars прямо здесь, или перейти в полную версию.",
            reply_markup=limit_reached_keyboard(),
        )
        await callback.answer()
        return

    await state.set_state(GenStates.waiting_image_prompt)
    await callback.message.answer("Напиши, что сгенерировать. Например: кот в скафандре, неоновый стиль")
    await callback.answer()


@dp.callback_query(F.data == "gen_video")
async def cb_gen_video(callback: CallbackQuery):
    await callback.message.answer(
        "Генерация видео в демо боте пока в разработке. "
        "В полной версии Phygital+ видео уже доступно.",
        reply_markup=full_version_keyboard(),
    )
    await callback.answer()


@dp.callback_query(F.data == "buy_stars")
async def cb_buy_stars(callback: CallbackQuery):
    await bot.send_invoice(
        chat_id=callback.from_user.id,
        title=f"{config.STARS_PACKAGE_IMAGES} генераций картинок",
        description="Дополнительный пакет генераций для демо Phygital+",
        payload=f"images_{config.STARS_PACKAGE_IMAGES}",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="Пакет генераций", amount=config.STARS_PACKAGE_PRICE)],
    )
    await callback.answer()


@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)


@dp.message(F.successful_payment)
async def process_successful_payment(message: Message):
    payload = message.successful_payment.invoice_payload
    amount = int(payload.split("_")[1])
    add_bonus_images(message.from_user.id, amount)
    await message.answer(
        f"Оплата прошла. Начислено {amount} дополнительных генераций картинок. "
        "Жми Сгенерировать картинку в меню."
    )


@dp.callback_query(F.data == "cases")
async def cb_cases(callback: CallbackQuery):
    text = (
        "Примеры того, что делают на Phygital+:\n\n"
        "Alfa Банк, серия рекламных креативов с одним и тем же персонажем\n"
        "Fonbet, консистентные баннеры под разные форматы\n"
        "БКС, автоматизация продуктовых визуалов\n\n"
        "Платформа держит стиль и персонажей одинаковыми на десятках картинок, "
        "это разница с обычным чатом с нейросетью."
    )
    await callback.message.answer(text, reply_markup=full_version_keyboard())
    await callback.answer()


@dp.message(GenStates.waiting_image_prompt)
async def process_image_prompt(message: Message, state: FSMContext):
    await state.clear()
    wait_msg = await message.answer("Генерирую, обычно занимает 10-20 секунд")
    try:
        url = await generate_image(message.text)
        await message.answer_photo(photo=url, caption="Готово. Это быстрый режим демо, в платформе доступны стили и правки")

        used, _ = get_usage(message.from_user.id)
        if used >= config.DAILY_IMAGE_LIMIT:
            spend_bonus_image(message.from_user.id)
        else:
            increment_usage(message.from_user.id, "image")

        used, _ = get_usage(message.from_user.id)
        bonus = get_bonus_images(message.from_user.id)
        if used >= config.DAILY_IMAGE_LIMIT and bonus <= 0:
            await message.answer(
                "Бесплатные и купленные генерации на сегодня закончились.",
                reply_markup=limit_reached_keyboard(),
            )
    except GenerationError as e:
        await message.answer(f"Не получилось сгенерировать. {e}")
    finally:
        await wait_msg.delete()


@dp.message(GenStates.waiting_video_prompt)
async def process_video_prompt(message: Message, state: FSMContext):
    await state.clear()
    wait_msg = await message.answer("Генерирую видео, это займет около минуты")
    try:
        url = await generate_video(message.text)
        await message.answer_video(video=url, caption="Готово. В полной версии доступны более длинные ролики")
        increment_usage(message.from_user.id, "video")
    except GenerationError as e:
        await message.answer(f"Не получилось сгенерировать. {e}")
    finally:
        await wait_msg.delete()


async def health_check(request):
    return web.Response(text="phygital demo bot is running")


async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", "8080"))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logger.info(f"Health-check сервер запущен на порту {port}")


async def main():
    init_db()
    await start_web_server()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
