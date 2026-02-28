from aiogram import Router, types, F
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from bot.database.services import async_session
from bot.database.models import Ad
from bot.utils.text_templates import JOB_TEMPLATE, SERVICE_TEMPLATE
from bot.states.ad_states import EditAd
from sqlalchemy.future import select
import json

router = Router()

# ─────────────────────────────────────────────
# Helper: Maydon nomi → label xaritalash
# ─────────────────────────────────────────────
FIELD_LABELS = {
    "job_title":    "📌 Sarlavha / Lavozim",
    "company":      "🏛 Kompaniya / Mutaxassis",
    "location":     "📍 Manzil",
    "work_time":    "⏰ Ish vaqti / Formati",
    "price":        "💵 Maosh / Narx",
    "description":  "📝 Vazifalar / Xizmatlar",
    "requirements": "📋 Talablar / Auditoriya",
    "benefits":     "🎁 Bonuslar / Portfolio",
    "phone":        "📞 Telefon",
    "username":     "💬 Telegram username",
}

FIELD_PROMPTS = {
    "job_title":    "Yangi sarlavha / lavozimni kiriting:",
    "company":      "Kompaniya yoki mutaxassis ismini kiriting:",
    "location":     "Yangi manzilni kiriting:",
    "work_time":    "Ish vaqti yoki formatini kiriting:",
    "price":        "Maosh yoki narxni kiriting:",
    "description":  "Vazifalar yoki xizmatlar tavsifini kiriting:",
    "requirements": "Talablar yoki maqsadli auditoriyani kiriting:",
    "benefits":     "Bonuslar yoki portfolio ma'lumotini kiriting:",
    "phone":        "Yangi telefon raqamini kiriting:",
    "username":     "Telegram username kiriting (@username):",
}


