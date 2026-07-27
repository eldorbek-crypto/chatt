import logging
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from bot.database.db import (
    get_users_count,
    get_orders_stats,
    get_user,
    update_user_balance,
    create_transaction,
    get_all_users,
    get_setting,
    set_setting,
    create_promo_code,
    get_all_promo_codes,
    delete_promo_code
)
from bot.api import smm_provider
from bot.keyboards.inline import make_admin_menu, make_promo_list_keyboard
from bot.keyboards.reply import get_main_menu, get_back_button
from bot.states.states import AdminStates
from bot.filters.admin_filter import IsAdmin
from bot.config import COIN_SYMBOL

router = Router()
logger = logging.getLogger(__name__)

# Apply Admin Filter to ALL handlers in this router
router.message.filter(IsAdmin())
router.callback_query.filter(IsAdmin())

@router.message(F.text == "👑 Admin Panel")
async def admin_menu_reply(message: Message, state: FSMContext):
    """Entry point for Reply Keyboard Admin Button."""
    await state.clear()
    await message.answer(
        "👑 <b>Administrator boshqaruv paneli</b>\n\nTizim sozlamalarini boshqarish uchun quyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=make_admin_menu()
    )

@router.callback_query(F.data == "adm_back")
async def admin_back_callback(callback: CallbackQuery, state: FSMContext):
    """Back button callback for Admin menu components."""
    await state.clear()
    await callback.message.edit_text(
        "👑 <b>Administrator boshqaruv paneli</b>\n\nTizim sozlamalarini boshqarish uchun quyidagi bo'limlardan birini tanlang:",
        parse_mode="HTML",
        reply_markup=make_admin_menu()
    )
    await callback.answer()

@router.callback_query(F.data == "adm_stats")
async def admin_stats_handler(callback: CallbackQuery):
    """Renders comprehensive user, order, revenue and financial databases indicators."""
    total_users = get_users_count()
    stats = get_orders_stats()
    
    statuses_text = ""
    for status, (count, amount) in stats['statuses'].items():
        statuses_text += f" • {status}: <b>{count} ta</b> (<code>{amount:.2f} {COIN_SYMBOL}</code>)\n"
        
    if not statuses_text:
        statuses_text = " • Buyurtmalar mavjud emas\n"
        
    stats_text = (
        f"📊 <b>Tizim Statistikasi:</b>\n\n"
        f"👥 Foydalanuvchilar soni: <b>{total_users} ta</b>\n"
        f"💳 Umumiy tovar aylanmasi (Daromad): <code>{stats['revenue']:.2f} {COIN_SYMBOL}</code>\n\n"
        f"📦 <b>Buyurtmalar holati bo'yicha:</b>\n{statuses_text}"
    )
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ Orqaga", callback_data="adm_back")]
    ])
    
    await callback.message.edit_text(stats_text, parse_mode="HTML", reply_markup=kb)
    await callback.answer()

@router.callback_query(F.data == "adm_smm_bal")
async def admin_smm_balance_handler(callback: CallbackQuery):
    """Fetches resellers API balance."""
    api_bal = await smm_provider.balance()
    
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="↩️ Orqaga", callback_data="adm_back")]
    ])
    
    await callback.message.edit_text(
        f"💸 <b>SMM Resellyor API provayder balansi:</b>\n\n💰 <code>{api_bal}</code>",
        parse_mode="HTML",
        reply_markup=kb
    )
    await callback.answer()

# --- BALANCE SUB-FLOWS ---

@router.callback_query(F.data == "adm_add_bal")
async def add_bal_init(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_add_balance_user)
    await callback.message.delete()
    await callback.message.answer(
        "➕ <b>Balans Qo'shish</b>\n\nFoydalanuvchining 🆔 Telegram ID raqamini yuboring:",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_add_balance_user)
