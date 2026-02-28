from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.config import config
from bot.loader import bot
from bot.database.services import async_session
from bot.database.models import User, Ad
from sqlalchemy import func
from sqlalchemy.future import select

router = Router()

class BroadcastState(StatesGroup):
    message = State()

# 1. Statistics
@router.message(Command("admin"), F.from_user.id.in_(config.ADMIN_IDS))
async def admin_menu(message: types.Message):
    async with async_session() as session:
        user_count = await session.scalar(select(func.count(User.id)))
        ad_count = await session.scalar(select(func.count(Ad.id)))
        published_ads = await session.scalar(select(func.count(Ad.id)).where(Ad.status == 'published'))
        
    stats_text = (
        f"📊 <b>Bot Statistikasi</b>\n\n"
        f"👤 Foydalanuvchilar: {user_count}\n"
        f"📝 Jami e'lonlar: {ad_count}\n"
        f"✅ Tasdiqlangan: {published_ads}\n\n"
        f"Buyruqlar:\n"
        f"/broadcast - Xabar yuborish"
    )
    await message.answer(stats_text)

# 2. Broadcast
@router.message(Command("broadcast"), F.from_user.id.in_(config.ADMIN_IDS))
async def start_broadcast(message: types.Message, state: FSMContext):
    await message.answer("Yuboriladigan xabarni kiriting (matn, rasm yoki video):")
    await state.set_state(BroadcastState.message)

@router.message(BroadcastState.message, F.from_user.id.in_(config.ADMIN_IDS))
async def confirm_broadcast(message: types.Message, state: FSMContext):
    # Copy message details to state to use in final send
    # Actually, difficult to store full message object in state.
    # Better to just keep the message_id and chat_id and copy from there.
    
    await state.update_data(message_id=message.message_id, chat_id=message.chat.id)
    
    # Send preview (copy back to admin)
    await message.copy_to(chat_id=message.chat.id)
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash va Yuborish", callback_data="confirm_broadcast")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_broadcast")]
    ])
    
    await message.answer("Xabar yuqoridagi ko'rinishda barcha foydalanuvchilarga boradi. Tasdiqlaysizmi?", reply_markup=keyboard)

@router.callback_query(F.data == "confirm_broadcast", F.from_user.id.in_(config.ADMIN_IDS))
async def send_broadcast(call: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    msg_id = data.get('message_id')
    chat_id = data.get('chat_id')
    
    await call.message.edit_text("⏳ Xabar yuborilmoqda...")
    
    async with async_session() as session:
        result = await session.execute(select(User.telegram_id))
        users = result.scalars().all()
        
    count = 0
    for user_id in users:
        try:
            await bot.copy_message(chat_id=user_id, from_chat_id=chat_id, message_id=msg_id)
            count += 1
        except Exception:
            pass 
            
    await call.message.edit_text(f"✅ Xabar {count} ta foydalanuvchiga yuborildi.")
    await state.clear()

@router.callback_query(F.data == "cancel_broadcast", F.from_user.id.in_(config.ADMIN_IDS))
async def cancel_broadcast(call: types.CallbackQuery, state: FSMContext):
    await call.message.edit_text("❌ Xabar yuborish bekor qilindi.")
    await state.clear()
