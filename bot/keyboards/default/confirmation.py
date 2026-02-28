from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

confirmation_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="✅ Tasdiqlash va To'lovga o'tish")],
        [KeyboardButton(text="✏️ Tahrirlash"), KeyboardButton(text="❌ Bekor qilish")]
    ],
    resize_keyboard=True
)
