from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

ad_type_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="🏢 Ish o'rni (Vakansiya)"), KeyboardButton(text="👨💻 Xizmat taklif qilish")],
        [KeyboardButton(text="❌ Bekor qilish")]
    ],
    resize_keyboard=True
)
