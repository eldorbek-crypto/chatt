import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext

from bot.api import smm_provider
from bot.database.db import (
    get_user,
    update_user_balance,
    create_order,
    create_transaction,
    get_setting
)
from bot.keyboards.inline import (
    make_category_keyboard,
    make_service_keyboard,
    make_confirmation_keyboard
)
from bot.keyboards.reply import get_main_menu, get_back_button
from bot.states.states import OrderStates
from bot.filters.admin_filter import IsAdmin
from bot.config import COIN_SYMBOL

router = Router()
logger = logging.getLogger(__name__)

async def get_margin_percentage() -> float:
    """Returns price margin factor from settings."""
    try:
        val = get_setting("margin_percentage", "10")
        return float(val)
    except ValueError:
        return 10.0

@router.message(F.text == "🛍 Xizmatlar")
async def show_services_init(message: Message, state: FSMContext):
    """Fetches SMM services, extracts categories and displays the catalog."""
    await state.clear()
    
    loading_msg = await message.answer("🔄 Xizmatlar ro'yxati yuklanmoqda. Iltimos kuting...")
    
    services = await smm_provider.getServices()
    if not services:
        await loading_msg.edit_text("❌ Xizmatlar ro'yxatini yuklab bo'lmadi. Keyinroq qayta urinib ko'ring.")
        return
        
    # Extract unique categories
    categories = []
    seen = set()
    for item in services:
        cat = item.get("category", "BOSHQA")
        if cat not in seen:
            seen.add(cat)
            categories.append(cat)
            
    # Save categories and raw service list to FSM state to avoid repeating API calls
    await state.update_data(raw_services=services, categories=categories)
    
    # Prep keyboard
    categories_indexed = [(cat, idx) for idx, cat in enumerate(categories)]
    kb = make_category_keyboard(categories_indexed, page=0)
    
    await loading_msg.delete()
    await message.answer(
        "🛍 <b>SMM Xizmatlari: Kategoriyalar</b>\n\nIjtimoiy tarmoq turini tanlang 👇",
        parse_mode="HTML",
        reply_markup=kb
    )

@router.callback_query(F.data.startswith("cat_page:"))
async def category_page_handler(callback: CallbackQuery, state: FSMContext):
    """Handles paging navigation inside SMM categories."""
    page = int(callback.data.split(":")[1])
    data = await state.get_data()
    categories = data.get("categories", [])
    
    if not categories:
        await callback.answer("Ma'lumotlar eskirgan, xizmatlarni qaytadan oching.", show_alert=True)
        return
        
    categories_indexed = [(cat, idx) for idx, cat in enumerate(categories)]
    kb = make_category_keyboard(categories_indexed, page=page)
    
    await callback.message.edit_text(
        "🛍 <b>SMM Xizmatlari: Kategoriyalar</b>\n\nIjtimoiy tarmoq turini tanlang 👇",
        parse_mode="HTML",
        reply_markup=kb
    )
    await callback.answer()

@router.callback_query(F.data.startswith("cat_sel:"))
async def category_select_handler(callback: CallbackQuery, state: FSMContext):
    """Presents services belonging to the selected category, calculating markup prices."""
    cat_idx = int(callback.data.split(":")[1])
    data = await state.get_data()
    raw_services = data.get("raw_services", [])
    categories = data.get("categories", [])
    
    if not raw_services or cat_idx >= len(categories):
        await callback.answer("Ma'lumotlar topilmadi.", show_alert=True)
        return
        
    target_category = categories[cat_idx]
    margin = await get_margin_percentage()
    
    # Filter services under this category, compute customer rate
    filtered = []
    for s in raw_services:
        if s.get("category") == target_category:
            rate_raw = float(s.get("rate", 0))
            # SMM provider prices are standard USD or unit. 
            # customer price = rate * (1 + margin / 100)
            display_rate = rate_raw * (1.0 + margin / 100.0)
            
            filtered.append({
                "service": s["service"],
                "name": s["name"],
                "min": int(s.get("min", 10)),
                "max": int(s.get("max", 50000)),
                "original_rate": rate_raw,
                "display_rate": display_rate
            })
            
    # Save active filtered services for later state operations
    await state.update_data(current_category_services=filtered, active_cat_idx=cat_idx)
    
    kb = make_service_keyboard(filtered, cat_idx, page=0)
    await callback.message.edit_text(
        f"📂 Bo'lim: <b>{target_category}</b>\n\nXizmat turini tanlang 👇",
        parse_mode="HTML",
        reply_markup=kb
    )
    await callback.answer()

