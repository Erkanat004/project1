import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from config import BOT_TOKEN
import httpx
import os

BACKEND_BASE = "http://localhost:8000"
ALLOW_OUT_OF_VKO = os.getenv("ALLOW_OUT_OF_VKO", "0") == "1"

# Точные границы ВКО + небольшой допуск eps
VK_LAT_MIN, VK_LAT_MAX = 47.0, 51.5
VK_LON_MIN, VK_LON_MAX = 79.0, 87.0
EPS = 0.05

def is_in_vko(lat: float, lon: float) -> bool:
    return ((VK_LAT_MIN - EPS) <= lat <= (VK_LAT_MAX + EPS)) and ((VK_LON_MIN - EPS) <= lon <= (VK_LON_MAX + EPS))

TYPE_KEYBOARD = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Наркозакладка"), KeyboardButton(text="Граффити")],
        [KeyboardButton(text="Притон"), KeyboardButton(text="Шприцы")],
        [KeyboardButton(text="Подозрительные пакетики"), KeyboardButton(text="Другое")],
    ],
    resize_keyboard=True
)

TYPE_MAP = {
    "Наркозакладка": "drug_stash",
    "Граффити": "graffiti",
    "Притон": "den",
    "Шприцы": "syringes",
    "Подозрительные пакетики": "suspicious_package",
    "Другое": "other",
}

class ReportFlow(StatesGroup):
    waiting_photo = State()
    waiting_fio = State()
    waiting_address = State()
    waiting_type = State()
    waiting_location = State()

async def geocode_address(address: str) -> tuple | None:
    query = f"{address}, East Kazakhstan, Kazakhstan"
    url = "https://nominatim.openstreetmap.org/search"
    headers = {"User-Agent": "AntiDrugMapVKO/1.0"}
    params = {"q": query, "format": "json", "limit": 1}
    async with httpx.AsyncClient(timeout=20, headers=headers) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        data = r.json()
        if data:
            lat = float(data[0].get("lat"))
            lon = float(data[0].get("lon"))
            return (lat, lon)
    return None

async def reverse_geocode(lat: float, lon: float) -> dict | None:
    url = "https://nominatim.openstreetmap.org/reverse"
    headers = {"User-Agent": "AntiDrugMapVKO/1.0"}
    params = {"lat": lat, "lon": lon, "format": "json", "addressdetails": 1}
    async with httpx.AsyncClient(timeout=20, headers=headers) as client:
        r = await client.get(url, params=params)
        r.raise_for_status()
        return r.json()

VK_NAMES = (
    "East Kazakhstan", "East-Kazakhstan", "East Kazakhstan Region",
    "Восточно-Казахстанская", "Восточно Казахстанская",
    "Шығыс Қазақстан", "Shyghys Qazaqstan"
)

def addr_is_vko(data: dict) -> bool:
    if not isinstance(data, dict):
        return False
    address = data.get("address") or {}
    for key in ("state", "region", "county", "province"):
        val = address.get(key)
        if not val:
            continue
        if any(name.lower() in val.lower() for name in VK_NAMES):
            return True
    display = data.get("display_name") or ""
    return any(name.lower() in display.lower() for name in VK_NAMES)

