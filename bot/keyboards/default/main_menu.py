from aiogram.types import ReplyKeyboardMarkup, KeyboardButton

# main_menu = ReplyKeyboardMarkup(
#     keyboard=[
#         [KeyboardButton(text="📝 E'lon berish"), KeyboardButton(text="📂 Mening e'lonlarim")],
#         [KeyboardButton(text="📞 Qo'llab-quvvatlash")]
#     ],
#     resize_keyboard=True
# )


main_menu = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="📝 E'lon berish")],
        [KeyboardButton(text="📞 Qo'llab-quvvatlash")]
    ],
    resize_keyboard=True
)