async def add_bal_user_received(message: Message, state: FSMContext):
    target_id_str = message.text.strip()
    if not target_id_str.isdigit():
        await message.answer("❌ Noto'g'ri Telegram ID. Iltimos faqat sonlardan iborat ID yuboring:")
        return
        
    target_id = int(target_id_str)
    user_record = get_user(target_id)
    if not user_record:
        await message.answer("❌ Baza ma'lumotlarida bunday Telegram ID topilmadi. Qayta kiriting:")
        return
        
    await state.update_data(target_user_id=target_id)
    await state.set_state(AdminStates.waiting_for_add_balance_amount)
    await message.answer(
        f"👤 Tanlandi: <b>{user_record['full_name']}</b> (@{user_record['username'] or 'link'})\n"
        f"💳 Joriy balans: <code>{user_record['balance']:.2f} {COIN_SYMBOL}</code>\n\n"
        f"Qo'shiladigan mablag' miqdorini kiriting:",
        parse_mode="HTML"
    )

@router.message(AdminStates.waiting_for_add_balance_amount)
async def add_bal_amount_received(message: Message, state: FSMContext):
    amount_str = message.text.strip()
    try:
        amount = float(amount_str)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Noto'g'ri summa format. Musbat son kiriting:")
        return
        
    data = await state.get_data()
    target_id = data["target_user_id"]
    
    # Credit balance
    update = update_user_balance(target_id, amount)
    
    is_adm = await IsAdmin()(message)
    home_kb = get_main_menu(is_admin=is_adm)
    
    if update:
        create_transaction(
            user_id=target_id,
            amount=amount,
            type="topup",
            description="Admin tomonidan balans to'ldirildi"
        )
        
        # Notify user
        try:
            await message.bot.send_message(
                chat_id=target_id,
                text=f"💸 <b>Hisobingiz to'ldirildi!</b>\n\nBalansingizga admin tomonidan +<code>{amount:.2f} {COIN_SYMBOL}</code> qo'shildi.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Could not notify user {target_id} of topup: {e}")
            
        await message.answer(
            f"✅ Foydalanuvchi balansi muvaffaqiyatli to'ldirildi!\n"
            f"💰 Qo'shildi: {amount:.2f} {COIN_SYMBOL}",
            reply_markup=home_kb
        )
    else:
        await message.answer("❌ Balansni yangilashda DB xatoligi yuz berdi.", reply_markup=home_kb)
        
    await state.clear()

@router.callback_query(F.data == "adm_sub_bal")
async def sub_bal_init(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_sub_balance_user)
    await callback.message.delete()
    await callback.message.answer(
        "➖ <b>Balans Ayirish</b>\n\nFoydalanuvchining 🆔 Telegram ID raqamini yuboring:",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_sub_balance_user)
async def sub_bal_user_received(message: Message, state: FSMContext):
    target_id_str = message.text.strip()
    if not target_id_str.isdigit():
        await message.answer("❌ Noto'g'ri Telegram ID. Faqat sonlardan iborat ID yuboring:")
        return
        
    target_id = int(target_id_str)
    user_record = get_user(target_id)
    if not user_record:
        await message.answer("❌ Bunday Telegram ID topilmadi. Qayta kiriting:")
        return
        
    await state.update_data(target_user_id=target_id)
    await state.set_state(AdminStates.waiting_for_sub_balance_amount)
    await message.answer(
        f"👤 Tanlandi: <b>{user_record['full_name']}</b> (@{user_record['username'] or 'link'})\n"
        f"💳 Joriy balans: <code>{user_record['balance']:.2f} {COIN_SYMBOL}</code>\n\n"
        f"Ayiriladigan mablag' miqdorini kiriting:",
        parse_mode="HTML"
    )