@router.callback_query(F.data.startswith("svc_page:"))
async def service_page_handler(callback: CallbackQuery, state: FSMContext):
    """Handles paginated views inside a single category's services."""
    parts = callback.data.split(":")
    cat_idx = int(parts[1])
    page = int(parts[2])
    
    data = await state.get_data()
    filtered = data.get("current_category_services", [])
    
    if not filtered:
        await callback.answer("Xizmatlar topilmadi.", show_alert=True)
        return
        
    kb = make_service_keyboard(filtered, cat_idx, page=page)
    await callback.message.edit_reply_markup(reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data.startswith("svc_sel:"))
async def service_select_handler(callback: CallbackQuery, state: FSMContext):
    """Locks service selection and triggers input prompts for Order Link."""
    service_id = callback.data.split(":")[1]
    data = await state.get_data()
    filtered = data.get("current_category_services", [])
    
    selected_svc = next((s for s in filtered if s["service"] == service_id), None)
    if not selected_svc:
        await callback.answer("Tanlangan xizmat topilmadi.", show_alert=True)
        return
        
    await state.update_data(selected_service=selected_svc)
    await state.set_state(OrderStates.waiting_for_link)
    
    await callback.message.delete()
    await callback.message.answer(
        f"⚡ <b>Tanlandi:</b> {selected_svc['name']}\n"
        f"💵 Narxi (per 1k): <code>{selected_svc['display_rate']:.2f} {COIN_SYMBOL}</code>\n"
        f"📥 Cheklov: {selected_svc['min']} - {selected_svc['max']} ta\n\n"
        f"🔗 Iltimos, buyurtma uchun <b>havola (link)</b> yuboring:",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.message(OrderStates.waiting_for_link)
async def link_received_handler(message: Message, state: FSMContext):
    """Saves link and requests quantity of order."""
    link = message.text.strip()
    if not link.startswith("http://") and not link.startswith("https://") and not link.startswith("@"):
        await message.answer("❌ Noto'g'ri havola. Iltimos, haqiqiy havola yoki username yuboring:")
        return
        
    await state.update_data(order_link=link)
    data = await state.get_data()
    selected_svc = data.get("selected_service")
    
    await state.set_state(OrderStates.waiting_for_quantity)
    prompt = (
        f"🔢 <b>Miqdorni kiriting:</b>\n\n"
        f"Kamida: <code>{selected_svc['min']}</code> ta\n"
        f"Ko'pi bilan: <code>{selected_svc['max']}</code> ta"
    )
    await message.answer(prompt, parse_mode="HTML", reply_markup=get_back_button())

@router.message(OrderStates.waiting_for_quantity)
async def quantity_received_handler(message: Message, state: FSMContext):
    """Validates order conditions, computes pricing, and serves a Confirmation page."""
    qty_str = message.text.strip()
    if not qty_str.isdigit():
        await message.answer("❌ Iltimos, faqat butun son kiriting:")
        return
        
    qty = int(qty_str)
    data = await state.get_data()
    selected_svc = data.get("selected_service")
    link = data.get("order_link")
    
    if qty < selected_svc["min"] or qty > selected_svc["max"]:
        await message.answer(
            f"❌ Miqdor limitdan tashqarida.\n"
            f"Iltimos, {selected_svc['min']} va {selected_svc['max']} orasida miqdor kiriting:"
        )
        return
        
    # Calculate price = (rate_per_1000 / 1000) * quantity
    total_cost = (selected_svc["display_rate"] / 1000.0) * qty
    
    # Store order specifications
    await state.update_data(order_quantity=qty, order_total_cost=total_cost)
    
    # Verify user funds
    user_id = message.from_user.id
    user_db = get_user(user_id)
    
    if user_db["balance"] < total_cost:
        await message.answer(
            f"❌ Hisobingizda mablag' yetarli emas.\n\n"
            f"💰 Kerakli summa: <code>{total_cost:.2f} {COIN_SYMBOL}</code>\n"
            f"💳 Sizning balansingiz: <code>{user_db['balance']:.2f} {COIN_SYMBOL}</code>\n\n"
            f"Hisobni toldirib qayta urinib ko'ring.",
            parse_mode="HTML",
            reply_markup=get_main_menu(is_admin=await IsAdmin()(message))
        )
        await state.clear()
        return
        
    await state.set_state(OrderStates.waiting_for_confirmation)
    
    summary = (
        f"🛒 <b>Buyurtmani tasdiqlang:</b>\n\n"
        f"🔥 <b>Xizmat:</b> {selected_svc['name']}\n"
        f"🔗 <b>Havola:</b> {link}\n"
        f"🔢 <b>Miqdor:</b> {qty} ta\n"
        f"💵 <b>Umumiy narx:</b> <code>{total_cost:.2f} {COIN_SYMBOL}</code>\n\n"
        f"Buyurtma berilsinmi?"
    )
    
    kb = make_confirmation_keyboard(int(selected_svc["service"]))
    await message.answer(summary, parse_mode="HTML", reply_markup=kb)

@router.callback_query(F.data.startswith("order_confirm:"), OrderStates.waiting_for_confirmation)
async def order_confirm_handler(callback: CallbackQuery, state: FSMContext):
    """Processes financial deduction, posts actual API request, and logs transactions."""
    service_id = int(callback.data.split(":")[1])
    data = await state.get_data()
    selected_svc = data.get("selected_service")
    qty = data.get("order_quantity")
    link = data.get("order_link")
    charge = data.get("order_total_cost")
    
    user_id = callback.from_user.id
    user_db = get_user(user_id)
    
    # Final sanity check on balance
    if user_db["balance"] < charge:
        await callback.answer("Mablag' yetarli emas!", show_alert=True)
        await state.clear()
        return
        
    await callback.message.edit_text("🔄 Buyurtma yuborilmoqda. Iltimos kuting...")
    
    # Deduct balance temporarily
    update_user_balance(user_id, -charge)
    
    # Place SMM orders
    response = await smm_provider.addOrder(service_id=service_id, link=link, quantity=qty)
    
    is_admin = await IsAdmin()(callback)
    main_menu_kb = get_main_menu(is_admin=is_admin)
    
    if response and "order" in response:
        api_order_id = response["order"]
        # Save to DB orders table
        local_db_id = create_order(
            user_id=user_id,
            api_order_id=api_order_id,
            service_id=service_id,
            service_name=selected_svc["name"],
            link=link,
            quantity=qty,
            charge=charge,
            status="Pending"
        )
        
        # Log Transaction
        create_transaction(
            user_id=user_id,
            amount=-charge,
            type="charge",
            description=f"Buyurtma #{local_db_id} (API ID: {api_order_id}) uchun to'lov"
        )
        
        await callback.message.answer(
            f"✅ <b>Buyurtma muvaffaqiyatli qabul qilindi!</b>\n\n"
            f"📦 Buyurtma ID: <code>#{local_db_id}</code>\n"
            f"🌐 API ID: <code>{api_order_id}</code>\n"
            f"💵 Yechilgan mablag': <code>{charge:.2f} {COIN_SYMBOL}</code>\n"
            f"📊 Buyurtma holatini <b>📦 Buyurtmalarim</b> menyusidan tekshirib borishingiz mumkin.",
            parse_mode="HTML",
            reply_markup=main_menu_kb
        )
    else:
        # Refund user balance
        update_user_balance(user_id, charge)
        error_info = response.get("error", "SMM API xatoligi yoki so'rov bloklandi") if response else "API Resellyor tarmoq uzilishi"
        await callback.message.answer(
            f"❌ <b>Buyurtma yuborishda xatolik!</b>\n\n"
            f"Tavsif: <i>{error_info}</i>\n"
            f"Mablag' balansingizga qaytarildi.",
            parse_mode="HTML",
            reply_markup=main_menu_kb
        )
        
    await callback.message.delete()
    await callback.answer()
    await state.clear()

@router.callback_query(F.data == "order_cancel", OrderStates.waiting_for_confirmation)
async def order_cancel_handler(callback: CallbackQuery, state: FSMContext):
    """Aborts order process."""
    await callback.message.delete()
    is_admin = await IsAdmin()(callback)
    await callback.message.answer(
        "❌ Buyurtma bekor qilindi.",
        reply_markup=get_main_menu(is_admin=is_admin)
    )
    await callback.answer()
    await state.clear()
