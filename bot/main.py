import asyncio
import logging
import sys

from bot.loader import bot, dp
from bot.database.db import init_db
from bot.middlewares.register_check import RegisterCheckMiddleware

# Import Routers
from bot.handlers.admin import router as admin_router
from bot.handlers.services import router as services_router
from bot.handlers.orders import router as orders_router
from bot.handlers.users import router as users_router

# Set up logging to stdout
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def main():
    logger.info("Starting Telegram SMM Panel Bot...")
    
    # Initialize SQLite Database
    init_db()
    
    # Register Outer Middlewares
    dp.message.outer_middleware(RegisterCheckMiddleware())
    dp.callback_query.outer_middleware(RegisterCheckMiddleware())
    
    # Register Handlers
    # Note: admin_router is registered first to isolate administrative shortcuts
    dp.include_router(admin_router)
    dp.include_router(services_router)
    dp.include_router(orders_router)
    dp.include_router(users_router)
    
    # Drop pending updates to avoid backlog spam on startup
    await bot.delete_webhook(drop_pending_updates=True)
    
    logger.info("Bot is connected and polling...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Bot stopped.")
