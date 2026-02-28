from aiogram import Router, types, F
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from bot.states.ad_states import NewAd
from bot.keyboards.default.ad_type import ad_type_menu
from bot.keyboards.default.confirmation import confirmation_menu
from bot.keyboards.default.main_menu import main_menu
from bot.keyboards.inline.tariffs import tariffs_menu
from bot.utils.text_templates import JOB_TEMPLATE, SERVICE_TEMPLATE, PAYMENT_TEXT
from bot.config import config
from bot.loader import bot
from bot.keyboards.inline.admin_actions import get_admin_actions
from bot.database.services import async_session
from bot.database.models import Ad, Tariff
from sqlalchemy.future import select
import json

router = Router()

# 1. Start Ad Creation
@router.message(F.text == "📝 E'lon berish")
async def start_ad(message: types.Message, state: FSMContext):
    await message.answer("E'lon turini tanlang:", reply_markup=ad_type_menu)
    await state.set_state(NewAd.select_type)

# 2. Select Type
@router.message(NewAd.select_type)
async def select_type(message: types.Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Jarayon bekor qilindi.", reply_markup=main_menu)
        return

    is_job = "Ish o'rni" in message.text
    await state.update_data(ad_type="Job" if is_job else "Service")
    
    prompt = "Lavozim nomini kiriting:" if is_job else "Xizmat nomi yoki mutaxassislikni kiriting:"
    await message.answer(prompt, reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(NewAd.job_title)

# 3. Collect Data Loop (Simplified for brevity, but full flow implemented)
@router.message(NewAd.job_title)
async def get_job_title(message: types.Message, state: FSMContext):
    await state.update_data(job_title=message.text)
    data = await state.get_data()
    prompt = "Kompaniya nomini kiriting:" if data['ad_type'] == "Job" else "Mutaxassis ismi yoki brend nomini kiriting:"
    await message.answer(prompt)
    await state.set_state(NewAd.company_name)

@router.message(NewAd.company_name)
async def get_company(message: types.Message, state: FSMContext):
    await state.update_data(company=message.text)
    await message.answer("Manzilni kiriting (Hudud / shahar):")
    await state.set_state(NewAd.location)

@router.message(NewAd.location)
async def get_location(message: types.Message, state: FSMContext):
    await state.update_data(location=message.text)
    data = await state.get_data()
    prompt = "Ish vaqtini kiriting:" if data['ad_type'] == "Job" else "Ish formatini tanlang (Online/Offline):"
    await message.answer(prompt)
    await state.set_state(NewAd.work_time)

@router.message(NewAd.work_time)
async def get_work_time(message: types.Message, state: FSMContext):
    await state.update_data(work_time=message.text)
    data = await state.get_data()
    prompt = "Maoshni kiriting:" if data['ad_type'] == "Job" else "Narx yoki byudjetni kiriting:"
    await message.answer(prompt)
    await state.set_state(NewAd.salary)

@router.message(NewAd.salary)
async def get_salary(message: types.Message, state: FSMContext):
    await state.update_data(price=message.text)
    data = await state.get_data()
    prompt = "Vazifalarni kiriting:" if data['ad_type'] == "Job" else "Xizmatlaringizni batafsil yozing:"
    await message.answer(prompt)
    await state.set_state(NewAd.tasks)

@router.message(NewAd.tasks)
async def get_tasks(message: types.Message, state: FSMContext):
    await state.update_data(description=message.text)
    data = await state.get_data()
    prompt = "Talablarni kiriting:" if data['ad_type'] == "Job" else "Bu xizmat kimlar uchun foydali ekanligini yozing:"
    await message.answer(prompt)
    await state.set_state(NewAd.requirements)

@router.message(NewAd.requirements)
async def get_requirements(message: types.Message, state: FSMContext):
    await state.update_data(requirements=message.text)
    data = await state.get_data()
    prompt = "Nimalarni taklif qilasiz? (Bonuslar):" if data['ad_type'] == "Job" else "Tajriba va portfolio haqida ma'lumot:"
    await message.answer(prompt)
    await state.set_state(NewAd.benefits)

@router.message(NewAd.benefits)
async def get_benefits(message: types.Message, state: FSMContext):
    await state.update_data(benefits=message.text)
    await message.answer("Aloqa uchun telefon raqami:")
    await state.set_state(NewAd.phone)

@router.message(NewAd.phone)
async def get_phone(message: types.Message, state: FSMContext):
    await state.update_data(phone=message.text)
    await message.answer("Telegram username kiriting (@username):")
    await state.set_state(NewAd.username)

@router.message(NewAd.username)
async def get_username(message: types.Message, state: FSMContext):
    await state.update_data(username=message.text)
    data = await state.get_data()
    
    # Generate Preview
    # Generate Preview
    if data['ad_type'] == "Job":
        preview_text = JOB_TEMPLATE.format(
            job_title=data['job_title'],
            company=data['company'],
            location=data['location'],
            work_time=data['work_time'],
            price=data['price'],
            description=data['description'],
            requirements=data['requirements'],
            benefits=data['benefits'],
            phone=data['phone'],
            username=data['username']
        )
    else:
        preview_text = SERVICE_TEMPLATE.format(
            service_name=data['job_title'],
            specialist=data['company'],
            location=data['location'],
            work_format=data['work_time'],
            price=data['price'],
            description=data['description'],
            requirements=data['requirements'],
            benefits=data['benefits'],
            phone=data['phone'],
            username=data['username']
        )
    
    await message.answer(preview_text)
    await message.answer("Hammasi to'g'rimi?", reply_markup=confirmation_menu)
    await state.set_state(NewAd.confirm)

# 4. Confirmation
@router.message(NewAd.confirm)
async def confirm_ad(message: types.Message, state: FSMContext):
    if message.text == "📝 E'lon berish": # Restart?
        await start_ad(message, state) # Recursion risk, better not
        return

    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("Bekor qilindi.", reply_markup=main_menu)
        return
        
    if message.text == "✅ Tasdiqlash va To'lovga o'tish":
        # Fetch tariffs from DB
        async with async_session() as session:
            result = await session.execute(select(Tariff))
            tariffs = result.scalars().all()
            
        if not tariffs:
            await message.answer("Hozircha tariflar mavjud emas.")
            return

        builder = []
        for t in tariffs:
            builder.append([InlineKeyboardButton(
                text=f"{t.name} ({t.price:,} so'm)", 
                callback_data=f"seltariff_{t.id}"
            )])
        
        builder.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_payment")])
        markup = InlineKeyboardMarkup(inline_keyboard=builder)
        
        await message.answer("Tarifni tanlang:", reply_markup=markup)
        await state.set_state(NewAd.select_tariff)
        
    elif message.text == "✏️ Tahrirlash":
        await message.answer("Qaysi qismni tahrirlaymiz? (Hozircha faqat boshidan boshlash mumkin)", reply_markup=ad_type_menu)
        await state.set_state(NewAd.select_type)

# 5. Tariff Selection
@router.callback_query(NewAd.select_tariff)
async def select_tariff_handler(call: types.CallbackQuery, state: FSMContext):
    if call.data == "cancel_payment":
        await state.clear()
        await call.message.delete()
        await call.message.answer("Bekor qilindi.", reply_markup=main_menu)
        return

    # Tariflar ro'yxatiga qaytish
    if call.data == "back_to_tariffs":
        async with async_session() as session:
            result = await session.execute(select(Tariff))
            tariffs = result.scalars().all()

        if not tariffs:
            await call.answer("Hozircha tariflar mavjud emas.", show_alert=True)
            return

        builder = []
        for t in tariffs:
            builder.append([InlineKeyboardButton(
                text=f"{t.name} ({t.price:,} so'm)",
                callback_data=f"seltariff_{t.id}"
            )])
        builder.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_payment")])
        await call.message.edit_text(
            "Tarifni tanlang:",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=builder)
        )
        return

    tariff_id = int(call.data.split("_")[1])
    
    async with async_session() as session:
        result = await session.execute(select(Tariff).where(Tariff.id == tariff_id))
        tariff = result.scalar_one_or_none()
        
    if not tariff:
        await call.answer("Tarif topilmadi.", show_alert=True)
        return

    await state.update_data(tariff=tariff.name, tariff_name=tariff.name)

    cancel_markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔙 Orqaga (tariflar)", callback_data="back_to_tariffs")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_receipt")]
    ])

    await call.message.edit_text(
        PAYMENT_TEXT.format(
            tariff_name=tariff.name,
            amount=f"{tariff.price:,}",
            description=tariff.description or "—"
        ),
        reply_markup=cancel_markup,
        parse_mode="HTML"
    )
    await state.set_state(NewAd.upload_receipt)

