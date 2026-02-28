from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.config import config
from bot.loader import bot
from bot.database.services import async_session
from bot.database.models import Tariff
from sqlalchemy import select, delete

router = Router()

class TariffState(StatesGroup):
    name = State()
    price = State()
    description = State()

class TariffEditState(StatesGroup):
    selection = State()
    new_value = State()

@router.message(Command("tariffs"), F.from_user.id.in_(config.ADMIN_IDS))
async def list_tariffs(message: types.Message):
    async with async_session() as session:
        result = await session.execute(select(Tariff))
        tariffs = result.scalars().all()
        
    text = "📋 <b>Mavjud Tariflar:</b>\n\n"
    keyboard_builder = []
    
    for t in tariffs:
        text += f"🔹 <b>{t.name}</b> - {t.price} so'm\n   <i>{t.description}</i>\n\n"
        keyboard_builder.append([
            InlineKeyboardButton(text=f"✏️ {t.name}", callback_data=f"edittariff_{t.id}"),
            InlineKeyboardButton(text=f"🗑 {t.name}", callback_data=f"deltariff_{t.id}")
        ])
        
    keyboard_builder.append([InlineKeyboardButton(text="➕ Yangi Tarif Qo'shish", callback_data="add_tariff")])
    
    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_builder)
    await message.answer(text, reply_markup=markup)

# Add Tariff Flow
@router.callback_query(F.data == "add_tariff")
async def start_add_tariff(call: types.CallbackQuery, state: FSMContext):
    await call.message.answer("Yangi tarif nomini kiriting (masalan: Super VIP):")
    await state.set_state(TariffState.name)
    await call.answer()

@router.message(TariffState.name)
async def get_tariff_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await message.answer("Tarif narxini kiriting (faqat raqam, so'mda):")
    await state.set_state(TariffState.price)

@router.message(TariffState.price)
async def get_tariff_price(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Iltimos, faqat raqam kiriting.")
        return
        
    await state.update_data(price=int(message.text))
    await message.answer("Tarif haqida qisqacha ma'lumot kiriting:")
    await state.set_state(TariffState.description)

@router.message(TariffState.description)
async def get_tariff_desc(message: types.Message, state: FSMContext):
    data = await state.get_data()
    description = message.text
    
    async with async_session() as session:
        new_tariff = Tariff(
            name=data['name'],
            price=data['price'],
            description=description
        )
        session.add(new_tariff)
        await session.commit()
        
    await message.answer(f"✅ Yangi tarif qo'shildi:\nName: {data['name']}\nPrice: {data['price']}")
    await state.clear()
    # Optionally recall list_tariffs

# Delete Tariff
@router.callback_query(F.data.startswith("deltariff_"))
async def delete_tariff(call: types.CallbackQuery):
    tariff_id = int(call.data.split("_")[1])
    
    async with async_session() as session:
        await session.execute(delete(Tariff).where(Tariff.id == tariff_id))
        await session.commit()
        
    await call.answer("Tarif o'chirildi.", show_alert=True)
    await list_tariffs(call.message) # Refresh list

# Edit Tariff Flow
@router.callback_query(F.data.startswith("edittariff_"))
async def update_tariff_menu(call: types.CallbackQuery, state: FSMContext):
    tariff_id = int(call.data.split("_")[1])
    
    async with async_session() as session:
        result = await session.execute(select(Tariff).where(Tariff.id == tariff_id))
        tariff = result.scalar_one_or_none()
        
    if not tariff:
        await call.answer("Tarif topilmadi.", show_alert=True)
        return

    await state.update_data(tariff_id=tariff_id, tariff_name=tariff.name)
        
    text = f"<b>{tariff.name}</b> ni tahrirlash:\nTanlang:"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Nomini o'zgartirish", callback_data="edi_name")],
        [InlineKeyboardButton(text="💵 Narxini o'zgartirish", callback_data="edi_price")],
        [InlineKeyboardButton(text="📝 Tavsifni o'zgartirish", callback_data="edi_desc")],
        [InlineKeyboardButton(text="🔙 Ortga", callback_data="cancel_edit")]
    ])
    
    await call.message.edit_text(text, reply_markup=keyboard)
    await state.set_state(TariffEditState.selection)

@router.callback_query(TariffEditState.selection)
async def select_edit_field(call: types.CallbackQuery, state: FSMContext):
    if call.data == "cancel_edit":
        await state.clear()
        await call.message.delete()
        await list_tariffs(call.message)
        return

    field_map = {
        "edi_name": ("nomini", "name"),
        "edi_price": ("narxini", "price"),
        "edi_desc": ("tavsifini", "description")
    }
    
    label, field = field_map.get(call.data, ("qiymatni", "unknown"))
    data = await state.get_data()
    tariff_name = data.get('tariff_name', 'Tarif')
    
    label, field = field_map.get(call.data, ("qiymatni", "unknown"))
    await state.update_data(edit_field=field)
    
    await call.message.edit_text(f"📝 <b>{tariff_name}</b> uchun yangi {label} kiriting:", parse_mode="HTML")
    await state.set_state(TariffEditState.new_value)

@router.message(TariffEditState.new_value)
async def update_tariff_value(message: types.Message, state: FSMContext):
    data = await state.get_data()
    tariff_id = data.get('tariff_id')
    field = data.get('edit_field')
    new_value = message.text
    
    if field == "price":
        if not new_value.isdigit():
            await message.answer("Iltimos, faqat raqam kiriting.")
            return
        new_value = int(new_value)
        
    async with async_session() as session:
        result = await session.execute(select(Tariff).where(Tariff.id == tariff_id))
        tariff = result.scalar_one_or_none()
        
        if tariff:
            setattr(tariff, field, new_value)
            await session.commit()
            
    await message.answer("✅ Tarif yangilandi!")
    await list_tariffs(message)
    await state.clear()
