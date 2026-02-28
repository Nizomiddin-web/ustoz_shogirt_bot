import asyncio
import logging
import sys

from bot.loader import dp, bot
from bot.database.services import init_db
from bot.handlers.users import start, ad_creation, my_ads
from bot.handlers.admins import admin_panel, statistics, tariffs
# from bot.utils.scheduler import setup_scheduler

# Configure logging
logging.basicConfig(level=logging.INFO)

async def main():
    # Initialize Database
    await init_db()
    
    # Setup Scheduler
    # setup_scheduler(bot)
    
    # Register Handlers
    dp.include_router(start.router)
    dp.include_router(my_ads.router) # New
    dp.include_router(ad_creation.router)
    dp.include_router(tariffs.router) # New Phase 3
    dp.include_router(statistics.router) # New
    dp.include_router(admin_panel.router)
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Exit")
