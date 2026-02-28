from aiogram import Router, types, F
from bot.config import config
from bot.loader import bot
from bot.database.services import async_session
from bot.database.models import Ad, Tariff
from bot.utils.text_templates import JOB_TEMPLATE, SERVICE_TEMPLATE
from bot.keyboards.inline.admin_actions import get_approved_actions
from sqlalchemy.future import select
from datetime import datetime, timedelta
import json

router = Router()


def build_preview(data: dict) -> str:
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


# ─────────────────────────────────────────────────────────────
# Tasdiqlash — kanalga YUBORMAYDI, faqat holatni o'zgartiradi
# Admin keyin o'zi "Kanalga yuborish" tugmasini bosadi
# ─────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("approve_"))
async def approve_ad(call: types.CallbackQuery):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if not ad:
            await call.answer("E'lon topilmadi.", show_alert=True)
            return

        ad.status = 'published'   # tasdiqlangan holat
        await session.commit()

    # Adminga xabar: tasdiqlandi, endi "Kanalga yuborish" tugmasi ko'rinadi
    try:
        await call.message.edit_caption(
            caption=f"{call.message.caption}\n\n✅ <b>Tasdiqlandi!</b>\nQuyidagi tugma orqali kanalga yuboring:",
            reply_markup=get_approved_actions(ad_id),
            parse_mode="HTML"
        )
    except Exception:
        # Agar caption yo'q bo'lsa (text xabar)
        await call.message.edit_text(
            f"{call.message.text}\n\n✅ <b>Tasdiqlandi!</b>\nQuyidagi tugma orqali kanalga yuboring:",
            reply_markup=get_approved_actions(ad_id),
            parse_mode="HTML"
        )

    # Foydalanuvchiga xabar
    await bot.send_message(ad.user_id, "✅ E'loningiz tasdiqlandi! Tez orada kanalga chiqadi.")


# ─────────────────────────────────────────────────────────────
# Kanalga yuborish — admin o'zi bosadi (schedule o'rniga)
# ─────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("publish_"))
async def publish_ad(call: types.CallbackQuery):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if not ad:
            await call.answer("E'lon topilmadi.", show_alert=True)
            return

        data = json.loads(ad.content)
        preview_text = build_preview(data)

        try:
            channel_msg = await bot.send_message(
                chat_id=config.CHANNEL_ID,
                text=preview_text,
                parse_mode="HTML"
            )

            # Tarif muddatini aniqlash va sanalarni saqlash
            tariff_res = await session.execute(select(Tariff).where(Tariff.name == ad.tariff))
            t_obj = tariff_res.scalar_one_or_none()
            duration = t_obj.duration_days if t_obj else 30

            now = datetime.utcnow()
            ad.published_at = now
            ad.last_posted_at = now
            ad.expires_at = now + timedelta(days=duration)
            ad.channel_message_id = channel_msg.message_id
            
            await session.commit()

            # Premium/VIP tarifda pin bosish
            tariff = (data.get('tariff') or '').lower()
            if "premium" in tariff or "vip" in tariff:
                try:
                    await bot.pin_chat_message(
                        chat_id=config.CHANNEL_ID,
                        message_id=channel_msg.message_id
                    )
                except Exception:
                    pass

            # Adminga natija
            try:
                await call.message.edit_caption(
                    caption=f"{call.message.caption}\n\n📢 <b>Kanalga yuborildi!</b>",
                    parse_mode="HTML"
                )
            except Exception:
                await call.message.edit_text(
                    f"📢 <b>Kanalga yuborildi!</b>",
                    parse_mode="HTML"
                )

            # Foydalanuvchiga link
            await bot.send_message(
                ad.user_id,
                f"📢 E'loningiz kanalga joylandi!\n{channel_msg.get_url()}"
            )

        except Exception as e:
            await call.answer(f"Xatolik: {e}", show_alert=True)


# ─────────────────────────────────────────────────────────────
# Rad etish
# ─────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("reject_"))
async def reject_ad(call: types.CallbackQuery):
    ad_id = int(call.data.split("_")[1])

    async with async_session() as session:
        result = await session.execute(select(Ad).where(Ad.id == ad_id))
        ad = result.scalar_one_or_none()

        if ad:
            ad.status = 'rejected'
            await session.commit()
            await bot.send_message(
                ad.user_id,
                "❌ Sizning e'loningiz rad etildi. Iltimos, qoidalarni o'rganib chiqing."
            )

    try:
        await call.message.edit_caption(
            caption=f"{call.message.caption}\n\n❌ <b>Rad etildi!</b>",
            parse_mode="HTML"
        )
    except Exception:
        await call.message.edit_text("❌ <b>Rad etildi!</b>", parse_mode="HTML")
