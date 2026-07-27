from aiogram.filters import Filter
from aiogram.types import Message, CallbackQuery
from bot.config import ADMIN_USERNAME
from bot.database.db import get_setting, set_setting

class IsAdmin(Filter):
    async def __call__(self, event: Message | CallbackQuery) -> bool:
        user = event.from_user
        if not user:
            return False
            
        # Clean username check
        username = user.username
        if username and username.strip().lower() == ADMIN_USERNAME:
            # Sync numeric Telegram ID to settings, allowing ID-based check as fallback
            admin_id_str = str(user.id)
            cached_admin_id = get_setting("admin_telegram_id", "")
            if cached_admin_id != admin_id_str:
                set_setting("admin_telegram_id", admin_id_str)
            return True
            
        # ID-based check fallback
        cached_admin_id = get_setting("admin_telegram_id", "")
        if cached_admin_id and str(user.id) == cached_admin_id:
            return True
            
        return False
