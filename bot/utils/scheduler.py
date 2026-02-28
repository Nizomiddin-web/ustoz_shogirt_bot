"""
Har kuni kanalga e'lonlarni qayta yuboruvchi scheduler.
APScheduler AsyncIOScheduler yordamida ishlaydi.
"""
import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlalchemy.future import select

from bot.database.services import async_session
from bot.database.models import Ad
from bot.config import config
from bot.utils.text_templates import JOB_TEMPLATE, SERVICE_TEMPLATE

import json

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def build_preview(data: dict) -> str:
    """E'lon matnini tuzish."""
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


async def daily_repost_job(bot):
    """
    Har kuni ishlaydigan asosiy vazifa:
    1. Faol e'lonlarni topadi (status='published', expires_at > now)
    2. Kanalga qayta yuboradi
    3. Muddati o'tganlarni 'expired' qiladi
    """
    now = datetime.utcnow()
    logger.info(f"🔄 Scheduler ishladi: {now}")

    async with async_session() as session:
        # --- 1) Muddati o'tgan e'lonlarni expired qilish ---
        expired_result = await session.execute(
            select(Ad).where(
                Ad.status == 'published',
                Ad.expires_at != None,
                Ad.expires_at <= now
            )
        )
        expired_ads = expired_result.scalars().all()

        for ad in expired_ads:
            ad.status = 'expired'
            logger.info(f"⏰ E'lon #{ad.id} muddati tugadi → expired")

        if expired_ads:
            await session.commit()

        # --- 2) Faol e'lonlarni kanalga qayta yuborish ---
        active_result = await session.execute(
            select(Ad).where(
                Ad.status == 'published',
                Ad.expires_at != None,
                Ad.expires_at > now
            )
        )
        active_ads = active_result.scalars().all()

        reposted = 0
        for ad in active_ads:
            try:
                data = json.loads(ad.content)
                preview_text = build_preview(data)

                channel_msg = await bot.send_message(
                    chat_id=config.CHANNEL_ID,
                    text=preview_text,
                    parse_mode="HTML"
                )

                # Premium/VIP bo'lsa pin qilish
                tariff = (data.get('tariff') or '').lower()
                if "premium" in tariff or "vip" in tariff:
                    try:
                        await bot.pin_chat_message(
                            chat_id=config.CHANNEL_ID,
                            message_id=channel_msg.message_id
                        )
                    except Exception:
                        pass

                ad.channel_message_id = channel_msg.message_id
                ad.last_posted_at = now
                reposted += 1

                logger.info(f"📢 E'lon #{ad.id} qayta yuborildi")

            except Exception as e:
                logger.error(f"❌ E'lon #{ad.id} yuborishda xato: {e}")

        if active_ads:
            await session.commit()

        logger.info(f"✅ Scheduler tugadi: {reposted} ta e'lon qayta yuborildi, {len(expired_ads)} ta expired bo'ldi")


def setup_scheduler(bot):
    """Schedulerni sozlash va ishga tushirish."""
    # Har kuni soat 10:00 da (UTC) ishlaydi
    # O'zbekiston vaqti UTC+5, shuning uchun UTC 05:00 = Toshkent 10:00
    scheduler.add_job(
        daily_repost_job,
        trigger=CronTrigger(hour=5, minute=0),  # UTC 05:00 = Toshkent 10:00
        args=[bot],
        id="daily_repost",
        replace_existing=True,
        name="Har kunlik kanalga qayta yuborish"
    )
    scheduler.start()
    logger.info("📅 Scheduler ishga tushdi — Har kuni 10:00 (Toshkent) da e'lonlar qayta yuboriladi")