@router.message(AdminStates.waiting_for_sub_balance_amount)
async def sub_bal_amount_received(message: Message, state: FSMContext):
    amount_str = message.text.strip()
    try:
        amount = float(amount_str)
        if amount <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Musbat son kiriting:")
        return
        
    data = await state.get_data()
    target_id = data["target_user_id"]
    
    # Deduct balance
    update = update_user_balance(target_id, -amount)
    
    is_adm = await IsAdmin()(message)
    home_kb = get_main_menu(is_admin=is_adm)
    
    if update:
        create_transaction(
            user_id=target_id,
            amount=-amount,
            type="charge",
            description="Admin tomonidan balans ayirildi"
        )
        
        # Notify user
        try:
            await message.bot.send_message(
                chat_id=target_id,
                text=f"📉 <b>Balans o'zgarishi!</b>\n\nHisobingizdan admin tomonidan <code>{amount:.2f} {COIN_SYMBOL}</code> ayirildi.",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Could not notify user {target_id} of deduction: {e}")
            
        await message.answer(
            f"✅ Foydalanuvchi balansidan yechildi!\n"
            f"💰 Yechildi: {amount:.2f} {COIN_SYMBOL}",
            reply_markup=home_kb
        )
    else:
        await message.answer("❌ Balansni o'zgartirib bo'lmadi.", reply_markup=home_kb)
        
    await state.clear()

# --- BROADCAST SUB-FLOW ---

@router.callback_query(F.data == "adm_broadcast")
async def broadcast_init(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_broadcast_msg)
    await callback.message.delete()
    await callback.message.answer(
        "📢 <b>Xabar yuborish (Broadcast)</b>\n\nFoydalanuvchilarga jo'natiladigan xabar matnini kiriting (rasm/video yoki faqat matn):",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_broadcast_msg)
async def broadcast_process(message: Message, state: FSMContext):
    """Loops over all registered user IDs and copies message."""
    users = get_all_users()
    if not users:
        await message.answer("Tizimda foydalanuvchilar topilmadi.")
        await state.clear()
        return
        
    feedback_msg = await message.answer("🔄 Xabar tarqatilmoqda. Iltimos kuting...")
    
    ok_count = 0
    fail_count = 0
    
    for u in users:
        try:
            # Safely copy any message type
            await message.copy_to(chat_id=u["telegram_id"])
            ok_count += 1
        except Exception:
            fail_count += 1
            
    is_adm = await IsAdmin()(message)
    home_kb = get_main_menu(is_admin=is_adm)
    
    await feedback_msg.delete()
    await message.answer(
        f"📢 <b>Broadcast yakunlandi!</b>\n\n"
        f"✅ Muvaffaqiyatli yuborildi: <b>{ok_count} ta</b>\n"
        f"❌ Muammo yuz berdi: <b>{fail_count} ta</b>",
        parse_mode="HTML",
        reply_markup=home_kb
    )
    await state.clear()

# --- PROMO CODE SUB-FLOWS ---

@router.callback_query(F.data == "adm_add_promo")
async def add_promo_init(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_promo_code_details)
    await callback.message.delete()
    await callback.message.answer(
        "🎫 <b>Yangi Promo-kod Yaratish</b>\n\n"
        "Tafsilotlarni quyidagi formatda kiriting:\n"
        "<code>KOD QIYMAT LIMIT</code>\n\n"
        "Masalan: <code>VIP15K 15000 100</code>\n"
        "<i>(Voucher nomi, mukofot summasi, va jami ishlatish limiti)</i>",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.message(AdminStates.waiting_for_promo_code_details)
async def add_promo_process(message: Message, state: FSMContext):
    input_text = message.text.strip().split()
    is_adm = await IsAdmin()(message)
    home_kb = get_main_menu(is_admin=is_adm)
    
    if len(input_text) != 3:
        await message.answer("❌ Noto'g'ri format. Qayta kiriting (e.g. <code>WELD500 500 10</code>):", parse_mode="HTML")
        return
        
    code = input_text[0].upper().strip()
    try:
        reward = float(input_text[1])
        limit = int(input_text[2])
        if reward <= 0 or limit <= 0:
            raise ValueError()
    except ValueError:
        await message.answer("❌ Mukofot va limit qiymatlari faqat musbat son bo'lishi kerak. Qayta kiriting:")
        return
        
    success = create_promo_code(code, reward, limit)
    if success:
        await message.answer(
            f"✅ <b>Promo-kod yaratildi!</b>\n\n"
            f"🎫 Kod: <b>{code}</b>\n"
            f"💰 Qiymat: {reward:.2f} {COIN_SYMBOL}\n"
            f"👥 Cheklov: {limit} marta",
            parse_mode="HTML",
            reply_markup=home_kb
        )
    else:
        await message.answer("❌ Bunday nomdagi promo-kod bazada allaqachon mavjud yoki xatolik yuz berdi.", reply_markup=home_kb)
        
    await state.clear()

@router.callback_query(F.data == "adm_promo_list")
async def delete_promo_init(callback: CallbackQuery):
    promos = get_all_promo_codes()
    if not promos:
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ Orqaga", callback_data="adm_back")]])
        await callback.message.edit_text("🎟 <b>Tizimda promo-kodlar mavjud emas.</b>", parse_mode="HTML", reply_markup=kb)
        await callback.answer()
        return
        
    await callback.message.edit_text(
        "🎟 <b>Active Promo-kodlar ro'yxati:</b>\n\nO'chirish uchun ustiga bosing 👇",
        parse_mode="HTML",
        reply_markup=make_promo_list_keyboard(promos)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("del_promo:"))
async def delete_promo_process(callback: CallbackQuery):
    code = callback.data.split(":")[1]
    deleted = delete_promo_code(code)
    
    if deleted:
        await callback.answer(f"{code} o'chirildi", show_alert=True)
    else:
        await callback.answer("O'chirishda xatolik yuz berdi", show_alert=True)
        
    # Refresh list
    promos = get_all_promo_codes()
    if not promos:
        from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
        kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="↩️ Orqaga", callback_data="adm_back")]])
        await callback.message.edit_text("🎟 <b>Barcha promo-kodlar o'chirildi.</b>", parse_mode="HTML", reply_markup=kb)
        return
        
    await callback.message.edit_reply_markup(reply_markup=make_promo_list_keyboard(promos))

