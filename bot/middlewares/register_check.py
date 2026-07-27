import logging
from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message
from bot.database.db import (
    get_user,
    create_user,
    update_user_balance,
    get_setting,
    add_referral,
    create_transaction
)

logger = logging.getLogger(__name__)

class RegisterCheckMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        user = data.get("event_from_user")
        
        if user and not user.is_bot:
            db_user = get_user(user.id)
            if not db_user:
                referrer_id = None
                
                # Check for referral link in /start parameters
                if isinstance(event, Message) and event.text and event.text.startswith("/start"):
                    parts = event.text.split(maxsplit=1)
                    if len(parts) > 1 and parts[1].startswith("ref_"):
                        try:
                            raw_ref = parts[1].split("_")[1]
                            potential_ref_id = int(raw_ref)
                            # Cannot refer self, and referrer must exist in DB
                            if potential_ref_id != user.id and get_user(potential_ref_id):
                                referrer_id = potential_ref_id
                        except (IndexError, ValueError) as err:
                            logger.error(f"Failed parsing starting referral parameters: {err}")
                
                # Register user in SQLite
                created = create_user(
                    telegram_id=user.id,
                    username=user.username,
                    full_name=user.full_name,
                    referrer_id=referrer_id
                )
                
                if created:
                    logger.info(f"Registered new user: {user.full_name} ({user.id})")
                    
                    # Award referral bonus to referrer
                    if referrer_id:
                        bonus_val_raw = get_setting("referral_bonus", "500")
                        try:
                            ref_bonus = float(bonus_val_raw)
                        except ValueError:
                            ref_bonus = 500.0
                            
                        if ref_bonus > 0:
                            update_user_balance(referrer_id, ref_bonus)
                            add_referral(referrer_id, user.id, ref_bonus)
                            create_transaction(
                                user_id=referrer_id,
                                amount=ref_bonus,
                                type="referral",
                                description=f"Taklif bonus: {user.full_name} (@{user.username or 'link'})"
                            )
                            
                            # Alert referrer with active notification
                            bot = data.get("bot")
                            if bot:
                                try:
                                    await bot.send_message(
                                        chat_id=referrer_id,
                                        text=(
                                            f"🤝 <b>Yangi hamkor!</b>\n"
                                            f"👤 {user.full_name} sizning referal havolangiz orqali ro'yxatdan o'tdi.\n"
                                            f"💰 Balansingizga +{ref_bonus:.1f} o'tkazildi!"
                                        ),
                                        parse_mode="HTML"
                                    )
                                except Exception as err:
                                    logger.error(f"Could not trigger referral alert to user {referrer_id}: {err}")
                                    
        return await handler(event, data)