# 6. Receipt Upload
@router.message(NewAd.upload_receipt, F.photo)
async def receipt_handler(message: types.Message, state: FSMContext):
    data = await state.get_data()
    photo_id = message.photo[-1].file_id
    
    # Save to DB
    async with async_session() as session:
        ad = Ad(
            user_id=message.from_user.id,
            type=data['ad_type'],
            content=json.dumps(data), # Store all fields as JSON
            photo_id=photo_id,
            tariff=data['tariff'],
            status='pending_review'
        )
        session.add(ad)
        await session.commit()
        await session.refresh(ad)
        
    # Notify Admin
    if data['ad_type'] == "Job":
        preview_text = JOB_TEMPLATE.format(
            job_title=data['job_title'],
            company=data['company'],
            location=data['location'],
            work_time=data['work_time'],
            price=data['price'],
            description=data['description'],
            requirements=data['requirements'],
            benefits=data['benefits'],
            phone=data['phone'],
            username=data['username']
        )
    else:
        preview_text = SERVICE_TEMPLATE.format(
            service_name=data['job_title'],
            specialist=data['company'],
            location=data['location'],
            work_format=data['work_time'],
            price=data['price'],
            description=data['description'],
            requirements=data['requirements'],
            benefits=data['benefits'],
            phone=data['phone'],
            username=data['username']
        )
    
    caption = f"<b>Yangi E'lon! (#{ad.id})</b>\n\nFoydalanuvchi: {message.from_user.full_name}\nTarif: {data['tariff_name']}\n\n{preview_text}"
    
    for admin_id in config.ADMIN_IDS:
        try:
            await bot.send_photo(
                chat_id=admin_id,
                photo=photo_id,
                caption=caption,
                reply_markup=get_admin_actions(ad.id)
            )
        except Exception as e:
            print(f"Error sending to admin {admin_id}: {e}")

    await message.answer("Chek qabul qilindi! Admin tasdiqlagach, e'loningiz kanalga chiqadi.", reply_markup=main_menu)
    await state.clear()

