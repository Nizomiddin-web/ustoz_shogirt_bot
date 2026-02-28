from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


tariffs_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [InlineKeyboardButton(text="Standart (50,000 so'm)", callback_data="tariff_standart")],
        [InlineKeyboardButton(text="Premium (100,000 so'm)", callback_data="tariff_premium")],
        [InlineKeyboardButton(text="VIP (200,000 so'm)", callback_data="tariff_vip")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_payment")]
    ]
)