async def main():
    if not BOT_TOKEN or BOT_TOKEN.startswith("PASTE_"):
        raise RuntimeError("Укажите корректный BOT_TOKEN в переменной окружения или config.py")

    bot = Bot(BOT_TOKEN)
    dp = Dispatcher()

    @dp.message(F.text == "/start")
    async def cmd_start(message: Message, state: FSMContext):
        await state.clear()
        await message.answer("Здравствуйте!\nОтправьте, пожалуйста, фото нарушения.")
        await state.set_state(ReportFlow.waiting_photo)

    @dp.message(ReportFlow.waiting_photo, F.photo)
    async def got_photo(message: Message, state: FSMContext):
        largest = message.photo[-1]
        file_id = largest.file_id
        await state.update_data(file_id=file_id)
        await message.answer("Спасибо. Теперь введите ФИО (текстом).")
        await state.set_state(ReportFlow.waiting_fio)

    @dp.message(ReportFlow.waiting_photo)
    async def remind_photo(message: Message):
        await message.answer("Пожалуйста, отправьте фото (как изображение).")

    @dp.message(ReportFlow.waiting_fio, F.text)
    async def got_fio(message: Message, state: FSMContext):
        await state.update_data(fio=message.text.strip())
        await message.answer("Укажите адрес места нарушения (улица, дом, ориентир).")
        await state.set_state(ReportFlow.waiting_address)

    @dp.message(ReportFlow.waiting_fio)
    async def remind_fio(message: Message):
        await message.answer("Введите ФИО текстом.")

    @dp.message(ReportFlow.waiting_address, F.text)
    async def got_address(message: Message, state: FSMContext):
        await state.update_data(address=message.text.strip())
        await message.answer("Выберите тип нарушения:", reply_markup=TYPE_KEYBOARD)
        await state.set_state(ReportFlow.waiting_type)

    @dp.message(ReportFlow.waiting_address)
    async def remind_address(message: Message):
        await message.answer("Укажите адрес текстом (улица, дом, ориентир).")

    @dp.message(ReportFlow.waiting_type, F.text.in_(list(TYPE_MAP.keys())))
    async def got_type(message: Message, state: FSMContext):
        report_type = TYPE_MAP[message.text]
        await state.update_data(report_type=report_type)
        kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Отправить геолокацию", request_location=True)],
                [KeyboardButton(text="Определить по адресу")]
            ],
            resize_keyboard=True
        )
        await message.answer("Отправьте геолокацию кнопкой ниже или выберите \"Определить по адресу\".", reply_markup=kb)
        await state.set_state(ReportFlow.waiting_location)

    @dp.message(ReportFlow.waiting_type)
    async def remind_type(message: Message):
        await message.answer("Пожалуйста, выберите тип из предложенных кнопок.", reply_markup=TYPE_KEYBOARD)

    async def send_to_backend(message: Message, state: FSMContext, lat: float, lon: float):
        in_box = is_in_vko(lat, lon)
        if not ALLOW_OUT_OF_VKO and not in_box:
            try:
                rev = await reverse_geocode(lat, lon)
                if rev and addr_is_vko(rev):
                    in_box = True
            except Exception:
                pass
        if not ALLOW_OUT_OF_VKO and not in_box:
            await message.answer(f"❌ Координаты вне Восточного Казахстана (lat: {lat:.5f}, lon: {lon:.5f}). Проверьте геолокацию или используйте \"Определить по адресу\".")
            return

        data = await state.get_data()
        fio = data.get("fio")
        address = data.get("address")
        file_id = data.get("file_id")
        report_type = data.get("report_type", "drug_stash")
        if not address:
            try:
                rev = await reverse_geocode(lat, lon)
                if isinstance(rev, dict):
                    address = rev.get("display_name") or address
            except Exception:
                pass
        file = await bot.get_file(file_id)
        file_path = file.file_path
        tg_url = f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
        async with httpx.AsyncClient(timeout=30) as client:
            img = await client.get(tg_url)
            img.raise_for_status()
            files = {"file": ("photo.jpg", img.content, "image/jpeg")}
            up = await client.post(f"{BACKEND_BASE}/api/reports/upload_photo", files=files)
            up.raise_for_status()
            photo_url = up.json().get("photo_url")
            payload = {
                "latitude": float(lat),
                "longitude": float(lon),
                "description": f"ФИО: {fio}; Адрес: {address or 'не указан'}",
                "report_type": report_type,
                "photo_url": photo_url
            }
            create = await client.post(f"{BACKEND_BASE}/api/reports/", json=payload)
            if create.status_code == 400:
                await message.answer("❌ Координаты отклонены сервером. Убедитесь, что точка в пределах ВКО или включите ALLOW_OUT_OF_VKO=1 для тестов.")
                return
            create.raise_for_status()
            created = create.json()
            rep_id = created.get("id")
            if rep_id:
                try:
                    approve = await client.patch(f"{BACKEND_BASE}/api/reports/{rep_id}/approve")
                    approve.raise_for_status()
                except Exception:
                    pass
            await message.answer(f"✅ Заявка отправлена (lat: {lat:.5f}, lon: {lon:.5f}) и будет показана на карте.")
        await message.answer("Спасибо! Чтобы начать заново — /start", reply_markup=None)
        await state.clear()

    @dp.message(ReportFlow.waiting_location, F.location)
    async def got_location(message: Message, state: FSMContext):
        lat = message.location.latitude
        lon = message.location.longitude
        try:
            await message.answer(f"Получена геолокация: lat {lat:.5f}, lon {lon:.5f}")
            await send_to_backend(message, state, lat, lon)
        except httpx.HTTPError:
            await message.answer("❌ Ошибка при отправке на сервер. Попробуйте позже.")
        except Exception:
            await message.answer("❌ Непредвиденная ошибка. Попробуйте позже.")

    @dp.message(ReportFlow.waiting_location, F.text == "Определить по адресу")
    async def locate_by_address(message: Message, state: FSMContext):
        data = await state.get_data()
        address = data.get("address")
        if not address:
            await message.answer("Адрес отсутствует. Вернитесь к началу — /start")
            return
        await message.answer("Пробую определить координаты по адресу...")
        try:
            coords = await geocode_address(address)
            if not coords:
                await message.answer("Не удалось определить координаты. Попробуйте отправить геолокацию кнопкой.")
                return
            lat, lon = coords
            await message.answer(f"Определено по адресу: lat {lat:.5f}, lon {lon:.5f}")
            await send_to_backend(message, state, lat, lon)
        except httpx.HTTPError:
            await message.answer("❌ Ошибка при отправке на сервер. Попробуйте позже.")
        except Exception:
            await message.answer("❌ Непредвиденная ошибка. Попробуйте позже.")

    @dp.message(ReportFlow.waiting_location)
    async def remind_location(message: Message):
        kb = ReplyKeyboardMarkup(
            keyboard=[
                [KeyboardButton(text="Отправить геолокацию", request_location=True)],
                [KeyboardButton(text="Определить по адресу")]
            ],
            resize_keyboard=True
        )
        await message.answer("Пожалуйста, отправьте геолокацию кнопкой ниже или выберите \"Определить по адресу\".", reply_markup=kb)

    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