@router.message(NewAd.upload_receipt)
async def wrong_receipt_type(message: types.Message):
    await message.answer("Iltimos, chek rasmini yuboring.")

@router.callback_query(NewAd.upload_receipt, F.data == "cancel_receipt")
async def cancel_receipt_handler(call: types.CallbackQuery, state: FSMContext):
    await state.clear()
    await call.message.edit_text("❌ To'lov bekor qilindi.")
    await call.message.answer("Asosiy menyu:", reply_markup=main_menu)

@router.callback_query(NewAd.upload_receipt, F.data == "back_to_tariffs")
async def back_to_tariffs_handler(call: types.CallbackQuery, state: FSMContext):
    """To'lov ekranidan tariflar ro'yxatiga qaytish."""
    async with async_session() as session:
        result = await session.execute(select(Tariff))
        tariffs = result.scalars().all()

    if not tariffs:
        await call.answer("Hozircha tariflar mavjud emas.", show_alert=True)
        return

    builder = []
    for t in tariffs:
        builder.append([InlineKeyboardButton(
            text=f"{t.name} ({t.price:,} so'm)",
            callback_data=f"seltariff_{t.id}"
        )])
    builder.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_payment")])

    await call.message.edit_text(
        "Tarifni tanlang:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=builder)
    )
    # Stateni select_tariff ga qaytarish — yangi tarif tanlanishi uchun
    await state.set_state(NewAd.select_tariff)
