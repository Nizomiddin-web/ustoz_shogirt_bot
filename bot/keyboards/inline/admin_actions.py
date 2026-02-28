from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def get_admin_actions(ad_id: int):
    """Yangi e'lon uchun admin tugmalari — chek ko'rib chiqqandan so'ng."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_{ad_id}")],
            [InlineKeyboardButton(text="❌ Rad etish",  callback_data=f"reject_{ad_id}")],
        ]
    )

def get_approved_actions(ad_id: int):
    """Tasdiqlangan e'lon uchun admin tugmalari — kanalga yuborish uchun."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📢 Kanalga yuborish", callback_data=f"publish_{ad_id}")],
            [InlineKeyboardButton(text="❌ Rad etish",        callback_data=f"reject_{ad_id}")],
        ]
    )
