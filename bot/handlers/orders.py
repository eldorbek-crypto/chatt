import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.database.db import (
    get_user_orders,
    get_orders_count,
    get_order_by_id,
    update_order_status
)
from bot.api import smm_provider
from bot.keyboards.inline import make_orders_keyboard
from bot.config import COIN_SYMBOL

router = Router()
logger = logging.getLogger(__name__)

PAGE_SIZE = 5

@router.message(F.text == "📦 Buyurtmalarim")
async def orders_history_init(message: Message, state: FSMContext):
    """Fetches user orders history and displays initial page."""
    await state.clear()
    user_id = message.from_user.id
    
    total_orders = get_orders_count(user_id)
    if total_orders == 0:
        await message.answer("📦 <b>Sizda hali buyurtmalar mavjud emas.</b>\n\nBuyurtma berish uchun 🛍 Xizmatlar bo'limidan foydalaning.", parse_mode="HTML")
        return
        
    orders = get_user_orders(user_id, limit=PAGE_SIZE, offset=0)
    has_next = total_orders > PAGE_SIZE
    
    kb = make_orders_keyboard(orders, page=0, has_next=has_next)
    await message.answer(
        "📦 <b>Sizning buyurtmalaringiz:</b>\n\nBuyurtma holatini ko'rish uchun ustiga bosing 👇",
        parse_mode="HTML",
        reply_markup=kb
    )

@router.callback_query(F.data.startswith("orders_page:"))
async def orders_page_handler(callback: CallbackQuery):
    """Navigates through user's paginated order history list."""
    page = int(callback.data.split(":")[1])
    user_id = callback.from_user.id
    
    total_orders = get_orders_count(user_id)
    offset = page * PAGE_SIZE
    
    orders = get_user_orders(user_id, limit=PAGE_SIZE, offset=offset)
    has_next = total_orders > offset + PAGE_SIZE
    
    kb = make_orders_keyboard(orders, page=page, has_next=has_next)
    await callback.message.edit_text(
        "📦 <b>Sizning buyurtmalaringiz:</b>\n\nBuyurtma holatini ko'rish uchun ustiga bosing 👇",
        parse_mode="HTML",
        reply_markup=kb
    )
    await callback.answer()

@router.callback_query(F.data.startswith("ord_details:") | F.data.startswith("ref_ord_details:"))
async def order_details_handler(callback: CallbackQuery, state: FSMContext):
    """Fetches dynamic status updates from SMM provider client and updates local database records."""
    action, ord_id_str = callback.data.split(":")
    ord_id = int(ord_id_str)
    
    # Query database
    ord_record = get_order_by_id(ord_id)
    if not ord_record:
        await callback.answer("Buyurtma topilmadi.", show_alert=True)
        return
        
    # User feedback loop
    if action.startswith("ref_ord"):
        await callback.answer("🔄 Holat yangilanmoqda...")
    else:
        await callback.answer()
        
    status_display = ord_record["status"]
    remains_val = "0"
    
    # Call SMM API to fetch latest stats
    if ord_record["api_order_id"]:
        api_resp = await smm_provider.orderStatus(ord_record["api_order_id"])
        if api_resp and "status" in api_resp:
            api_status = api_resp["status"]
            remains_val = api_resp.get("remains", "0")
            
            # Update local DB if status changed
            if api_status != ord_record["status"]:
                update_order_status(ord_record["api_order_id"], api_status)
                status_display = api_status
                
    # Colored emoji representation of order statuses
    status_emoji = "⏳"
    if status_display.lower() in ["completed", "tayyor"]:
        status_emoji = "✅"
    elif status_display.lower() in ["processing", "ishlanmoqda"]:
        status_emoji = "⚙️"
    elif status_display.lower() in ["pending", "kutilmoqda"]:
        status_emoji = "⏳"
    elif status_display.lower() in ["canceled", "cancelled", "bekor qilingan"]:
        status_emoji = "❌"
    elif status_display.lower() in ["partial", "qisman"]:
        status_emoji = "⚠️"
        
    summary = (
        f"📋 <b>Buyurtma #{ord_record['id']} Tafsilotlari:</b>\n\n"
        f"⚡ <b>Xizmat:</b> {ord_record['service_name']}\n"
        f"🔗 <b>Havola:</b> {ord_record['link']}\n"
        f"🔢 <b>Miqdor:</b> {ord_record['quantity']:,} ta\n"
        f"💵 <b>Narxi:</b> {ord_record['charge']:.2f} {COIN_SYMBOL}\n"
        f"📅 <b>Sana:</b> {ord_record['created_at']}\n"
        f"🌐 <b>API ID:</b> <code>{ord_record['api_order_id'] or 'MOCK'}</code>\n"
        f"⚙️ <b>Holati:</b> {status_emoji} <b>{status_display}</b>\n"
        f"📦 <b>Qoldi:</b> {remains_val} ta\n"
    )
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    back_page = 0 # Default back to page 0
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="🔄 Yangilash", callback_data=f"ref_ord_details:{ord_record['id']}"),
            InlineKeyboardButton(text="↩️ Ro'yxatga Qaytish", callback_data=f"orders_page:{back_page}")
        ]
    ])
    
    await callback.message.edit_text(summary, parse_mode="HTML", reply_markup=kb)