# --- SETTINGS ADJUSTMENT ---

@router.callback_query(F.data == "adm_set_margin")
async def set_margin_init(callback: CallbackQuery, state: FSMContext):
    await state.set_state(AdminStates.waiting_for_markup_percent)
    await state.update_data(changing_config="margin_percentage")
    await callback.message.delete()
    current_margin = get_setting("margin_percentage", "10")
    await callback.message.answer(
        f"⚙️ <b>Ustama foizini o'zgartirish</b>\n\n"
        f"Joriy qiymat: <b>{current_margin}%</b>\n\n"
        f"Yangi ustama foizini yuboring (Masalan: 12):",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

@router.callback_query(F.data == "adm_set_ref")
async def set_ref_init(callback: CallbackQuery, state: FSMContext):
    # Reuse waiting_for_markup_percent but we will define state transitions dynamically or write specific FSM.
    # To keep code clean, we can ask admin for referral bonus directly in FSM
    await state.set_state(AdminStates.waiting_for_markup_percent) # Will act as value catcher
    # Wait, we can reuse this state or dynamically look at what setting to save by checking custom state data.
    # To be extremely clean, we will define a temporary key: setting_name = "referral_bonus"
    await state.update_data(changing_config="referral_bonus")
    await callback.message.delete()
    current_val = get_setting("referral_bonus", "500")
    await callback.message.answer(
        f"🤝 <b>Yangi referal taklif mukofotini o'rnatish</b>\n\n"
        f"Joriy qiymat: <b>{current_val} {COIN_SYMBOL}</b>\n"
        f"Yangi mukofot summasini kiriting (Raqamda, masalan: 600):",
        parse_mode="HTML",
        reply_markup=get_back_button()
    )
    await callback.answer()

# Override handling for configuration updates
@router.message(AdminStates.waiting_for_markup_percent)
async def set_config_general(message: Message, state: FSMContext):
    input_val = message.text.strip()
    is_adm = await IsAdmin()(message)
    home_kb = get_main_menu(is_admin=is_adm)
    
    try:
        val = float(input_val)
        if val < 0:
             raise ValueError()
    except ValueError:
        await message.answer("❌ Noto'g'ri qiymat. Nol yoki musbat son yuboring:")
        return
        
    data = await state.get_data()
    config_key = data.get("changing_config", "margin_percentage")
    
    set_setting(config_key, str(val))
    
    if config_key == "referral_bonus":
        await message.answer(f"✅ Referal taklif mukofoti yangilandi: <b>{val:.1f} {COIN_SYMBOL}</b>", parse_mode="HTML", reply_markup=home_kb)
    else:
        await message.answer(f"✅ Ustama yangilandi: <b>{val:.1f}%</b>", parse_mode="HTML", reply_markup=home_kb)
        
    await state.clear()