def get_edit_fields_keyboard(ad_id: int) -> InlineKeyboardMarkup:
    """Tahrirlash uchun maydonlar tugmachalar ro'yxati."""
    buttons = []
    for field, label in FIELD_LABELS.items():
        buttons.append([InlineKeyboardButton(
            text=label,
            callback_data=f"editfield_{ad_id}_{field}"
        )])
    buttons.append([InlineKeyboardButton(text="🔙 Ortga", callback_data=f"myad_{ad_id}")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def build_ad_preview(data: dict) -> str:
    """E'lon ko'rinishini yaratib beradi."""
    if data.get('ad_type') == "Job":
        return JOB_TEMPLATE.format(
            job_title=data.get('job_title', ''),
            company=data.get('company', ''),
            location=data.get('location', ''),
            work_time=data.get('work_time', ''),
            price=data.get('price', ''),
            description=data.get('description', ''),
            requirements=data.get('requirements', ''),
            benefits=data.get('benefits', ''),
            phone=data.get('phone', ''),
            username=data.get('username', '')
        )
    else:
        return SERVICE_TEMPLATE.format(
            service_name=data.get('job_title', ''),
            specialist=data.get('company', ''),
            location=data.get('location', ''),
            work_format=data.get('work_time', ''),
            price=data.get('price', ''),
            description=data.get('description', ''),
            requirements=data.get('requirements', ''),
            benefits=data.get('benefits', ''),
            phone=data.get('phone', ''),
            username=data.get('username', '')
        )


# ─────────────────────────────────────────────
# 1. Mening e'lonlarim ro'yxati
# ─────────────────────────────────────────────
@router.message(F.text == "📂 Mening e'lonlarim")
async def my_ads_list(message: types.Message):
    async with async_session() as session:
        result = await session.execute(
            select(Ad).where(Ad.user_id == message.from_user.id).order_by(Ad.created_at.desc())
        )
        ads = result.scalars().all()

        if not ads:
            await message.answer("Sizda hozircha e'lonlar yo'q.")
            return

        keyboard_builder = []
        for ad in ads:
            status_emoji = {
                'draft': '📝',
                'pending_payment': '💳',
                'pending_review': '⏳',
                'published': '✅',
                'rejected': '❌',
                'deleted': '🗑',
                'expired': '⌛'
            }.get(ad.status, '❓')

            try:
                data = json.loads(ad.content)
                title = data.get('job_title', f"E'lon #{ad.id}")
            except Exception:
                title = f"E'lon #{ad.id}"

            btn_text = f"{status_emoji} {title}"
            keyboard_builder.append([InlineKeyboardButton(text=btn_text, callback_data=f"myad_{ad.id}")])

        markup = InlineKeyboardMarkup(inline_keyboard=keyboard_builder)
        await message.answer("Sizning e'lonlaringiz:", reply_markup=markup)


# ─────────────────────────────────────────────
# 2. E'lon tafsilotlari
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("myad_"))
async def show_ad_details(call: types.CallbackQuery):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if not ad:
            await call.answer("E'lon topilmadi.", show_alert=True)
            return

        data = json.loads(ad.content)
        preview_text = build_ad_preview(data)

        status_text = {
            'draft': 'Qoralama',
            'pending_payment': "To'lov kutilmoqda",
            'pending_review': "Tekshiruvda",
            'published': "Chop etilgan",
            'rejected': "Rad etilgan",
            'deleted': "O'chirilgan",
            'expired': "Muddati tugagan"
        }.get(ad.status, "Noma'lum")

        caption = f"<b>Holati:</b> {status_text}\n\n{preview_text}"

        keyboard = []

        # Tahrirlash faqat draft yoki rejected holatlarda ruxsat etiladi
        if ad.status in ['draft', 'rejected']:
            keyboard.append([InlineKeyboardButton(
                text="✏️ Tahrirlash",
                callback_data=f"editad_{ad.id}"
            )])

        if ad.status not in ['deleted', 'rejected']:
            keyboard.append([InlineKeyboardButton(
                text="🗑 O'chirish",
                callback_data=f"delad_{ad.id}"
            )])

        keyboard.append([InlineKeyboardButton(text="🔙 Ortga", callback_data="back_to_myads")])

        await call.message.edit_text(
            caption,
            reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
            parse_mode="HTML"
        )


# ─────────────────────────────────────────────
# 3. Tahrirlash: maydon tanlash
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("editad_"))
async def edit_ad_choose_field(call: types.CallbackQuery, state: FSMContext):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

    if not ad or ad.user_id != call.from_user.id:
        await call.answer("Ruxsat yo'q.", show_alert=True)
        return

    await state.set_state(EditAd.choose_field)
    await state.update_data(edit_ad_id=ad_id)

    await call.message.edit_text(
        "✏️ <b>Tahrirlash</b>\n\nQaysi maydonni o'zgartirmoqchisiz?",
        reply_markup=get_edit_fields_keyboard(ad_id),
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# 4. Tahrirlash: yangi qiymat kiritish
# ─────────────────────────────────────────────
@router.callback_query(EditAd.choose_field, F.data.startswith("editfield_"))
async def edit_field_prompt(call: types.CallbackQuery, state: FSMContext):
    # callback_data: editfield_{ad_id}_{field}
    parts = call.data.split("_", 2)   # ['editfield', ad_id, field]
    ad_id = int(parts[1])
    field = parts[2]

    if field not in FIELD_PROMPTS:
        await call.answer("Noto'g'ri maydon.", show_alert=True)
        return

    await state.update_data(edit_field=field, edit_ad_id=ad_id)
    await state.set_state(EditAd.edit_value)

    await call.message.edit_text(
        f"✏️ {FIELD_LABELS[field]}\n\n{FIELD_PROMPTS[field]}",
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# 5. Tahrirlash: yangi qiymatni saqlash
# ─────────────────────────────────────────────
@router.message(EditAd.edit_value)
async def save_edited_field(message: types.Message, state: FSMContext):
    state_data = await state.get_data()
    ad_id = state_data.get("edit_ad_id")
    field = state_data.get("edit_field")

    if not ad_id or not field:
        await state.clear()
        await message.answer("Xatolik yuz berdi. Qaytadan urinib ko'ring.")
        return

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if not ad or ad.user_id != message.from_user.id:
            await state.clear()
            await message.answer("Ruxsat yo'q.")
            return

        # JSON contentni yangilash
        try:
            data = json.loads(ad.content)
        except Exception:
            data = {}

        data[field] = message.text
        ad.content = json.dumps(data, ensure_ascii=False)

        # Agar rad etilgan bo'lsa, draft holatiga qaytarish
        if ad.status == 'rejected':
            ad.status = 'draft'

        await session.commit()

    await state.clear()

    # Yangilangan ko'rinishni ko'rsatish
    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

    data = json.loads(ad.content)
    preview_text = build_ad_preview(data)

    status_text = {
        'draft': 'Qoralama',
        'pending_payment': "To'lov kutilmoqda",
        'pending_review': "Tekshiruvda",
        'published': "Chop etilgan",
        'rejected': "Rad etilgan",
        'deleted': "O'chirilgan",
        'expired': "Muddati tugagan"
    }.get(ad.status, "Noma'lum")

    caption = (
        f"✅ <b>{FIELD_LABELS.get(field, field)}</b> muvaffaqiyatli yangilandi!\n\n"
        f"<b>Holati:</b> {status_text}\n\n"
        f"{preview_text}"
    )

    keyboard = [
        [InlineKeyboardButton(text="✏️ Yana tahrirlash", callback_data=f"editad_{ad_id}")],
    ]
    if ad.status not in ['deleted', 'rejected']:
        keyboard.append([InlineKeyboardButton(text="🗑 O'chirish", callback_data=f"delad_{ad_id}")])
    keyboard.append([InlineKeyboardButton(text="🔙 Ro'yxatga qaytish", callback_data="back_to_myads")])

    await message.answer(
        caption,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard),
        parse_mode="HTML"
    )


# ─────────────────────────────────────────────
# 6. Ortga qaytish
# ─────────────────────────────────────────────
@router.callback_query(F.data == "back_to_myads")
async def back_to_list(call: types.CallbackQuery, state: FSMContext):
    await state.clear()

    async with async_session() as session:
        result = await session.execute(
            select(Ad).where(Ad.user_id == call.from_user.id).order_by(Ad.created_at.desc())
        )
        ads = result.scalars().all()

    if not ads:
        await call.message.edit_text("Sizda hozircha e'lonlar yo'q.")
        return

    keyboard_builder = []
    for ad in ads:
        status_emoji = {
            'draft': '📝',
            'pending_payment': '💳',
            'pending_review': '⏳',
            'published': '✅',
            'rejected': '❌',
            'deleted': '🗑'
        }.get(ad.status, '❓')

        try:
            data = json.loads(ad.content)
            title = data.get('job_title', f"E'lon #{ad.id}")
        except Exception:
            title = f"E'lon #{ad.id}"

        btn_text = f"{status_emoji} {title}"
        keyboard_builder.append([InlineKeyboardButton(text=btn_text, callback_data=f"myad_{ad.id}")])

    markup = InlineKeyboardMarkup(inline_keyboard=keyboard_builder)
    await call.message.edit_text("Sizning e'lonlaringiz:", reply_markup=markup)


# ─────────────────────────────────────────────
# 7. O'chirish
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("delad_"))
async def delete_ad(call: types.CallbackQuery):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if not ad or ad.user_id != call.from_user.id:
            await call.answer("Xatolik.", show_alert=True)
            return

        ad.status = 'deleted'
        await session.commit()

    await call.answer("E'lon o'chirildi.", show_alert=True)

    # Ro'yxatni yangilash
    async with async_session() as session:
        result = await session.execute(
            select(Ad).where(Ad.user_id == call.from_user.id).order_by(Ad.created_at.desc())
        )
        ads = result.scalars().all()

    if not ads:
        await call.message.edit_text("Sizda hozircha e'lonlar yo'q.")
        return

    keyboard_builder = []
    for ad in ads:
        status_emoji = {
            'draft': '📝',
            'pending_payment': '💳',
            'pending_review': '⏳',
            'published': '✅',
            'rejected': '❌',
            'deleted': '🗑'
        }.get(ad.status, '❓')

        try:
            data = json.loads(ad.content)
            title = data.get('job_title', f"E'lon #{ad.id}")
        except Exception:
            title = f"E'lon #{ad.id}"

        keyboard_builder.append([InlineKeyboardButton(
            text=f"{status_emoji} {title}",
            callback_data=f"myad_{ad.id}"
        )])

    await call.message.edit_text(
        "Sizning e'lonlaringiz:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=keyboard_builder)
    )
