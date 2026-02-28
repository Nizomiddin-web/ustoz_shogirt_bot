from aiogram import Router, types
from aiogram.filters import CommandStart
from bot.keyboards.default.main_menu import main_menu
from bot.utils.text_templates import WELCOME_TEXT
from bot.database.services import async_session
from bot.database.models import User
from sqlalchemy.future import select

router = Router()

@router.message(CommandStart())
async def bot_start(message: types.Message):
    async with async_session() as session:
        result = await session.execute(select(User).where(User.telegram_id == message.from_user.id))
        user = result.scalar_one_or_none()
        
        if not user:
            new_user = User(
                telegram_id=message.from_user.id,
                username=message.from_user.username,
                full_name=message.from_user.full_name
            )
            session.add(new_user)
            await session.commit()
            
    await message.answer(
        WELCOME_TEXT.format(full_name=message.from_user.full_name),
        reply_markup=main_menu
    )
